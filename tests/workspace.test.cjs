const {test}=require('node:test');
const assert=require('node:assert/strict');
const M=require('../model.js'), W=require('../workspace.js');
const tasks=(db,id)=>W.tasks(M.view(db,id),M.people[id].role,M.people);
const items=(db,id)=>W.index(M.view(db,id),M.people[id].role,M.people,{});
test('Student actions reflect the last seat, prior pass and own results',()=>{
 const db=M.empty();
 assert.deepEqual(tasks(db,'S01').map(t=>[t.code,t.group]),[['CSE210','ready'],['CSE220','ready'],['CSE310','blocked']]);
 const registered=M.apply(db,'S01',{action:'register',code:'CSE210'});
 assert.equal(tasks(registered,'S02').find(t=>t.code==='CSE210').group,'blocked');
 assert.equal(tasks(registered,'S01').find(t=>t.code==='CSE210').group,'waiting');
 assert.equal(tasks(registered,'S02').find(t=>t.code==='CSE310').group,'ready');
});
test('Student tasks and finder do not reveal staff records or hidden marks',()=>{
 const db=M.example();
 const visible=JSON.stringify([items(db,'S01'),tasks(db,'S01')]);
 assert.doesNotMatch(visible,/laboratory|practical|Dawit|Submitted|Returned|82|67|91|S02|S01-CSE/);
 assert.equal(tasks(db,'S02').find(t=>t.code==='CSE220').group,'done');
});
test('Instructor prioritises the assigned correction and sees no unrelated entries',()=>{
 const db=M.example();
 assert.equal(tasks(db,'I01')[0].action,'mark:S01-CSE220');
 assert.match(tasks(db,'I01')[0].description,/practical/);
 assert.doesNotMatch(JSON.stringify([tasks(db,'I02'),items(db,'I02')]),/CSE210|CSE220|Hana|practical/);
 assert.equal(tasks(db,'I02')[0].action,'mark:S02-CSE310');
});
test('Registrar sees the latest review task and loses the action on publication',()=>{
 const db=M.example();
 const task=tasks(db,'R01')[0];
 assert.equal(task.action,'review:S01-CSE210');
 assert.equal(task.version,4);assert.match(task.description,/laboratory/);
 const next=M.apply(db,'R01',{action:'publish',id:'S01-CSE210',version:4});
 assert.equal(tasks(next,'R01').filter(t=>t.group==='ready').length,0);
 assert.equal(tasks(next,'S01').find(t=>t.code==='CSE210').group,'done');
});
test('Search handles mixed case, spaces and combined filters without changing records',()=>{
 const db=M.example(),snap=JSON.stringify(db);
 const result=items(db,'R01').filter(i=>W.matches('  s01  csE210  v4 ',i.title,i.hint));
 assert.equal(result.length,1);
 assert.equal(result[0].action,'review:S01-CSE210');
 assert.equal(JSON.stringify(db),snap);
});
test('Portal groups keep student, assessment and Registrar pages separate',()=>{
 const pages=role=>W.groups(role).flatMap(([, ...ids])=>ids);
 assert.deepEqual(pages('Student'),['dashboard','tasks','courses','registrations','results']);
 assert.ok(!pages('Instructor').includes('review'));
 assert.ok(!pages('Registrar').includes('marks'));
});
