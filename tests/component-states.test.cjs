const {test}=require('node:test'),assert=require('node:assert/strict');
const M=require('../model.js'),S=require('../states.js');
const decode=d=>S.decode(JSON.stringify(d));
// Generate valid states through the regular transition function, using the report's Table 17 path.
function sample(step){
 let db=M.empty();
 const base={code:'CSE210',id:'S01-CSE210'};
 const path=[
  ['S01',{action:'register'}],['I01',{action:'submit',mark:78}],
  ['R01',{action:'return',reason:'Please check the laboratory total.'}],
  ['I01',{action:'submit',mark:82}],['R01',{action:'publish'}]
 ];
 path.slice(0,step).forEach(([actor,c],i)=>{
  db=M.apply(db,actor,{...base,...c,version:i},new Date(Date.UTC(2026,8,14,7,i*6)).toISOString());
 });
 return db;
}
const original=()=>sample(5);
test('Every saved transition and the earlier worked example reopen unchanged',()=>{
 for(const entry of [M.empty(),M.example(),...Array.from({length:6},(_,i)=>sample(i))])assert.deepEqual(decode(entry),entry);
});
test('Truncated or mismatched records cannot masquerade as an empty sample',()=>{
 assert.throws(()=>S.decode(''),{kind:'damaged'});
 for(const change of [
   d=>d.events.pop(),d=>d.rows.push({...d.rows[0]}),d=>d.rows[0].version=3,
   d=>d.rows[0].mark=-1,d=>d.rows[0].state='Returned',d=>d.rows[0].code='CSE220',
   d=>d.events[1].actor='I02',d=>d.events[2].reason='',d=>d.events[4].time='not a date',
   d=>d.events[0].seq=9,d=>d.events[0].id='S02-CSE210',d=>d.events[3].state='Published'
 ]){
  const db=original();change(db);assert.throws(()=>decode(db),{kind:'damaged'});
 }
});
test('Reason boundaries are enforced before a decision is prepared',()=>{
 for(const value of [null,undefined,123,'','   ','\n\t','x'.repeat(301)])assert.throws(()=>S.reason(value),{status:400});
 assert.equal(S.reason(' a '),'a');assert.equal(S.reason('x'.repeat(300)).length,300);
});
test('The three mark errors distinguish a missing value, a format problem and an invalid range',()=>{
 assert.throws(()=>M.validateMark(' '),/required/);
 assert.throws(()=>M.validateMark('70.5'),/decimals/);
 assert.throws(()=>M.validateMark('101'),/0 to 100/);
 assert.equal(M.validateMark('0'),0);assert.equal(M.validateMark('100'),100);
});
