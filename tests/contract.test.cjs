const {test}=require('node:test'),assert=require('node:assert/strict');
const M=require('../model.js'),R=require('../records.js');
const examples=require('../docs/Interface-examples.json');
test('Interface examples replay the correction, rejected decision and scoped release',()=>{
 let db=M.empty();
 const check=views=>{
  for(const [actor,want] of Object.entries(views)){
   const view=M.view(db,actor);
   assert.deepEqual(view.rows.find(r=>r.id==='S01-CSE210')??null,want);
   assert.equal(view.events.length,actor==='R01'?db.events.length:0);
  }
 };
 for(const {request,response,error} of examples.sequence){
  const command=R.action(request.actor,request);
  assert.deepEqual(command,request);
  if(error){
   const before=JSON.stringify(db);
   assert.throws(()=>M.apply(db,request.actor,command),error);
   assert.equal(JSON.stringify(db),before);
   check(examples.viewsAtRevision4);
  }else{
   db=M.apply(db,request.actor,command);
   const {id,state,version}=db.rows[0];
   assert.deepEqual({id,state,version},response);
  }
 }
 assert.equal(db.events.length,5);
 check(examples.viewsAfterRelease);
});
