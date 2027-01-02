// My sample uses the same portal views as Windows. All related changes are
// made on the snapshot loaded under the sample lock, then saved in one write.
const offlineStatuses=['Active','On leave','Suspended','Withdrawn','Graduated'];
const academicToday=()=>new Date(Date.now()+3*3600000).toISOString().slice(0,10);
const rowOffering=r=>r.offering||r.code;
const lookup=(list,id)=>list.find(x=>x.id===id);
function newCatalog(){
  const department=Object.entries(AMS_SEED.departments).map(([id,name])=>({id,name}));
  const programme=department.map(d=>({...d,department:d.id}));
  return {version:0,department,programme,term:copy(AMS_SEED.terms),section:copy(AMS_SEED.sections),
    course:AMS_SEED.courses.map(c=>({id:c.code,name:c.title,programme:c.department,department:c.department,
      credits:3,prerequisite:c.prerequisite||''})),
    offering:AMS_SEED.offerings.map(c=>({...c,published:1})),students:[],corrections:[],changes:[],
    rooms:[],lessons:[],nextLesson:1,rules:{},cleared:{},passes:copy(AMS_SEED.passes),plans:[],
    scales:[{version:1,bands:copy(Policy.scale),repeats:'all',actor:'System',created:now()}],components:{}};
}
function catalogCourses(cat){
  return cat.offering.map(o=>{
    const c=lookup(cat.course,o.code),section=lookup(cat.section,o.section),term=lookup(cat.term,section.term);
    const art=AMS_SEED.courses.find(x=>x.code===o.code);
    return {...o,offering:o.id,title:c.name,programme:c.programme,department:c.department,credits:c.credits,
      prerequisite:c.prerequisite,icon:art?.icon||'BookOpen',tone:art?.tone||'blue',sectionName:section.name,
      term:term.id,termName:term.name,opens:term.opens,closes:term.closes};
  });
}
function checkCatalog(cat,academic){
  const valid=ok=>{if(!ok)throw Error('Invalid academic setup')};
  for(const name of ['department','programme','course','term','section','offering','students','corrections','changes',
    'rooms','lessons','plans','scales'])valid(Array.isArray(cat[name]));
  valid(cat.term.filter(x=>x.active).length===1&&cat.scales.length&&cat.components&&cat.rules&&cat.passes&&cat.cleared);
  const courses=catalogCourses(cat);
  for(const c of courses)valid(lookup(cat.programme,c.programme)&&lookup(cat.department,c.department)&&
    Number.isSafeInteger(c.capacity)&&c.capacity>0);
  for(const plan of cat.plans)valid(Array.isArray(plan.ids)&&plan.ids.every(id=>lookup(courses,id)));
  for(const s of cat.lessons)valid(lookup(courses,s.offering)&&lookup(cat.rooms,s.room));
  for(const r of academic.rows)valid(Array.isArray(r.submissions)&&(!r.released||Array.isArray(r.released.parts)));
  return courses;
}
function offlineCSV(text){
  requireValue(typeof text==='string'&&text.length<=48000,400,'Choose a CSV file up to 48 KB.');
  const rows=[];
  let row=[],value='',quoted=false;
  for(let i=0;i<text.length;i++){
    const c=text[i];
    if(c==='"'){
      if(quoted&&text[i+1]==='"'){value+='"';i++}
      else quoted=!quoted;
    }else if(!quoted&&c===','){row.push(value.trim());value=''}
    else if(!quoted&&c==='\n'){rows.push([...row,value.trim()]);row=[];value=''}
    else value+=c;
  }
  if(row.length||value.trim())rows.push([...row,value.trim()]);
  const header=rows.shift();
  requireValue(!quoted&&header?.join(',')==='id,name,programme,year,status,phone',400,'Use the student CSV template with its original header.');
  return rows.map(row=>row.length===header.length?Object.fromEntries(header.map((key,i)=>[key,row[i]])):null);
}
function academicContext(db,accounts){
  const {rows,events}=db.academic;
  const personList=Object.values(accounts);
  const fresh=!db.catalog;
  const cat=db.catalog??=newCatalog();
  const today=academicToday(),term=cat.term.find(t=>t.active);
  const all=catalogCourses(cat),courses=all.filter(c=>c.term===term.id&&c.published);
  const byId=id=>lookup(all,id);
  const policy=cat.rules[term.id]||{term:term.id,minimum:0,maximum:null,clearance:false,approval:false,restrict_programme:false,deadline:null};
  const practice=term.id===AMS_SEED.terms[0].id&&!cat.rules[term.id];
  const instructors=personList.filter(p=>p.role==='Instructor'&&p.active).map(({id,name,department})=>({id,name,department}));
  const active=rows.filter(r=>Model.active(r)&&courses.some(c=>c.id===rowOffering(r)));
  const pending=cat.plans.filter(x=>x.term===term.id&&x.status==='Pending');
  const holds=id=>pending.filter(p=>p.ids.includes(id)).length;
  const count=id=>rows.filter(r=>Model.active(r)&&rowOffering(r)===id).length;
  const schoolResults=offlineResults(db,cat,all,term);
  // Older standalone files held registrations and marks without a separate catalogue.
  if(fresh){
    for(const e of events){
      if(!['Registered','Dropped'].includes(e.state))continue;
      const row=lookup(rows,e.id);
      cat.plans.push({id:e.seq,student:row.student,term:term.id,ids:[rowOffering(row)],submitted:e.time,
        decisions:{},status:e.state==='Registered'?'Approved':'Dropped'});
    }
    schoolResults.importMarks();
  }
  for(const p of personList.filter(p=>p.role==='Student')){
    if(!lookup(cat.students,p.id))cat.students.push({id:p.id,name:p.name,programme:p.department,year:1,status:'Active',phone:'',automatic:true});
  }
  const students=cat.students.map(s=>({...s,linked:accounts[s.id]?.role==='Student'}));
  const results=schoolResults.results();
  const standing=id=>({cleared:!!cat.cleared[term.id]?.[id],passes:cat.passes[id]||[],term:term.id});
  const credit=ids=>ids.reduce((n,id)=>n+byId(id).credits,0);
  const registered=id=>active.filter(r=>r.student===id).map(rowOffering);
  const reserved=(id,except)=>pending.filter(p=>p.student===id&&p!==except).flatMap(p=>p.ids);
  const lessons=cat.lessons.filter(x=>byId(x.offering).term===term.id);
  const sessions=lessons.map(x=>{
    const c=byId(x.offering);
    return {...x,code:c.code,title:c.title,instructor:c.instructor,section:c.sectionName,location:lookup(cat.rooms,x.room).name};
  }).sort((a,b)=>a.day-b.day||a.start.localeCompare(b.start));
  const overlap=(a,b)=>a.day===b.day&&a.start<b.end&&b.start<a.end;
  const clashes=(id,other)=>lessons.some(a=>a.offering===id&&lessons.some(b=>other.includes(b.offering)&&overlap(a,b)));
  const requireRole=role=>requireValue(accounts[user]?.role===role,403,role+' access required.');
  const check=(ok,msg)=>requireValue(ok,400,msg);
  const current=(ok,msg='Records changed. Refresh before saving.')=>requireValue(ok,409,msg);
  function text(v,label,limit=100){
    const s=typeof v==='string'?v.trim():'';
    check(s&&s.length<=limit,'Check '+label+'.');
    return s;
  }
  function code(v){
    const id=text(v,'code',24).toUpperCase();
    check(/^[A-Z][A-Z0-9_-]*$/.test(id),'Use a code starting with a letter, followed by letters, numbers, hyphens or underscores.');
    return id;
  }
  function number(v,min,max){
    check(/^\d+$/.test(String(v))&&+v>=min&&+v<=max,'Enter a whole number from '+min+' to '+max+'.');
    return +v;
  }
  function record(list,id){
    const x=lookup(list,id);
    check(x,'Choose a listed record.');
    return x;
  }
  function changeLog(action,target,before,after){
    cat.version++;
    cat.changes.unshift({action,target,actor:user,time:now(),before:before&&copy(before),after:copy(after)});
  }
  function saveItem(list,kind,next,edit){
    const old=lookup(list,next.id);
    current(!!old===!!edit,old?'This code is already in use.':'This record is no longer available.');
    changeLog(kind+(edit?'.edit':'.create'),next.id,old,next);
    if(old)Object.assign(old,next);
    else list.push(next);
  }
  function validateSessions(){
    const updated=catalogCourses(cat);
    for(const a of cat.lessons){
      const c=lookup(updated,a.offering);
      check(c.capacity<=record(cat.rooms,a.room).capacity,'The room must hold the full class.');
      for(const b of cat.lessons){
        const other=lookup(updated,b.offering);
        if(a===b||other.term!==c.term||!overlap(a,b))continue;
        check(a.room!==b.room&&c.instructor!==other.instructor&&c.section!==other.section,
          'The room, class section or instructor is already booked at this time.');
        const ids=new Set([...rows.filter(r=>Model.active(r)&&rowOffering(r)===c.id).map(r=>r.student),
          ...cat.plans.filter(p=>p.status==='Pending'&&p.ids.includes(c.id)).map(p=>p.student)]);
        check(!rows.some(r=>Model.active(r)&&rowOffering(r)===other.id&&ids.has(r.student))&&
          !cat.plans.some(p=>p.status==='Pending'&&p.ids.includes(other.id)&&ids.has(p.student)),
          'This change would cause a student timetable conflict.');
      }
    }
  }
  function setup(kind,d){
    const id=code(d.id),list=kind==='room'?cat.rooms:cat[kind],old=lookup(list,id);
    const x={id};
    if(kind!=='offering')x.name=text(d.name,'name');
    if(kind==='programme'){
      x.department=record(cat.department,d.department).id;
      check(!old||old.department===x.department||!cat.course.some(c=>c.programme===id),'Courses are linked to this programme.');
    }
    if(kind==='course'){
      const programme=record(cat.programme,d.programme);
      Object.assign(x,{programme:programme.id,department:programme.department,credits:number(d.credits,1,60),prerequisite:d.prerequisite||''});
      check(!rows.some(r=>r.code===id)&&!cat.plans.some(p=>p.status==='Pending'&&p.ids.some(k=>byId(k).code===id)),
        'Courses with registrations or reserved seats are locked.');
      check(!old||old.department===x.department||!cat.offering.some(o=>o.code===id),'An offering already uses this department.');
      let prior=x.prerequisite;
      while(prior){
        check(prior!==id,'Prerequisites cannot form a cycle.');
        prior=record(list,prior).prerequisite;
      }
    }
    if(kind==='term'){
      x.year=text(d.year,'academic year',20);
      for(const key of ['start','end','opens','closes']){
        check(/^\d{4}-\d{2}-\d{2}$/.test(d[key])&&Number.isFinite(Date.parse(d[key])), 'Enter valid term dates.');
        x[key]=d[key];
      }
      check(x.start<=x.end&&x.opens<=x.closes&&x.closes<=x.end,'Check term and registration dates.');
      x.active=old?.active||false;
    }
    if(kind==='section'){
      x.term=record(cat.term,d.term).id;
      check(!old||old.term===x.term||!cat.offering.some(o=>o.section===id),'This section already has offerings.');
      check(!list.some(s=>s.id!==id&&s.term===x.term&&s.name===x.name),'This section already exists in the term.');
    }
    if(kind==='room'||kind==='offering')x.capacity=number(d.capacity,1,9999);
    if(kind==='offering'){
      const c=record(cat.course,d.code),s=record(cat.section,d.section),teacher=record(instructors,d.instructor);
      check(teacher.department===c.department,'Choose an instructor from the course department.');
      check(!list.some(o=>o.id!==id&&o.code===c.id&&o.section===s.id),'This section already offers the course.');
      const locked=rows.some(r=>rowOffering(r)===id)||cat.plans.some(p=>p.ids.includes(id));
      check(!locked||old.code===c.id&&old.section===s.id&&d.published,'Keep registered offerings published in their original sections.');
      check(!old||old.instructor===teacher.id||!rows.some(r=>rowOffering(r)===id&&r.submissions.length),'Submitted work is linked to the original instructor.');
      check(x.capacity>=count(id)+holds(id),'Capacity is below the enrolled and reserved count.');
      Object.assign(x,{code:c.id,section:s.id,instructor:teacher.id,published:d.published?1:0});
    }
    saveItem(list,kind,x,d.edit);
    validateSessions();
  }
  function studentValue(key,v){
    if(key==='name')return text(v,'student name',80);
    if(key==='year')return number(v,1,12);
    if(key==='programme')return record(cat.programme,v).id;
    if(key==='status'&&offlineStatuses.includes(v))return v;
    if(key==='phone'&&typeof v==='string'&&/^[0-9+() -]{0,24}$/.test(v))return v.trim();
    check(false,'Check the student detail.');
  }
  function saveStudent(d){
    const id=code(d.id);
    check(/^[A-Z][A-Z0-9]{2,19}$/.test(id)&&(!accounts[id]||accounts[id].role==='Student'),'Use a valid student ID.');
    const student={id,automatic:false};
    for(const k of ['name','programme','year','status','phone'])student[k]=studentValue(k,d[k]);
    const old=lookup(cat.students,id);
    check(!old||old.automatic||d.edit,'This student record already exists.');
    saveItem(cat.students,'student',student,d.edit||old?.automatic);
  }
  function corrections(op,d){
    if(op==='request'){
      const s=record(students,user),proposed=studentValue(d.field,d.proposed);
      check(s[d.field]!==proposed,'Enter a different value.');
      check(!cat.corrections.some(x=>x.student===user&&x.field===d.field&&x.status==='Pending'),'This change is already pending.');
      const request={id:cat.corrections.length+1,student:user,field:d.field,original:s[d.field],proposed,
        reason:text(d.reason,'reason',500),submitted:now(),status:'Pending'};
      cat.corrections.unshift(request);
      changeLog('correction.request',user,null,request);
    }else{
      const item=record(cat.corrections,Number(d.id)),s=record(cat.students,item.student);
      current(item.status==='Pending');
      check(['Approved','Rejected'].includes(d.decision),'Choose a decision.');
      const response=text(d.response,'response',500);
      if(d.decision==='Approved'){
        current(item.original===s[item.field],'The original value changed. Review the new student record.');
        changeLog('student.correction',s.id,s,{...s,[item.field]:item.proposed});
        s[item.field]=item.proposed;
        s.automatic=false;
      }
      Object.assign(item,{status:d.decision,response,reviewed:now()});
      changeLog('correction.review',s.id,null,item);
    }
  }
  function scheduling(op,d){
    current(d.term===term.id);
    if(op==='lesson'||op==='removeLesson'){
      const old=d.id?record(cat.lessons,Number(d.id)):null;
      const c=record(all,d.offering);
      current(c.term===term.id&&(!old||old.offering===c.id));
      if(op==='removeLesson'){
        check(old,'Choose a scheduled class.');
        cat.lessons.splice(cat.lessons.indexOf(old),1);
        changeLog('lesson.remove',c.id,old,{removed:true});
        return;
      }
      const room=record(cat.rooms,d.room);
      const clock=t=>/^([01]\d|2[0-3]):[0-5]\d$/.test(t);
      check(clock(d.start)&&clock(d.end)&&d.start<d.end,'The start time must be before the end time.');
      saveItem(cat.lessons,'lesson',{id:old?.id||cat.nextLesson++,offering:c.id,room:room.id,day:number(d.day,1,7),
        start:d.start,end:d.end},!!old);
      validateSessions();
    }else if(op==='policy'){
      const x={term:term.id,minimum:number(d.minimum,0,999),maximum:d.maximum===''?null:number(d.maximum,1,999),
        clearance:!!d.clearance,restrict_programme:!!d.restrict_programme,approval:!!d.approval,deadline:d.deadline||null};
      check(!x.maximum||x.minimum<=x.maximum,'The minimum must not exceed the maximum.');
      check(!x.deadline||/^\d{4}-\d{2}-\d{2}$/.test(x.deadline)&&(!term.end||x.deadline<=term.end)&&
        (!term.opens||x.deadline>=term.opens),'Check the add/drop deadline against the term dates.');
      check(!pending.length,'Resolve pending requests before changing these rules.');
      changeLog('policy.edit',term.id,policy,x);
      cat.rules[term.id]=x;
    }else{
      const id=record(students,d.student).id;
      const before=standing(id);
      if(op==='clearance'){
        cat.cleared[term.id]??={};
        cat.cleared[term.id][id]=!!d.cleared;
      }else{
        const c=record(cat.course,d.course),passes=new Set(before.passes);
        if(d.passed)passes.add(c.id);
        else passes.delete(c.id);
        cat.passes[id]=[...passes];
      }
      changeLog('student.'+op,id,before,standing(id));
    }
  }
  function eligible(c,id,others,except){
    const student=lookup(students,id),status=standing(id);
    const left=c.capacity-count(c.id)-holds(c.id)+(except?.ids.includes(c.id)?1:0);
    const qualified=!c.prerequisite||status.passes.includes(c.prerequisite)||
      results.some(r=>r.student===id&&r.code===c.prerequisite&&r.termId!==term.id&&r.points>0);
    let blocked='';
    if(!student||student.status!=='Active'||!accounts[id]?.active)blocked='An active student record is required.';
    else if(!except&&term.opens&&today<term.opens)blocked='Registration has not opened.';
    else if(!except&&(term.closes&&today>term.closes||policy.deadline&&today>policy.deadline))blocked='Registration has closed.';
    else if(policy.clearance&&!status.cleared)blocked='Ask the Registrar for clearance.';
    else if(policy.restrict_programme&&student.programme!==c.programme)blocked='This course is outside your programme.';
    else if(others.some(k=>byId(k).code===c.code))blocked='Already registered or pending for this course.';
    else if(policy.maximum&&credit(others)+c.credits>policy.maximum)blocked='The maximum credit load would be exceeded.';
    else if(clashes(c.id,others))blocked='This class overlaps another course.';
    else if(policy.approval&&!personList.some(p=>p.role==='Head of Department'&&p.active&&p.department===c.department))
      blocked='No department head is available for approval.';
    return {left,qualified,blocked};
  }
  function updateRow(id,student,state){
    const c=byId(id),key=Model.rowId(student,id);
    let row=lookup(rows,key);
    if(!row){
      row={id:key,code:c.code,offering:id,student,mark:null,version:0,reason:'',submissions:[]};
      rows.push(row);
    }
    row.version++;
    row.state=state;
    events.push({seq:events.length+1,id:key,offering:id,actor:student,state,version:row.version,time:now(),reason:''});
  }
  function add(ids,request=null){
    const student=request?.student||user;
    check(Array.isArray(ids)&&ids.length&&ids.length<=courses.length,'Select one or more courses.');
    const others=[...registered(student),...reserved(student,request)];
    for(const id of ids){
      const c=record(courses,id),{blocked,left,qualified}=eligible(c,student,others,request);
      current(!blocked,blocked);
      current(qualified,'Complete the prerequisite before registering.');
      current(left>0,'The last seat was taken. Choose another course.');
      others.push(id);
    }
    check(credit(registered(student))+credit(ids)>=policy.minimum,'Select enough courses to reach the minimum credit load.');
    if(!request&&policy.approval){
      cat.plans.push({id:(cat.plans.at(-1)?.id||0)+1,ids,student,submitted:now(),term:term.id,status:'Pending',decisions:{}});
      return;
    }
    if(request)request.status='Approved';
    else cat.plans.push({id:(cat.plans.at(-1)?.id||0)+1,ids,student,submitted:now(),term:term.id,status:'Approved',decisions:{}});
    for(const id of ids)updateRow(id,student,'Registered');
  }
  function registration(op,d){
    current(d.term===term.id);
    if(op==='add')return add(d.offerings);
    if(op==='cancelPlan'){
      const plan=record(pending,Number(d.id));
      requireValue(plan.student===user,403,'Choose your own request.');
      plan.status='Cancelled';
      return;
    }
    const row=active.find(r=>r.student===user&&rowOffering(r)===d.offering);
    current(row?.state==='Registered'&&row.version===d.version,'Only current, unassessed registrations can be dropped.');
    check((practice||policy.deadline&&today<=policy.deadline)&&(!term.opens||today>=term.opens),'Dropping is closed.');
    check(credit(registered(user))-byId(d.offering).credits>=policy.minimum,'The remaining credits would fall below the minimum.');
    updateRow(d.offering,user,'Dropped');
    cat.plans.push({id:(cat.plans.at(-1)?.id||0)+1,student:user,ids:[d.offering],term:term.id,status:'Dropped',submitted:now(),decisions:{}});
  }
  function plans(student,department){
    return cat.plans.filter(p=>p.term===term.id&&(!student||p.student===student)).reverse().flatMap(p=>p.ids.map(byId)
      .filter(c=>!department||department===c.department).map(c=>({
        id:p.id,student:p.student,name:accounts[p.student].name,status:p.status,submitted:p.submitted,department:c.department,
        ...p.decisions[c.department],code:c.code,title:c.title,section:c.sectionName
      })));
  }
  function decide(d,dept){
    const plan=lookup(pending,d.id);
    current(plan&&d.series===db.academic.series&&!plan.decisions[dept]);
    const departments=plan.ids.map(id=>byId(id).department);
    requireValue(departments.includes(dept),403,'Outside your department.');
    check(['Approved','Rejected'].includes(d.decision),'Choose a decision.');
    plan.decisions[dept]={decision:d.decision,reason:text(d.reason,'reason',400),actor:user,time:now()};
    if(d.decision==='Rejected')plan.status='Rejected';
    else if(departments.every(k=>plan.decisions[k]))add(plan.ids,plan);
  }
  function registry(op,d){
    const student=['request','add','drop','cancelPlan'].includes(op);
    requireRole(student?'Student':'Registrar');
    if(d.revision!=null)current(d.revision===cat.version);
    if(['add','drop','cancelPlan'].includes(op))return registration(op,d);
    if(['lesson','removeLesson','policy','clearance','priorPass'].includes(op))return scheduling(op,d);
    if(['department','programme','course','term','section','offering','room'].includes(op))return setup(op,d);
    if(op==='activate'){
      const next=record(cat.term,d.id);
      check(!pending.length,'Resolve the current term’s pending requests first.');
      changeLog('term.activate',next.id,{active:term.id},{active:next.id});
      for(const t of cat.term)t.active=t===next;
    }else if(op==='student')saveStudent(d);
    else if(op==='request'||op==='review')corrections(op,d);
    else if(op==='import'){
      const imported={accepted:0,errors:[]};
      offlineCSV(d.csv).forEach((item,i)=>{
        try{
          check(item,'Use six fields per row.');
          saveStudent(item);
          imported.accepted++;
        }catch(e){imported.errors.push({row:i+2,message:e.message})}
      });
      return imported;
    }else check(false,'Unknown registry action.');
  }
  function apply(action,d){
    if(action.startsWith('registry.'))return registry(action.slice(9),d);
    if(action==='register'){
      requireRole('Student');
      const c=record(courses,d.offering||d.code);
      current(c.code===d.code);
      return add([c.id]);
    }
    schoolResults.apply(action,d,accounts[user],courses);
  }
  function view(profile){
    const id=profile.id,student=profile.role==='Student',teacher=profile.role==='Instructor',registrar=profile.role==='Registrar';
    requireValue(student||teacher||registrar,403,'Choose an academic account.');
    const confirmed=registered(id),held=reserved(id),occupied=[...confirmed,...held];
    const allowed=courses.filter(c=>!teacher||c.instructor===id);
    const offerings=allowed.map(c=>{
      const out={...c,status:null,left:c.capacity-count(c.id)-holds(c.id)};
      if(teacher)out.plan=schoolResults.plan(c.id);
      if(student){
        const registered=confirmed.includes(c.id),pending=held.includes(c.id);
        const eligibility=eligible(c,id,occupied);
        const blocked=registered?'':pending?'Waiting for department approval.':eligibility.blocked;
        const status=registered?'Registered':pending?'Pending':blocked?'Closed':!eligibility.qualified?'Prerequisite':out.left?'Eligible':'Full';
        Object.assign(out,{registered,pending,blocked,status,qualified:eligibility.qualified,approval:policy.approval,
          requiresBatch:status==='Eligible'&&credit(confirmed)+c.credits<policy.minimum});
      }
      return out;
    });
    const visible=active.filter(r=>student?r.student===id:!teacher||byId(rowOffering(r)).instructor===id);
    const visibleRows=visible.map(r=>schoolResults.rowView(r,student));
    const history=registrar?events.filter(e=>courses.some(c=>c.id===(e.offering||rowOffering(lookup(rows,e.id))))).reverse():[];
    const ids=new Set([id,...visible.map(r=>r.student),...history.flatMap(e=>[e.actor,lookup(rows,e.id).student]),...allowed.map(c=>c.instructor)]);
    const people=Object.fromEntries([...ids].filter(k=>accounts[k]).map(k=>[k,{name:accounts[k].name,role:accounts[k].role}]));
    const classes=sessions.filter(x=>allowed.some(c=>c.id===x.offering));
    const schedule={sessions:student?classes.filter(x=>confirmed.includes(x.offering)):registrar?sessions:classes};
    const assessment={policy:cat.scales[0]};
    let registry;
    if(!teacher){
      Object.assign(schedule,{today,policy,practice,plans:plans(student?id:null)});
      registry={programme:cat.programme,statuses:offlineStatuses,version:cat.version,
        students:students.filter(s=>!student||s.id===id),results:results.filter(x=>!student||x.student===id),
        corrections:cat.corrections.filter(x=>!student||x.student===id)};
      if(student){
        Object.assign(schedule,{classes,standing:standing(id),confirmed:credit(confirmed),reserved:credit(held)});
        assessment.gpa=schoolResults.gpa(registry.results);
      }else{
        Object.assign(registry,{today,department:cat.department,course:cat.course,section:cat.section,instructors,term:cat.term,
          changes:cat.changes,offering:cat.offering.map(x=>({...x,enrolled:count(x.id),reserved:holds(x.id)}))});
        schedule.rooms=cat.rooms;
        schedule.standing=Object.fromEntries(students.map(s=>[s.id,standing(s.id)]));
        assessment.policies=cat.scales;
        assessment.gpas=Object.fromEntries(students.map(s=>[s.id,schoolResults.gpa(results.filter(r=>r.student===s.id))]));
      }
    }
    return {offerings,rows:visibleRows,events:history,people,registry,assessment,currentTerm:{id:term.id,name:term.name},schedule};
  }
  function department(profile){
    const dept=profile.department,staff=personList.filter(p=>p.role==='Instructor'&&p.department===dept)
      .map(({id,name,active})=>({id,name,active}));
    const offerings=courses.filter(c=>c.department===dept).map(c=>({...c,section:c.sectionName,term:c.termName,
      enrolled:count(c.id),pending:holds(c.id)}));
    const queue=active.filter(r=>r.state==='Submitted'&&byId(rowOffering(r)).department===dept).map(r=>({
      id:r.id,student:r.student,name:accounts[r.student].name,code:r.code,section:byId(rowOffering(r)).sectionName,
      title:byId(rowOffering(r)).title,version:r.version,submission:r.submissions[0]}));
    // The department queue shows current registrations and requests. The
    // Registrar and student retain the complete add/drop history.
    const seen=new Set();
    const requests=plans(null,dept).filter(x=>{
      const key=JSON.stringify([x.student,x.code,x.section]);
      if(seen.has(key))return false;
      seen.add(key);
      return x.status!=='Dropped';
    });
    return {department:dept,title:record(cat.department,dept).name,staff,offerings,requests,results:queue,series:db.academic.series};
  }
  return {cat,all,apply,view,department,decide,report:(p,msg)=>schoolResults.report(p,msg,students),
    review:(p,msg)=>schoolResults.review(p,msg,courses)};
}
