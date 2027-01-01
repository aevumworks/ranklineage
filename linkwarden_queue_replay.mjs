// Pinned ordinary selection function in a mock database; no service, worker or updates.
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {stripTypeScriptTypes} from 'node:module';
import assert from 'node:assert/strict';
const pin='180bdce4fc800b05742108818a878da6fb770d30d871d2b791e2744979f612e3';
const raw=readFileSync(process.argv[2]);
assert.equal(createHash('sha256').update(raw).digest('hex'),pin);
const text=raw.toString('utf8');
const start=text.indexOf('async function pickInTurns(');
const end=text.indexOf('\nexport default async function getLinkBatchFairly',start);
assert.ok(start>=0&&end>start);
const original=text.slice(start,end);
const a=original.indexOf('  const linkUserMap');
const b=original.indexOf('  // Pick one',a);
assert.ok(a>=0&&b>a);
const candidate=original.slice(0,a)+'  const uniqueUsersWithLinks = users.map(u => u.id);\n\n'+original.slice(b);
// Candidate is a local illustrative removal, NOT the reporter's PR.
const compile=(source,prisma)=>new Function('prisma',stripTypeScriptTypes(source)+'\nreturn pickInTurns;')(prisma);

async function run(caseId,counts,maxLinks,change,variant){
  const roster=counts.map((n,i)=>({id:i+1,links:Array.from({length:n},(_,j)=>(i+1)*1000+j+1)}));
  const input=roster.slice(0,maxLinks);
  const queues=new Map(input.map(x=>[x.id,[...x.links]]));
  let queries=0,linkRows=0,firstPick=false,changed=false;
  const mock={
    user:{findMany:async request=>{
      queries++;
      assert.equal(request.take,maxLinks);
      const result=input.map(x=>({id:x.id,updatedAt:new Date(0),lastPickedAt:null}));
      if(change==='after-user-list'){queues.set(1,[]);changed=true;}
      return result;
    }},
    link:{findMany:async request=>{
      queries++;
      const id=request.where.createdBy.id;
      const isPick=Object.hasOwn(request,'skip');
      if(isPick&&!firstPick){
        firstPick=true;
        if(change==='before-first-pick'){queues.set(1,[]);changed=true;}
      }
      const arr=queues.get(id)??[];
      const out=arr.slice(request.skip??0,(request.skip??0)+request.take).map(id=>({id}));
      linkRows+=out.length;return out;
    }}
  };
  const chosen=await compile(variant==='original'?original:candidate,mock)(
    {users:{},links:{},orderBy:[{id:'asc'}],maxLinks});
  const ownerByLink=new Map(roster.flatMap(x=>x.links.map(id=>[id,x.id])));
  const selectedOwners=[...new Set(chosen.linkIds.map(id=>ownerByLink.get(id)))].sort((x,y)=>x-y);
  assert.ok(chosen.linkIds.length<=maxLinks);
  assert.equal(new Set(chosen.linkIds).size,chosen.linkIds.length);
  assert.ok(chosen.linkIds.every(id=>ownerByLink.has(id)));
  return {variant,queries,linkRows,linkIds:chosen.linkIds,userIds:chosen.userIds,selectedOwners,changed};
}

const cases=[];
for(const [name,counts,k,change] of [
  ['balanced-5',Array(5).fill(20),5,'none'],
  ['balanced-25',Array(25).fill(50),25,'none'],
  ['uneven',[1,7,2],8,'none'],
  ['remove-after-list',[3,6,2],5,'after-user-list'],
  ['remove-before-pick',[3,6,2],5,'before-first-pick'],
]){
  const original=await run(name,counts,k,change,'original');
  const candidate=await run(name,counts,k,change,'candidate');
  assert.deepEqual(original.linkIds,candidate.linkIds);
  cases.push({name,counts,maxLinks:k,change,original,candidate});
}
console.log(JSON.stringify({source_sha256:pin,cases},null,2));
