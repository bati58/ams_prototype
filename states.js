// Validate offline samples and form input before saving changes.
const ComponentStates = ((M)=>{
 const issue=(status,message,kind='write')=>Object.assign(new Error(message),{status,kind});
 const readFailure=()=>issue(503,'The browser could not read the selected sample. Check that site storage is available, then retry.','read');
 const writeFailure=()=>issue(503,'Could not save in this browser. No record or event changed. Free storage and try again.');
 const invalid=()=>issue(503,'This saved sample is incomplete or unreadable. The original is still in browser storage. Retry, open the other sample or reset this one explicitly.','damaged');
 function reason(value){
  const msg=typeof value==='string'?value.trim():'';
  if(!msg)throw issue(400,'Explain what the instructor needs to check. Spaces alone do not count.');
  if(value.length>M.reasonLimit)throw issue(400,'Shorten the reason to '+M.reasonLimit+' characters or fewer.');
  return msg;
 }
 // Structural checks protect the demo from accidental truncation. They do not authenticate a user.
 function decode(raw,catalog=null){
  try{
   const db=JSON.parse(raw);
   if(typeof db.series!=='string'||!db.series||!Array.isArray(db.rows)||!Array.isArray(db.events))throw invalid();
   const rows=new Map(),latest=new Map();
   const courses=catalog||M.courses;
   const offering=r=>courses.find(c=>c.offering===(r.offering||r.code)&&c.code===r.code);
   for(const r of db.rows){
    const c=offering(r);
    if(!c||!Object.hasOwn(M.people,r.student)||M.people[r.student].role!=='Student'||
       r.id!==M.rowId(r.student,c.offering)||rows.has(r.id)||!Number.isSafeInteger(r.version)||r.version<1)throw invalid();
    const numeric=catalog?Number.isFinite:Number.isInteger;
    if(['Registered','Dropped'].includes(r.state)?r.mark!==null:!numeric(r.mark)||r.mark<0||r.mark>100)throw invalid();
    rows.set(r.id,r);
   }
   for(const c of courses)if(db.rows.filter(r=>M.active(r)&&(r.offering||r.code)===c.offering).length>c.capacity)throw invalid();
   for(const [i,e] of db.events.entries()){
    const r=rows.get(e.id),prior=latest.get(e.id);
    if(!r||e.seq!==i+1||e.version!==(prior?.version||0)+1||typeof e.time!=='string'||!Number.isFinite(Date.parse(e.time)))throw invalid();
    const allowed=prior?({Registered:['Submitted','Dropped'],Dropped:['Registered'],Submitted:['Returned','Published'],Returned:['Submitted'],Published:[]})[prior.state]:['Registered'];
    if(!allowed.includes(e.state)&&!(catalog&&prior?.state==='Published'&&e.state==='Submitted'&&r.released))throw invalid();
    const person=M.people[e.actor],course=offering(r);
    const allowedActor=['Registered','Dropped'].includes(e.state)?e.actor===r.student:e.state==='Submitted'?e.actor===course.instructor:
      person?.role==='Registrar'||(e.state==='Returned'&&person?.role==='Head of Department'&&person.department===course.department);
    if(!allowedActor||e.reason!==(e.state==='Returned'?reason(e.reason):''))throw invalid();
    latest.set(e.id,e);
   }
   for(const r of rows.values()){
    const e=latest.get(r.id);
    if(!e||r.version!==e.version||r.state!==e.state||r.reason!==e.reason)throw invalid();
   }
   return db;
  }catch{throw invalid()}
 }
 return {issue,readFailure,writeFailure,decode,reason};
})(typeof module!=='undefined'&&module.exports?require('./model.js'):Model);
if(typeof module!=='undefined')module.exports=ComponentStates;
