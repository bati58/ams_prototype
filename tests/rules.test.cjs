const {test}=require('node:test');
const assert=require('node:assert/strict');
const M=require('../model.js');
const P=require('../policy.js');
const code='CSE210', id='S01-CSE210';
const enrol=()=>M.apply(M.empty(),'S01',{action:'register',code});
const ready=()=>M.apply(enrol(),'I01',{action:'submit',id,version:1,mark:78});
function deny(db,actor,cmd,status) {
  const snapshot=JSON.stringify(db);
  assert.throws(()=>M.apply(db,actor,cmd),e=>e.status===status);
  assert.equal(JSON.stringify(db),snapshot);
}
test('P-01 to P-04 · decision data and saved registration agree',()=>{
  const db=enrol();
  const mine=M.view(db,'S01'), other=M.view(db,'S02');
  assert.equal(mine.offerings[0].registered,true);
  assert.equal(other.offerings[0].left,0);
  assert.equal(mine.offerings[2].qualified,false);
  assert.equal(other.offerings[2].qualified,true);
  assert.deepEqual(M.view(db,'I01').offerings.map(o=>o.code),['CSE210','CSE220']);
  assert.deepEqual(M.view(db,'I02').offerings.map(o=>o.code),['CSE310']);
  assert.deepEqual(mine.events,[]);
  deny(db,'S02',{action:'register',code},409);
  deny(db,'I02',{action:'register',code:'CSE220'},403);
});
test('P-06 and P-07 · require a single mark and an assigned instructor',()=>{
  const db=enrol();
  for(const mark of [[22],true,{},'','-1','100.5','1e1'])deny(db,'I01',{action:'submit',id,version:1,mark},400);
  for(const actor of ['I02','unknown','S02','R01',['I01']])deny(db,actor,{action:'submit',id,version:1,mark:0},403);
  assert.throws(()=>M.view(db,'unknown'),e=>e.status===403);
  deny(db,'S01',{action:'return',id:'absent',version:1,reason:'x'},403);
});
test('P-08 and P-09 · return comment reaches the assigned instructor only in the class view',()=>{
  const db=ready();
  const send=reason=>({action:'return',id,version:2,reason});
  for(const reason of ['   ','a'.repeat(301),false,{},[]])deny(db,'R01',send(reason),400);
  const next=M.apply(db,'R01',send('b'.repeat(300)));
  assert.equal(M.view(next,'I01').rows[0].reason.length,300);
  assert.equal(M.view(next,'I02').rows.length,0);
  assert.deepEqual(M.view(next,'S01').rows,[{id,code,student:'S01',state:'Registered',mark:null}]);
  deny(next,'I01',{action:'submit',id,version:1,mark:82},409);
  deny(next,'R01',{action:'publish',id,version:3},409);
});
test('P-10 · stale publication and stale return leave version 4 intact',()=>{
  const db=M.example();
  for(const action of ['return','publish'])deny(db,'R01',{action,id,version:2,reason:'outdated'},409);
  assert.equal(M.view(db,'R01').rows.find(r=>r.id===id).mark,82);
  const events=db.events.filter(e=>e.id===id);
  assert.deepEqual(events.map(e=>e.version),[1,2,3,4]);
  assert.equal(events[2].reason,'Please check the laboratory total.');
  assert.ok(events.every(e=>!Object.hasOwn(e,'mark')));
});
test('P-11 and P-12 · direct publication fixture stays at three events after refused writes',()=>{
  const db=M.apply(ready(),'R01',{action:'publish',id,version:2});
  assert.equal(M.view(db,'S01').rows[0].mark,78);
  assert.deepEqual(M.view(db,'S02').rows,[]);
  deny(db,'I01',{action:'submit',id,version:3,mark:98},409);
  deny(db,'R01',{action:'return',id,version:3,reason:'change'},409);
  deny(db,'R01',{action:'publish',id,version:3},409);
  assert.equal(db.events.length,3);
  assert.deepEqual(db.events.map(e=>e.actor),['S01','I01','R01']);
  assert.ok(db.events.every((e,i)=>e.seq===i+1&&e.id===id&&e.time.endsWith('Z')));
});
test('TC-14 · evaluate all proposed bands before rounding',()=>{
  for(const [min,letter,points] of P.scale)assert.deepEqual(P.grade(min),{letter,points});
  assert.deepEqual([39.9,40,69.9,70,89.9,90].map(t=>P.grade(t).letter),['F','D','B−','B','A','A+']);
  assert.equal(P.grade(100.1),null);assert.equal(P.grade(-1),null);
});
