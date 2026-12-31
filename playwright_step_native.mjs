import {mkdtempSync,writeFileSync,readFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,resolve} from 'node:path';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {fromPlaywright,review} from './playwright_step_receipt.mjs';
const pkg=resolve(process.argv[2]),version=JSON.parse(readFileSync(join(pkg,'package.json'),'utf8')).version;
const dir=mkdtempSync(join(tmpdir(),'step-receipt-'));
const trace=join(dir,'independent.jsonl'),out=join(dir,'report.json');
const plan=[
 {id:'control',steps:[['first'],['second'],['second','nested']]},
 {id:'hooks',steps:[['seed'],['seed','nested'],['main'],['clean']]},
 {id:'fixture',steps:[['fixture setup'],['fixture setup','nested'],['main'],['fixture teardown']]}
];
const intro=`const {test:base}=require(${JSON.stringify(pkg)});
const fs=require('node:fs');
const trace=${JSON.stringify(trace)};
const record=(id,path)=>fs.appendFileSync(trace,JSON.stringify({id,path})+'\\n');
`;
try{
 writeFileSync(join(dir,'playwright.config.cjs'),'module.exports={testDir:".",workers:1,retries:0,reporter:"json"};');
 writeFileSync(join(dir,'control.spec.cjs'),intro+`
 base('control',async()=>{await base.step('first',async()=>record('control',['first']));await base.step('second',async()=>{record('control',['second']);await base.step('nested',async()=>record('control',['second','nested']));});});`);
 writeFileSync(join(dir,'hooks.spec.cjs'),intro+`
 base.beforeEach(async()=>{await base.step('seed',async()=>{record('hooks',['seed']);await base.step('nested',async()=>record('hooks',['seed','nested']));});});
 base.afterEach(async()=>{await base.step('clean',async()=>record('hooks',['clean']));});
 base('hooks',async()=>{await base.step('main',async()=>record('hooks',['main']));});`);
 writeFileSync(join(dir,'fixture.spec.cjs'),intro+`
 const test=base.extend({sample:async({},use)=>{await base.step('fixture setup',async()=>{record('fixture',['fixture setup']);await base.step('nested',async()=>record('fixture',['fixture setup','nested']));});await use(7);await base.step('fixture teardown',async()=>record('fixture',['fixture teardown']));}});
 test('fixture',async({sample})=>{if(sample!==7)throw Error('fixture');await test.step('main',async()=>record('fixture',['main']));});`);
 const run=spawnSync(process.execPath,[join(pkg,'cli.js'),'test','--config',join(dir,'playwright.config.cjs')],{cwd:dir,encoding:'utf8',env:{...process.env,PLAYWRIGHT_JSON_OUTPUT_FILE:out},timeout:30000});
 if(run.status!==0)throw Error('native fixture failed: '+run.stderr+' '+run.stdout);
 const journal=readFileSync(trace,'utf8').trim().split('\n').map(JSON.parse);
 const independentlyObserved=plan.map(p=>({id:p.id,status:'passed',steps:journal.filter(x=>x.id===p.id).map(x=>x.path)}));
 if(journal.length!==plan.reduce((n,p)=>n+p.steps.length,0)||!review(plan,independentlyObserved).matched)throw Error('fixture trace differs from approved plan');
 const actual=fromPlaywright(JSON.parse(readFileSync(out,'utf8')));
 const r=review(plan,actual);
 console.log(JSON.stringify({playwright:version,exit:run.status,expectedSteps:plan.reduce((n,p)=>n+p.steps.length,0),actualSteps:actual.reduce((n,p)=>n+p.steps.length,0),traceMatches:true,report:r,resultSha256:createHash('sha256').update(JSON.stringify(r)).digest('hex')},null,2));
}finally{rmSync(dir,{recursive:true,force:true});}
