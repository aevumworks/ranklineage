// Read-only replay of a pinned public predicate. Never load the macOS suite.
import fs from "node:fs";
import crypto from "node:crypto";
import assert from "node:assert/strict";
const [dailyPath,helperPath]=process.argv.slice(2);
function pinned(path,sha){
  const data=fs.readFileSync(path);
  assert.equal(crypto.createHash("sha256").update(data).digest("hex"),sha);
  return data.toString("utf8");
}
const daily=pinned(dailyPath,"a55f231739f6eb0b1dec1262f4b7247d9f699c9fc4685a90e2943f3297d2d6c9");
const helper=pinned(helperPath,"c8ba9f3ac7f07c11738f4a1d2d09a96cfa6022f3e2fb65e823c809bdf3088227");
assert.ok(helper.includes("return plaintext of (item 1 of matches)"));
const match=daily.match(/passed: (uiUsed && found && hasA && hasB && userNotesIntact),/g);
assert.equal(match.length,1);
const expression=match[0].slice("passed: ".length,-1);
// Only the explicitly admitted Boolean expression is executed.
assert.equal(expression,"uiUsed && found && hasA && hasB && userNotesIntact");
const old=new Function("uiUsed","found","hasA","hasB","userNotesIntact","return "+expression);
const choices=[[false,false],[true,false],[false,true],[true,true]];
function* grids(n){if(n===0){yield [];return;}for(const tail of grids(n-1))for(const x of choices)yield [x,...tail];}
function run(states,ui,count){
  const first=states[0]??[false,false];
  return old(ui,states.length>0,first[0],first[1],count);
}
let cases=0,firstPass=0,uniquePass=0,anyPass=0,reverseChanges=0,orderSensitive=0;
for(let n=0;n<=4;n++)for(const states of grids(n))for(const ui of [false,true])for(const count of [false,true]){
  cases++;const good=states.filter(([a,b])=>a&&b).length;
  const guard=ui&&count;
  const first=run(states,ui,count);
  firstPass+=Number(first);uniquePass+=Number(guard&&n===1&&good===1);anyPass+=Number(guard&&good>0);
  if(first!==run([...states].reverse(),ui,count))reverseChanges++;
  if(guard&&good>0&&good<n)orderSensitive++;
  assert.equal(first,guard&&states.length>0&&states[0][0]&&states[0][1]);
}
console.log(JSON.stringify({cases,firstPass,uniquePass,anyPass,reverseChanges,orderSensitive,
  source:"baa163388559024af299922798d278209efe9f49",native_app_executed:false}));
