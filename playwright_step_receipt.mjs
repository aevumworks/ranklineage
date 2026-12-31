// Independent ordered explicit test-step roster, not merely a green exit code.
import {createHash} from 'node:crypto';
import {openSync,readSync,closeSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
const string=x=>typeof x==='string'&&x.length>0&&x.length<=512;
const path=x=>Array.isArray(x)&&x.length>0&&x.length<=32&&x.every(string);
const keys=(x,k)=>x&&typeof x==='object'&&!Array.isArray(x)&&JSON.stringify(Object.keys(x).sort())===JSON.stringify(k.slice().sort());
const stable=x=>JSON.stringify(x);
export function review(plan,actual){
 if(!Array.isArray(plan)||plan.length<1||plan.length>4096||!Array.isArray(actual)||actual.length>4096)throw Error('bounded test rosters');
 const toMap=(rows,observed)=>{
  const map=new Map();
  for(const row of rows){
   if(!keys(row,observed?['id','status','steps']:['id','steps'])||!string(row.id)||map.has(row.id)||!Array.isArray(row.steps)||row.steps.length>4096||!row.steps.every(path)||(observed&&!string(row.status)))throw Error('distinct test identities and explicit paths');
   map.set(row.id,row);
  }
  return map;
 };
 const wanted=toMap(plan,false),got=toMap(actual,true),rows=[];
 for(const [id,p] of wanted){
  const a=got.get(id);
  if(!a){rows.push({id,status:'missing',missing:p.steps,extra:[],orderMatches:false,matched:false});continue;}
  const balance=new Map();
  for(const s of a.steps){const k=stable(s);balance.set(k,(balance.get(k)||0)+1);}
  const missing=[];
  for(const s of p.steps){const k=stable(s),n=balance.get(k)||0;if(n>0)balance.set(k,n-1);else missing.push(s);}
  const extra=[];
  for(const s of a.steps){const k=stable(s),n=balance.get(k)||0;if(n>0){extra.push(s);balance.set(k,n-1);}}
  const orderMatches=stable(p.steps)===stable(a.steps);
  rows.push({id,status:a.status,missing,extra,orderMatches,matched:a.status==='passed'&&orderMatches});
 }
 const unexpected=[...got.keys()].filter(k=>!wanted.has(k));
 return {expectedTests:wanted.size,observedTests:got.size,unexpected,rows,matched:unexpected.length===0&&rows.every(r=>r.matched)};
}
export function fromPlaywright(result){
 if(!result||!Array.isArray(result.suites))throw Error('suite report required');
 const rows=[];
 const flatten=(steps,parents=[],out=[])=>{
  if(!Array.isArray(steps)||parents.length>=32)throw Error('bounded step tree');
  for(const s of steps){
   if(!s||!string(s.title))throw Error('step title');
   const current=[...parents,s.title];out.push(current);if(out.length>4096)throw Error('step budget');
   if(s.steps)flatten(s.steps,current,out);
  }
  return out;
 };
 const walk=(suite,depth)=>{
  if(depth>32)throw Error('suite depth');
  for(const spec of suite.specs||[]){
   if(!string(spec.title)||!Array.isArray(spec.tests)||spec.tests.length!==1||!Array.isArray(spec.tests[0].results)||spec.tests[0].results.length!==1)throw Error('one project and one attempt required');
   const r=spec.tests[0].results[0];
   rows.push({id:spec.title,status:r.status,steps:flatten(r.steps||[])});
   if(rows.length>4096)throw Error('test budget');
  }
  for(const child of suite.suites||[])walk(child,depth+1);
 };
 for(const suite of result.suites)walk(suite,0);
 return rows;
}
const read=path=>{const fd=openSync(path,'r');try{const b=Buffer.alloc(4*1024*1024+1);let n=0;while(n<b.length){const m=readSync(fd,b,n,b.length-n,null);if(!m)break;n+=m;}if(n===b.length)throw Error('byte budget');return b.subarray(0,n);}finally{closeSync(fd);}};
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 try{if(process.argv.length!==5)throw Error('plan reporter plan-sha256');const p=read(process.argv[2]),a=read(process.argv[3]);if(createHash('sha256').update(p).digest('hex')!==process.argv[4])throw Error('plan pin');const r=review(JSON.parse(p),fromPlaywright(JSON.parse(a)));console.log(JSON.stringify(r));process.exitCode=r.matched?0:1;}catch(e){console.error('step evidence unavailable');process.exitCode=2;}
}
