// Phase 2. Browser-only interaction model for fictional records.
// Replace the adapter in app.js with the Python service before trusting any access decision.
const Model = (() => {
  const seed=typeof module!=='undefined'&&module.exports?require('./demo.json'):AMS_SEED;
  const people=JSON.parse(JSON.stringify(seed.people));
  const courses=seed.offerings.map(o=>({
    ...seed.courses.find(c=>c.code===o.code),offering:o.id,section:o.section,
    capacity:o.capacity,instructor:o.instructor
  }));
  const previousPasses=seed.passes;
  const course = code => courses.find(c=>c.code===code);
  const active=row=>row.state!=='Dropped';
  const seats = (db,code)=>course(code).capacity-db.rows.filter(r=>active(r)&&r.code===code).length;
  const label = {register:'Registered','registry.drop':'Dropped',submit:'Submitted',return:'Returned',publish:'Published'};
  const rowId = (student, code) => student+'-'+code;
  function fail(status,message) {
    const e = new Error(message);
    e.status=status;
    throw e;
  }
  function registration(db,student,code) {
    const c=course(code);
    const registered=db.rows.some(r=>active(r)&&r.id===rowId(student,code));
    const qualified=!c.prerequisite || (previousPasses[student]||[]).includes(c.prerequisite);
    const left=seats(db,code);
    return {registered,qualified,left,status:registered?'Registered':!qualified?'Prerequisite':left>0?'Eligible':'Full'};
  }
  const editable=row=>['Registered','Returned'].includes(row.state);
  const reviewable=row=>row.state==='Submitted';
  const actorRole=id=>typeof id==='string'&&Object.hasOwn(people,id)?people[id].role:null;
  const assigned=(row,actor)=>course(row.code).instructor===actor;
  const reasonLimit=seed.limit;
  // Scores, maxima and weights have at most two decimal places. Sum the
  // fractions before rounding once, so grade boundaries match the portal.
  function weightedTotal(parts) {
    const units=x=>BigInt(Math.round(Number(x)*100));
    let n=0n,den=1n;
    for(const part of parts){
      const maximum=units(part.maximum);
      n=n*maximum+units(part.score)*units(part.weight)*den;
      den*=maximum;
    }
    return Number((2n*n+den)/(2n*den))/100;
  }
  function validateMark(value) {
    const raw=['number','string'].includes(typeof value)?String(value).trim():'';
    if(!raw)fail(400,'A mark is required. Enter a whole number from 0 to 100.');
    if(!/^\d+$/.test(raw))fail(400,'Use a whole number from 0 to 100 without signs or decimals.');
    if (raw.length>3 || Number(raw)>100)
      fail(400,'Enter a whole number from 0 to 100.');
    return Number(raw);
  }
  // Return a new snapshot only when the whole transition succeeds.
  function apply(db, actor, cmd, timestamp=new Date().toISOString()) {
    if(!cmd||typeof cmd.action!=='string')fail(400,'Select an action.');
    const {action,version}=cmd;
    const role=actorRole(actor);
    if(action==='registry.add'||action==='registry.drop'){
      if(role!=='Student')fail(403,'Student access required.');
      if(cmd.term!==seed.terms[0].id)fail(409,'The active term changed.');
      if(action==='registry.add'){
        if(!Array.isArray(cmd.offerings)||!cmd.offerings.length||cmd.offerings.length>courses.length)
          fail(400,'Select one or more courses.');
        // Apply to successive immutable snapshots so one invalid choice cancels the entire set.
        return cmd.offerings.reduce((draft,id)=>{
          const c=courses.find(item=>item.offering===id);
          if(!c)fail(400,'Select a listed course.');
          return apply(draft,actor,{action:'register',code:c.code},timestamp);
        },db);
      }
    }
    if (!role || !Object.hasOwn(label, action)) fail(403,'This action is unavailable.');
    let next;
    if(action==='registry.drop'){
      const c=courses.find(item=>item.offering===cmd.offering);
      const row=c&&db.rows.find(r=>r.student===actor&&r.code===c.code);
      if(!row||row.state!=='Registered'||row.version!==version)
        fail(409,'Only a current, unassessed registration can be dropped.');
      next={...row,version:row.version+1};
    }else if(action==='register') {
      const code=cmd.code;
      if(role!=='Student'||!course(code))fail(403,'Only a student can register for a listed course.');
      const check=registration(db,actor,code).status;
      if(check==='Registered')fail(409,'You are already registered for this course.');
      if(check==='Prerequisite')fail(409,'A previous pass in '+course(code).prerequisite+' is required.');
      if(check==='Full')fail(409,'The last seat was taken. Choose another course.');
      const id=rowId(actor,code);
      const prior=db.rows.find(r=>r.id===id);
      next={id,code,student:actor,version:(prior?.version||0)+1,mark:null,reason:''};
    } else {
      const departmentReturn=action==='return'&&role==='Head of Department';
      if(!departmentReturn&&role!==(action==='submit'?'Instructor':'Registrar'))fail(403,'This action is outside your role.');
      const row=db.rows.find(r=>r.id===cmd.id);
      if(!row) fail(409,'The record has changed. Refresh the list.');
      if(departmentReturn&&course(row.code).department!==people[actor].department)fail(403,'Outside your department.');
      if(action==='submit' && !assigned(row,actor))
        fail(403,'This action is outside your assignment.');
      if(version!==row.version)fail(409,'This copy is out of date. The current record is v'+row.version+'. No decision was saved.');
      if(row.state==='Published')fail(409,'Published results are locked.');
      next={...row,version:row.version+1,reason:''};
      if(action==='submit') {
        if(!editable(row))fail(409,'Only registered or returned work is editable.');
        next.mark=validateMark(cmd.mark);
      } else {
        if(!reviewable(row))fail(409,'Review requires a submitted mark.');
        if(action==='return') {
          next.reason=typeof cmd.reason==='string'?cmd.reason.trim():'';
          if(!next.reason||next.reason.length>reasonLimit)fail(400,'Enter a correction reason of 1 to '+reasonLimit+' characters.');
        }
      }
    }
    next.state=label[action];
    const event={seq:db.events.length+1,id:next.id,actor,state:next.state,version:next.version,reason:next.reason,time:timestamp};
    return {series:db.series,rows:[...db.rows.filter(r=>r.id!==next.id),next],events:[...db.events,event]};
  }
  // Student views receive only their registrations and published values.
  function view(db,actor) {
    const role=actorRole(actor);
    if(!['Student','Instructor','Registrar'].includes(role))fail(403,'Select an academic identity.');
    const allowed = courses.filter(c=>role!=='Instructor'||c.instructor===actor);
    const offerings=allowed.map(c=>({...c,...(role==='Student'?registration(db,actor,c.code):{left:seats(db,c.code),status:null})}));
    const rows=db.rows.filter(active).filter(r=>role==='Registrar'||(role==='Student'?r.student===actor:assigned(r,actor)))
      .map(r=>role==='Student'?{id:r.id,code:r.code,student:actor,state:r.state==='Published'?'Published':'Registered',
        mark:r.state==='Published'?r.mark:null}:{...r});
    return {offerings,rows,events:role==='Registrar'?db.events.slice().reverse():[]};
  }
  const empty=()=>({series:Date.now().toString(36)+'-'+Math.random().toString(36).slice(2),rows:[],events:[]});
  function example() {
    return {...JSON.parse(JSON.stringify(seed.example)),series:empty().series};
  }
  return {people,courses,course,rowId,active,empty,example,apply,view,validateMark,weightedTotal,editable,reviewable,reasonLimit};
})();
if(typeof module!=='undefined')module.exports=Model;
