/* Run with node --test tests/model.test.cjs. No package install required. */
const test=require('node:test');
const assert=require('node:assert/strict');
const M=require('../model.js');
const course='CSE210', id='S01-CSE210';
const register={action:'register',code:course};
const registered=()=>M.apply(M.empty(),'S01',register);
const submit=(db,version,mark)=>M.apply(db,'I01',{action:'submit',id,version,mark});
const review=(db,version,action='publish',reason='')=>M.apply(db,'R01',{action,id,version,reason});
const throws=(fn,status)=>assert.throws(fn,e=>e.status===status);
test('Starting identities and offering capacities',()=>{
 assert.equal(Object.keys(M.people).length,5);
 assert.deepEqual(M.view(M.empty(),'S01').offerings.map(c=>[c.code,c.left]),[['CSE210',1],['CSE220',3],['CSE310',2]]);
});
test('Last seat, duplicate, roster and unassigned instructor',()=>{
 const db=registered();
 throws(()=>M.apply(db,'S02',register),409);throws(()=>M.apply(db,'S01',register),409);
 assert.equal(M.view(db,'I01').rows.length,1);
 assert.equal(M.view(db,'I02').rows.length,0);
 assert.equal(M.view(db,'S02').offerings[0].status,'Full');
 assert.equal(db.events.length,1);
});
test('Registering does not satisfy a prerequisite',()=>{
 const cmd={action:'register',code:'CSE310'};
 throws(()=>M.apply(registered(),'S01',cmd),409);
 const db=M.apply(registered(),'S02',cmd);assert.equal(M.view(db,'I02').rows[0].student,'S02');
});
test('Whole marks, including zero and one hundred',()=>{
 for(const n of [0,100])assert.equal(submit(registered(),1,n).rows[0].mark,n);
 for(const n of ['',null,' ','1.5',Infinity,-1,101,'8.0'])throws(()=>submit(registered(),1,n),400);
});
test('Role checks, absent reason, premature release and repeated submission',()=>{
 let db=registered();throws(()=>review(db,1),409);
 for(const actor of ['I02','S01','R01'])throws(()=>M.apply(db,actor,{action:'submit',version:1,id,mark:78}),403);
 db=submit(db,1,78);
 throws(()=>submit(db,2,79),409);throws(()=>review(db,2,'return',' '),400);
 throws(()=>M.apply(db,'I01',{action:'publish',id,version:2}),403);
});
test('Correction, stale publication, event count, student visibility and lock',()=>{
 let db=registered();db=submit(db,1,78);
 assert.equal(M.view(db,'R01').rows[0].mark,78);
 const msg='Please check the laboratory total.';
 db=review(db,2,'return',msg);
 assert.equal(M.view(db,'I01').rows[0].reason,msg);
 assert.ok(!JSON.stringify(M.view(db,'S01')).includes(msg));
 db=submit(db,3,82);assert.equal(M.view(db,'S01').rows[0].mark,null);
 const copy=JSON.stringify(db);throws(()=>review(db,2),409);assert.equal(JSON.stringify(db),copy);
 db=review(db,4);assert.deepEqual(db.events.map(e=>e.state),['Registered','Submitted','Returned','Submitted','Published']);
 assert.deepEqual(db.events.map(e=>e.version),[1,2,3,4,5]);
 assert.equal(M.view(db,'S01').rows[0].mark,82);
 assert.equal(M.view(db,'S02').rows.length,0);assert.deepEqual(M.view(db,'I01').events,[]);
 throws(()=>submit(db,5,60),409);throws(()=>review(db,5,'return','Edit'),409);
});
test('The worked example is separate from the fresh start',()=>{
 const db=M.example();assert.equal(db.rows.length,4);assert.equal(M.empty().events.length,0);
 assert.equal(M.view(db,'S01').rows.filter(r=>r.mark!==null).length,0);
 assert.equal(db.rows.find(r=>r.id===id).version,4);
});

test('Add sets are atomic and a drop releases the seat without reviving an old mark form',()=>{
 const S=require('../states.js'),empty=M.empty();
 const add=offerings=>({action:'registry.add',term:'T1',offerings});
 const drop={action:'registry.drop',term:'T1',offering:course,version:1};
 throws(()=>M.apply(empty,'S01',add([course,'CSE310'])),409);
 throws(()=>M.apply(empty,'S01',add([course,course])),409);
 assert.equal(empty.rows.length,0);
 const db=M.apply(empty,'S01',add([course,'CSE220']));
 throws(()=>M.apply(db,'I01',drop),403);
 throws(()=>M.apply(db,'S02',drop),409);
 throws(()=>M.apply(submit(db,1,75),'S01',drop),409);
 const left=S.decode(JSON.stringify(M.apply(db,'S01',drop)));
 assert.equal(M.view(left,'I01').rows.length,1);
 assert.equal(M.view(left,'S02').offerings[0].left,1);
 throws(()=>M.apply(left,'S01',drop),409);
 throws(()=>submit(left,2,70),409);
 const back=S.decode(JSON.stringify(M.apply(left,'S01',register)));
 throws(()=>submit(back,1,70),409);
 throws(()=>M.apply(back,'S01',drop),409);
 assert.equal(submit(back,3,70).events.at(-1).state,'Submitted');
});
