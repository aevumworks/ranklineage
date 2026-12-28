// Local isolated candidate, only for the pinned upstream class. No queue/model calls.
import fs from 'node:fs/promises';
import {stripTypeScriptTypes} from 'node:module';
import {createHash} from 'node:crypto';
const source=await fs.readFile(process.argv[2],'utf8');
const pin='0ac2426c762918c66a60b852fe087f334d30867920a8b17e7a3f68525a05b723';
if(createHash('sha256').update(source).digest('hex')!==pin)throw Error('source pin');
function replaceOnce(s,old,value){
 if(s.split(old).length!==2)throw Error('unexpected patch extent');
 return s.replace(old,value);
}
let patched=replaceOnce(source,'const BATCH_TPS_MIN_GAIN = 1.1;',`const BATCH_TPS_GAIN_NUMERATOR = 11n;
const BATCH_TPS_GAIN_DENOMINATOR = 10n;
const BATCH_TPS_MIN_GAIN = Number(BATCH_TPS_GAIN_NUMERATOR) / Number(BATCH_TPS_GAIN_DENOMINATOR);`);
patched=replaceOnce(patched,'  readonly batchTps: number;\n  readonly avgInputTokens: number;',`  readonly batchTps: number;
  readonly totalOutputTokens: number;
  readonly wallMs: number;
  readonly avgInputTokens: number;`);
patched=replaceOnce(patched,'        batchTps,\n        avgInputTokens,',`        batchTps,
        totalOutputTokens: sample.totalOutputTokens,
        wallMs: sample.wallMs,
        avgInputTokens,`);
patched=replaceOnce(patched,'      if (ratio >= BATCH_TPS_MIN_GAIN) {',`      const canCompareExactly = [
        sample.totalOutputTokens, baseline.totalOutputTokens,
        sample.wallMs, baseline.wallMs,
      ].every(Number.isSafeInteger);
      const reachesGain = canCompareExactly
        ? BATCH_TPS_GAIN_DENOMINATOR * BigInt(sample.totalOutputTokens) * BigInt(baseline.wallMs) >=
          BATCH_TPS_GAIN_NUMERATOR * BigInt(baseline.totalOutputTokens) * BigInt(sample.wallMs)
        : ratio >= BATCH_TPS_MIN_GAIN;
      if (reachesGain) {`);
if(process.argv[3])await fs.writeFile(process.argv[3],patched,{flag:'wx'});
const load=async src=>(await import('data:text/javascript;base64,'+Buffer.from(stripTypeScriptTypes(src,{mode:'transform'})).toString('base64'))).AdaptiveLimit;
const Actual=await load(source),Candidate=await load(patched);
function run(Type,b,t){
 const a=new Type({initial:1,max:8,strategy:'batch_tps'});
 if(a.observeBatch(b).outcome!=='baseline_recorded')throw Error('baseline');
 if(!a.canStartBatchProbe(b.now+1,b.batchKey))throw Error('baseline not usable');
 a.startProbe();
 const first=a.observeBatch(t);
 let second=null;
 if(first.outcome==='win_recorded'){
  if(!a.canStartBatchProbe(t.now+1,b.batchKey))throw Error('second probe not usable');
  a.startProbe();
  second=a.observeBatch({...t,now:t.now+100});
 }
 return {first:first.outcome,second:second?.outcome??null,confirmed:a.value,blocked:!a.canStartBatchProbe(t.now+1,b.batchKey)};
}
const cases=[];
for(const delta of [-1,0,1]){
 let tested=0,mismatches=0,promoted=0,originalDisagreement=0;
 for(let k=91;k<=1000;k++)for(let out=64;out<=1000;out+=13){
  const b={batchKey:'fixture',concurrency:1,sampleCount:2,totalInputTokens:400,totalOutputTokens:out,wallMs:11*k,now:100};
  const t={...b,concurrency:2,wallMs:10*k+delta,now:200};
  const expected=10n*BigInt(t.totalOutputTokens)*BigInt(b.wallMs)>=11n*BigInt(b.totalOutputTokens)*BigInt(t.wallMs);
  const a=run(Actual,b,t),v=run(Candidate,b,t);
  tested++;
  if((v.first==='win_recorded')!==expected||(v.confirmed===2)!==expected)mismatches++;
  if(v.confirmed===2)promoted++;
  if(a.first!==v.first)originalDisagreement++;
 }
 cases.push({trial_wall_delta_ms:delta,tested,mismatches,promoted,original_disagreement:originalDisagreement});
}
let fractionalFallback=0;
for(const ms of [1001.5,999.25,5000.5,9999.5]){
 for(const gain of [1.05,1.1,1.2]){
  const b={batchKey:'fixture',concurrency:1,sampleCount:2,totalInputTokens:400,totalOutputTokens:100,wallMs:ms,now:100};
  const t={...b,concurrency:2,wallMs:ms/gain,now:200};
  if(JSON.stringify(run(Actual,b,t))!==JSON.stringify(run(Candidate,b,t)))throw Error('fractional fallback changed');
  fractionalFallback++;
 }
}
if(cases.some(c=>c.mismatches))throw Error('candidate mismatch');
console.log(JSON.stringify({source_pinned:true,model_called:false,cases,fractional_fallback_matches:fractionalFallback},null,2));
