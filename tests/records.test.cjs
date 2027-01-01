const {test}=require('node:test'),assert=require('node:assert/strict');
const M=require('../model.js'),R=require('../records.js');
const db=M.example();
const read=(who,page,opt={},d=db)=>R.read(M.view(d,who),M.people[who].role,page,M.people,opt);
test('Student lists are built only from their own projected records',()=>{
 for(const page of ['courses','registrations','results']){
  const list=read('S01',page);
  assert.doesNotMatch(JSON.stringify(list),/Dawit|S02|laboratory|practical|Submitted|Returned|82|67|91/);
  assert.equal(read('S01',page,{query:'v4'}).count,0);
 }
 assert.equal(read('S01','results',{filter:'Registered'}).count,2);
 assert.equal(read('S02','results',{filter:'Published'}).rows[0].values.mark,91);
});
test('Seat eligibility and prerequisite message depend on the student',()=>{
 assert.deepEqual(read('S01','courses',{filter:'Prerequisite'}).rows.map(x=>x.code),['CSE310']);
 assert.deepEqual(read('S02','courses',{filter:'Full'}).rows.map(x=>x.code),['CSE210']);
 assert.equal(read('S02','courses',{filter:'Eligible'},M.empty()).count,3);
});
test('Roster filtering combines class, version, name and state inside an assignment',()=>{
 const opt={section:'CSE220',query:'v3  HANA',filter:'Returned'};
 const list=read('I01','roster',opt);
 assert.equal(list.total,3);assert.equal(list.count,1);
 assert.equal(list.rows[0].record.id,'S01-CSE220');
 assert.equal(list.tabs.find(t=>t.value==='Published').count,0);
 assert.equal(read('I02','roster',opt).count,0);
 assert.deepEqual(read('I02','classes').rows.map(r=>r.code),['CSE310']);
 assert.equal(read('I01','classes',{order:'-progress'}).rows[0].values.progress,1);
});
test('Numeric ordering covers zero and keeps an unmarked row last in either direction',()=>{
 const unmarked=M.apply(M.empty(),'S01',{action:'register',code:'CSE210'});
 const enrolled=M.apply(M.apply(unmarked,'S01',{action:'register',code:'CSE220'}),'S02',{action:'register',code:'CSE220'});
 const first=M.apply(enrolled,'I01',{action:'submit',id:'S02-CSE220',version:1,mark:91});
 const zero=M.apply(first,'I01',{action:'submit',id:'S01-CSE220',version:1,mark:0});
 for(const [order,want] of [['mark',[0,91,null]],['-mark',[91,0,null]]]){
  assert.deepEqual(read('I01','roster',{order},zero).rows.map(r=>r.values.mark),want);
 }
});
test('Event pagination, sort reversal and search use the same filtered set',()=>{
 assert.deepEqual(read('R01','events',{offset:5}).rows.map(r=>r.record.seq),[6,5,4,3,2]);
 assert.equal(read('R01','events',{offset:20}).start,10);
 assert.equal(read('R01','events',{order:'oldest'}).rows[0].record.seq,1);
 const q=read('R01','events',{query:'sara cse210 V4',offset:10});
 assert.equal(q.start,0);assert.equal(q.count,1);assert.equal(q.rows[0].record.actor,'I01');
 assert.equal(read('I01','events').count,0);
});
test('Each queue is restricted to its own record state',()=>{
 for(const [who,page,state] of [['I02','marks','Registered'],['I01','submitted','Submitted'],['I01','returned','Returned'],['R01','review','Submitted'],['R01','published','Published'],['R01','returned','Returned']]){
  assert.deepEqual(read(who,page).rows.map(i=>i.record.state),[state]);
 }
});
test('Only fields for the selected action are passed to the model',()=>{
 const from={actor:'S02',code:'CSE210',id:'S01-CSE210',version:2,reason:'  Check   ',mark:0,record:{private:true},series:'sample',draft:'draft'};
 const cmd=(actor,action)=>R.action(actor,{...from,action});
 assert.deepEqual(cmd('S01','register'),{actor:'S01',action:'register',code:'CSE210'});
 assert.deepEqual(cmd('I01','submit'),{actor:'I01',action:'submit',id:from.id,version:2,mark:0});
 assert.deepEqual(cmd('R01','return'),{actor:'R01',action:'return',id:from.id,version:2,reason:'Check'});
 assert.deepEqual(cmd('R01','publish'),{actor:'R01',action:'publish',id:from.id,version:2});
 assert.throws(()=>cmd('R01','edit-mark'));
});
