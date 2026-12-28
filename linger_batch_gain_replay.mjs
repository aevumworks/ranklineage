import fs from 'node:fs/promises';
import {stripTypeScriptTypes} from 'node:module';
import {createHash} from 'node:crypto';
const source=await fs.readFile(process.argv[2],'utf8');
if(createHash('sha256').update(source).digest('hex')!=='0ac2426c762918c66a60b852fe087f334d30867920a8b17e7a3f68525a05b723')throw Error('source pin');
const {AdaptiveLimit}=await import('data:text/javascript;base64,'+Buffer.from(stripTypeScriptTypes(source,{mode:'transform'})).toString('base64'));
const cases=[];
for(const delta of [-1,0,1]){
 let total=0,falseRejection=0,falseAcceptance=0,promoted=0,blocked=0,first=null;
 for(let k=91;k<=1000;k++)for(let out=64;out<=1000;out+=13){
  const a=new AdaptiveLimit({initial:1,max:8,strategy:'batch_tps'});
  const base={batchKey:'fixture',concurrency:1,sampleCount:2,totalInputTokens:400,totalOutputTokens:out,wallMs:11*k,now:100};
  const trial={...base,concurrency:2,wallMs:10*k+delta,now:200};
  const expected=10n*BigInt(trial.totalOutputTokens)*BigInt(base.wallMs)>=11n*BigInt(base.totalOutputTokens)*BigInt(trial.wallMs);
  a.observeBatch(base);
  if(!a.canStartBatchProbe(101,'fixture'))throw Error('baseline not ready');
  a.startProbe();
  const result=a.observeBatch(trial),won=result.outcome==='win_recorded';
  if(expected&&!won){falseRejection++;first??={base_ms:base.wallMs,trial_ms:trial.wallMs,output_tokens:out,outcome:result.outcome};}
  if(!expected&&won)falseAcceptance++;
  if(won){
   if(!a.canStartBatchProbe(201,'fixture'))throw Error('second probe blocked');
   a.startProbe();
   if(a.observeBatch({...trial,now:300}).outcome==='promoted')promoted++;
  }else if(!a.canStartBatchProbe(201,'fixture'))blocked++;
  total++;
 }
 cases.push({trial_wall_delta_ms:delta,total,false_rejections:falseRejection,false_acceptances:falseAcceptance,promoted,blocked_after_first:blocked,first});
}
console.log(JSON.stringify({source_pinned:true,model_called:false,cases},null,2));
