import fs from 'node:fs/promises';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
const root=path.dirname(fileURLToPath(import.meta.url));
const temp=await fs.mkdtemp(path.join(root,'retry-fixture-'));
const cases=[];
try{
 for(const [name,opts,firstPass,expectedExit] of [
  ['stable','{}',1,0],['retry_once','{retry:2}',2,0],['retry_twice','{retry:2}',3,0],['never_pass','{retry:2}',4,1],['repeat_pass','{repeats:2}',1,0]
 ]){
  const dir=path.join(temp,name);await fs.mkdir(dir);
  const trace=path.join(dir,'trace.jsonl'), report=path.join(dir,'report.json');
  const code=`import {it,expect} from 'vitest';import {appendFileSync} from 'node:fs';let count=0;it('fixture',${opts},()=>{const attempt=++count;const passed=attempt>=${firstPass};appendFileSync(${JSON.stringify(trace)},JSON.stringify({attempt,status:passed?'passed':'failed'})+'\\n');expect(passed).toBe(true)})`;
  await fs.writeFile(path.join(dir,'fixture.test.js'),code);
  const r=spawnSync(process.execPath,[path.join(root,'node_modules/vitest/vitest.mjs'),'run','--root',dir,'--reporter=json','--outputFile',report,'--maxWorkers=1','--no-file-parallelism'],{encoding:'utf8',timeout:60000});
  if(r.status!==expectedExit)throw Error(name+' exit '+r.status+' '+r.stderr);
  const raw=JSON.parse(await fs.readFile(report,'utf8'));
  const events=(await fs.readFile(trace,'utf8')).trim().split('\n').map(JSON.parse);
  const assertion=raw.testResults[0].assertionResults[0];
  cases.push({case:name,exit:r.status,report:{total:raw.numTotalTests,passed:raw.numPassedTests,failed:raw.numFailedTests,success:raw.success,assertion_status:assertion.status,retry_count_present:Object.hasOwn(assertion,'retryCount'),repeat_count_present:Object.hasOwn(assertion,'repeatCount')},trace:events});
 }
 console.log(JSON.stringify({vitest:'3.2.4',cases},null,2));
}finally{await fs.rm(temp,{recursive:true,force:true});}
