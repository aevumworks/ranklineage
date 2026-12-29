import fs from 'node:fs/promises';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
const study=path.dirname(fileURLToPath(import.meta.url));
const dir=await fs.mkdtemp(path.join(study,'inventory-'));
const hash=raw=>createHash('sha256').update(raw).digest('hex');
try{
 const files={
  'a.test.js':"import {it,describe,expect} from 'vitest';describe('group A',()=>it('same',()=>expect(1).toBe(1)));describe('group B',()=>it('same',()=>expect(1).toBe(1)))",
  'b.test.js':"import {it,expect} from 'vitest';it('other',()=>expect(1).toBe(1));it.skip('skipped',()=>{})"
 };
 for(const [name,body] of Object.entries(files))await fs.writeFile(path.join(dir,name),body);
 const plan={tests:[
  {file:'a.test.js',ancestorTitles:['group A'],title:'same',policy:'execute'},
  {file:'a.test.js',ancestorTitles:['group B'],title:'same',policy:'execute'},
  {file:'b.test.js',ancestorTitles:[],title:'other',policy:'execute'},
  {file:'b.test.js',ancestorTitles:[],title:'skipped',policy:'skip'}
 ]};
 const planPath=path.join(dir,'plan.json');const planBytes=JSON.stringify(plan);await fs.writeFile(planPath,planBytes);
 const binary=path.join(study,'node_modules/vitest/vitest.mjs');
 const common=['--root',dir,'--maxWorkers=1','--no-file-parallelism'];
 const list=spawnSync(process.execPath,[binary,'list',...common,'--json'],{encoding:'utf8',timeout:60000});
 if(list.status!==0)throw Error(list.stderr);
 const listed=JSON.parse(list.stdout).length;
 const output=[];
 for(const [name,extra] of Object.entries({full:[],filtered:['a.test.js'],pattern:['--testNamePattern','group A']})){
  const report=path.join(dir,name+'.json');
  const v=spawnSync(process.execPath,[binary,'run',...common,...extra,'--reporter=json','--outputFile',report],{encoding:'utf8',timeout:60000});
  if(v.status!==0)throw Error(v.stderr);
  const raw=await fs.readFile(report);
  const r=spawnSync(process.env.PYTHON||'python',['-S','-B',path.join(study,'../../vitest_inventory_receipt.py'),planPath,report,'--plan-sha256',hash(planBytes),'--report-sha256',hash(raw),'--report-root',dir],{encoding:'utf8'});
  if(r.status!==(name==='full'?0:1))throw Error(r.stderr+' '+r.stdout);
  output.push({case:name,vitest_exit:v.status,receipt:JSON.parse(r.stdout)});
 }
 console.log(JSON.stringify({listed_runnable:listed,planned:plan.tests.length,cases:output},null,2));
}finally{await fs.rm(dir,{recursive:true,force:true})}
