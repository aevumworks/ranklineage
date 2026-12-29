import fs from 'node:fs/promises';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {fileURLToPath,pathToFileURL} from 'node:url';
import path from 'node:path';
const study=path.dirname(fileURLToPath(import.meta.url));
const pin='b3e06862a4b2c70a73da35c4571657376d2026f025f7ed51d20f1d3dab5e6692';
const src=await fs.readFile(process.argv[2]);
if(createHash('sha256').update(src).digest('hex')!==pin)throw Error('upstream source pin mismatch');
const temp=await fs.mkdtemp(path.join(study,'fixture-'));
try{
 const code=path.join(temp,'eval-report.ts');await fs.writeFile(code,src,{flag:'wx'});
 const {summarizeReports}=await import(pathToFileURL(code).href);
 const specs={
  mixed:"import {it,expect} from 'vitest'; it('works',()=>expect(2).toBe(2));it.skip('omitted',()=>{});it.todo('future')",
  fail:"import {it,expect} from 'vitest';it('works',()=>expect(2).toBe(2));it('fails',()=>expect(2).toBe(3));it.skip('omitted',()=>{})",
  none:"import {it} from 'vitest';it.skip('omitted',()=>{});it.todo('future')",
  duplicate:"import {describe,it,expect} from 'vitest';describe('group A',()=>it('same title',()=>expect(2).toBe(2)));describe('group B',()=>it('same title',()=>expect(2).toBe(3)))",
  setup:"import {beforeAll,it} from 'vitest';beforeAll(()=>{throw Error('synthetic fixture setup failure')});it('cannot run',()=>{})"
 };
 const output=[];
 for(const [name,body] of Object.entries(specs)){
  const dir=path.join(temp,name);await fs.mkdir(dir);await fs.writeFile(path.join(dir,'suite.test.js'),body);
  const report=path.join(dir,'report.json');
  const v=spawnSync(process.execPath,[path.join(study,'node_modules/vitest/vitest.mjs'),'run','--root',dir,'--reporter=json','--outputFile',report,'--maxWorkers=1','--no-file-parallelism'],{encoding:'utf8',timeout:60000});
  const wantExit=['fail','duplicate','setup'].includes(name)?1:0;
  if(v.status!==wantExit)throw Error(name+' unexpected Vitest exit '+v.status+' '+v.stderr);
  const raw=await fs.readFile(report);const sha=createHash('sha256').update(raw).digest('hex');
  const upstream=await summarizeReports(dir);
  if(upstream.models.length!==1)throw Error('unexpected upstream model count');
  const m=upstream.models[0];
  const result=spawnSync(process.env.PYTHON||'python',['-S','-B',path.join(study,'../../vitest_eval_receipt.py'),report,'--report-sha256',sha],{encoding:'utf8'});
  if(result.status!==0)throw Error(result.stderr);
  output.push({case:name,vitest_exit:v.status,legacy:{cases:m.totalCases,total:m.totalRuns,passed:m.passedRuns,failed:m.totalRuns-m.passedRuns},receipt:JSON.parse(result.stdout)});
 }
 console.log(JSON.stringify(output,null,2));
}finally{await fs.rm(temp,{recursive:true,force:true})}
