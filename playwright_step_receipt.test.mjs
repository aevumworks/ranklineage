import test from 'node:test';
import assert from 'node:assert/strict';
import {review,fromPlaywright} from './playwright_step_receipt.mjs';
const plan=[{id:'a',steps:[['setup'],['body'],['body','inner'],['cleanup']]}];
test('green result cannot replace missing explicit step evidence',()=>{
 const r=review(plan,[{id:'a',status:'passed',steps:[['body'],['body','inner']]}]);
 assert.equal(r.matched,false);assert.deepEqual(r.rows[0].missing,[['setup'],['cleanup']]);
});
test('same step multiplicity but reordered is not equivalent',()=>{
 const p=[{id:'x',steps:[['x'],['y'],['x']]}];const a=[{id:'x',status:'passed',steps:[['x'],['x'],['y']]}];
 const r=review(p,a);assert.equal(r.matched,false);assert.deepEqual(r.rows[0].missing,[]);assert.deepEqual(r.rows[0].extra,[]);
});
test('independent nested paths and status',()=>{
 const a=[{id:'a',status:'passed',steps:plan[0].steps}];
 assert.equal(review(plan,a).matched,true);a[0].status='failed';assert.equal(review(plan,a).matched,false);
});
test('native-shaped one-attempt projection and rejection',()=>{
 const report={suites:[{specs:[{title:'a',tests:[{results:[{status:'passed',steps:[{title:'setup'},{title:'body',steps:[{title:'inner'}]},{title:'cleanup'}]}]}]}]}]};
 assert.equal(review(plan,fromPlaywright(report)).matched,true);
 report.suites[0].specs[0].tests[0].results.push({status:'passed'});assert.throws(()=>fromPlaywright(report));
});
