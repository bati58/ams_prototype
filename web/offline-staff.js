// The standalone file has its own fictional directory. It never reads a server or stores passwords.
const shortcutIds=['S01','I01','R01','A01','H01'];
const offlineRoles=['Student','Instructor','Registrar','Administrator','Head of Department'];
const demoAddresses={S01:'student',I01:'instructor',R01:'registrar',A01:'admin',H01:'head'};

function starterAccounts(){
  const profiles={...AMS_SEED.people,
    A01:{name:'Rahel Kebede',role:'Administrator',department:null},
    H01:{name:'Abel Girma',role:'Head of Department',department:'CSE'}};
  return Object.fromEntries(Object.entries(profiles).map(([id,p])=>[id,{
    ...p,id,email:(demoAddresses[id]||id.toLowerCase())+'@ams.example',active:true,revision:1
  }]));
}

function validProfile(p){
  return p && typeof p.name==='string' && p.name.length<=80 && /\p{L}/u.test(p.name) &&
    /^[\p{L}\p{M} .'-]+$/u.test(p.name) && /^[A-Z][A-Z0-9]{2,19}$/.test(p.id) &&
    offlineRoles.includes(p.role) && typeof p.active==='boolean' && Number.isSafeInteger(p.revision) &&
    (['Registrar','Administrator'].includes(p.role)?p.department===null:Object.hasOwn(AMS_SEED.departments,p.department)) &&
    typeof p.email==='string' && p.email.length<=160 && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(p.email);
}

function readDirectory(){
  const raw=readRaw('directory');
  let directory;
  try{
    directory=raw==null?{accounts:starterAccounts(),events:[]}:JSON.parse(raw);
    if(!Array.isArray(directory.events)||!shortcutIds.every(id=>directory.accounts[id])||
       !Object.entries(directory.accounts).every(([id,p])=>p.id===id&&validProfile(p)))throw Error();
  }catch{
    throw Object.assign(Error('The offline account list could not be read. Your saved records have been preserved.'),{status:503});
  }
  // The shared model validates old enrolments against the complete directory, including inactive students.
  for(const p of Object.values(directory.accounts)){
    Model.people[p.id]={name:p.name,role:p.role,department:p.department};
  }
  return directory;
}

function activeOfflineAccount(directory){
  const p=directory.accounts[user];
  requireValue(p?.active&&(!serverProfile||p.revision===serverProfile.revision&&
    tab?.actor===user&&tab.passwordVersion===passwordVersion(user)),403,
    'This account changed. Log out and sign in again.');
  return p;
}

function accountRequest(directory,msg){
  const {accounts,events}=directory;
  requireValue(['view','create','edit'].includes(msg.action),400,'Choose an account action.');
  if(msg.action!=='view'){
    const id=msg.id,old=accounts[id],creating=msg.action==='create';
    requireValue(typeof id==='string'&&/^[A-Z][A-Z0-9]{2,19}$/.test(id),400,'Enter a valid account ID.');
    requireValue(creating?!old:old&&old.revision===msg.revision,409,
      creating?'Account ID already in use.':'The account changed. Refresh the directory.');
    const next={id,name:msg.name?.trim(),email:msg.email?.trim().toLowerCase(),role:msg.role,
      department:msg.department,active:creating?true:msg.active,revision:(old?.revision||0)+1};
    requireValue(validProfile(next),400,'Check the name, email address, role and department.');
    requireValue(!old||next.role===old.role,400,'Offline roles are fixed after creation.');
    requireValue(!old||old.department===next.department||!['Instructor','Head of Department'].includes(old.role),
      400,'Staff assignments are fixed for this sample.');
    requireValue(id!==user||next.active,409,'You cannot deactivate your own account.');
    requireValue(!Object.values(accounts).some(p=>p.id!==id&&p.email===next.email),409,'Email address already in use.');
    const details={};
    for(const key of ['name','email','role','department','active']){
      if(!old||old[key]!==next[key])details[key]=old?[old[key],next[key]]:next[key];
    }
    requireValue(Object.keys(details).length,400,'No changes to save.');
    accounts[id]=next;
    const action=creating?'Created':old.active===next.active?'Updated':next.active?'Activated':'Deactivated';
    events.unshift({seq:(events[0]?.seq||0)+1,time:now(),actor:user,target:id,action,details});
    events.length=Math.min(events.length,100);
    save('directory',directory);
    if(id===user){
      Object.assign(serverProfile,next);
      tab.revision=next.revision;
      saveTab();
    }
  }
  return {accounts:Object.values(accounts).sort((a,b)=>a.id.localeCompare(b.id)),roles:offlineRoles,
    departments:AMS_SEED.departments,events};
}

function departmentData(db,accounts,department){
  const sections=Model.courses.filter(c=>c.department===department);
  const staff=Object.values(accounts).filter(p=>p.role==='Instructor'&&p.department===department)
    .map(({id,name,active})=>({id,name,active}));
  const offerings=sections.map(c=>({
    id:c.offering,code:c.code,title:c.title,capacity:c.capacity,instructor:c.instructor,
    section:AMS_SEED.sections.find(s=>s.id===c.section).name,term:AMS_SEED.terms[0].name,
    enrolled:db.academic.rows.filter(r=>Model.active(r)&&r.code===c.code).length,pending:0
  }));
  const results=[],registrations=new Map();
  const visible=new Map(offerings.map(o=>[o.code,o]));
  for(const event of db.academic.events){
    const row=db.academic.rows.find(r=>r.id===event.id);
    const section=visible.get(row.code);
    if(!section||!Model.active(row))continue;
    const identity={student:row.student,name:accounts[row.student].name,code:row.code,
      section:section.section,title:section.title};
    if(event.state==='Registered')registrations.set(row.id,{...identity,id:event.seq,status:'Approved'});
    if(event.state==='Submitted'&&row.version===event.version){
      const decision=db.departmentReviews?.[row.id];
      results.push({...identity,id:row.id,version:row.version,submission:{
        total:row.mark,grade:Policy.grade(row.mark).letter,scale:1,submitted:event.time,actor:event.actor,
        parts:[{name:'Final mark',score:row.mark,maximum:100,weight:100}],
        decisions:decision?.version===row.version?[decision]:[]
      }});
    }
  }
  const requests=[...registrations.values()].sort((a,b)=>b.id-a.id);
  return {department,title:AMS_SEED.departments[department],staff,offerings,requests,results,
    series:db.academic.series};
}

function reviewOfflineResult(db,view,msg){
  const row=view.results.find(r=>r.id===msg.id);
  requireValue(view.series===msg.series&&row&&row.version===msg.version&&!row.submission.decisions.length,
    409,'Submission changed or unavailable. Refresh records before reviewing.');
  requireValue(['Approved','Returned'].includes(msg.decision)&&typeof msg.reason==='string'&&
    msg.reason.trim()&&msg.reason.length<=Model.reasonLimit,400,'Choose a decision and enter a review note.');
  const decision={actor:user,version:row.version,decision:msg.decision,note:msg.reason.trim(),time:now()};
  if(decision.decision==='Returned'){
    db.academic=Model.apply(db.academic,user,{action:'return',id:row.id,version:row.version,reason:decision.note});
  }
  db.departmentReviews??={};
  db.departmentReviews[row.id]=decision;
  db.version=uid();
  save('sample',db);
}

// Derive the personal feed from committed records. Retain existing department read IDs.
function personalInbox(db,profile,msg){
  requireValue(['count','view','read','readAll'].includes(msg.action),400,'Choose an inbox action.');
  requireValue(!msg.recipient||msg.recipient===user,403,'Open only your own inbox.');
  const messages=[],role=profile.role,read=db.readNotices?.[user]||{};
  function add(id,created,category,title,body){
    messages.push({id,created,category,title,body,opened:read[id]||null});
  }
  const label={Registered:'Registration confirmed',Dropped:'Course dropped',Submitted:'Result submitted',Returned:'Result returned',Published:'Result published'};
  const records=new Map(db.academic.rows.map(row=>[row.id,row]));
  for(const event of db.academic.events){
    const row=records.get(event.id),course=Model.courses.find(c=>c.code===row.code);
    const student=role==='Student'&&row.student===user&&['Registered','Dropped','Published'].includes(event.state);
    const instructor=role==='Instructor'&&course.instructor===user&&event.actor!==user;
    const head=role==='Head of Department'&&course.department===profile.department;
    const registrar=role==='Registrar'&&event.state==='Submitted';
    if(!student&&!instructor&&!head&&!registrar)continue;
    const section=AMS_SEED.sections.find(s=>s.id===course.section).name;
    add(event.seq,event.time,event.state==='Published'?'Release':'Activity',label[event.state],
      row.code+' · Section '+section+(student?'':' · '+row.student+' · v'+event.version));
  }
  for(const row of db.cases){
    const mine=row.reporter===user;
    if(!mine&&role!=='Administrator')continue;
    row.timeline.forEach((event,index)=>{
      if(event.actor===user||(!mine&&event.actor!==row.reporter))return;
      const action={report:'Opened',start:'In progress',resolve:'Resolved',close:'Resolved',reopen:'Reopened'}[event.step]||'Updated';
      add('s'+row.id+'v'+index,event.time,'Support','Support request #'+row.id+' · '+action,
        'Open Help & support to see the latest update.');
    });
  }
  const unread=()=>messages.filter(m=>!m.opened).length;
  if(msg.action==='count')return {unread:unread()};
  messages.sort((a,b)=>Date.parse(b.created)-Date.parse(a.created)||String(b.id).localeCompare(String(a.id),'en',{numeric:true}));
  const limit=msg.limit??10,total=messages.length;
  requireValue(Number.isInteger(limit)&&limit>0&&limit<=50&&Number.isInteger(msg.offset??0)&&
    (msg.offset??0)>=0,400,'Check the page size and offset.');
  if(msg.action!=='view'){
    const all=msg.action==='readAll',key=all?msg.through:msg.id;
    const index=messages.findIndex(m=>m.id===key);
    requireValue(index>=0,403,'Notification unavailable.');
    db.readNotices??={};
    const opened=db.readNotices[user]??={};
    for(const item of messages.slice(index,all?undefined:index+1)){
      item.opened=opened[item.id]??=now();
    }
    save('sample',db);
  }
  const offset=Math.min(msg.offset||0,Math.max(0,Math.floor((total-1)/limit)*limit));
  return {items:messages.slice(offset,offset+limit),unread:unread(),newest:messages[0]?.id,total,limit,offset};
}

function departmentReport(db,view,msg){
  const term=AMS_SEED.terms[0];
  requireValue((!msg.term||msg.term===term.id)&&['enrolment','performance'].includes(msg.kind)&&
    ['view','csv'].includes(msg.format),400,'Choose a report for the sample term.');
  const columns=msg.kind==='enrolment'?
    [['capacity','Capacity'],['enrolled','Enrolled'],['available','Available']]:
    [['enrolled','Enrolled'],['released','Released'],['pending','Unreleased'],['passed','Passed'],
      ['failed','Failed'],['average','Mean mark'],['rate','Pass rate (%)']];
  function totals(courses){
    const capacity=courses.reduce((sum,c)=>sum+c.capacity,0);
    const rows=db.academic.rows.filter(r=>Model.active(r)&&courses.some(c=>c.code===r.code));
    const published=rows.filter(r=>r.state==='Published'),released=published.length;
    const passed=published.filter(r=>Policy.grade(r.mark).points>0).length;
    const mean=sum=>released?Math.round(sum*100/released)/100:null;
    return {capacity,enrolled:rows.length,reserved:0,available:capacity-rows.length,released,
      passed,failed:released-passed,pending:rows.length-released,rate:mean(100*passed),
      average:mean(published.reduce((sum,r)=>sum+r.mark,0))};
  }
  const scope=view.department+' department';
  const items=view.offerings.map(c=>({...c,department:view.department,...totals([c])}));
  const summary=totals(view.offerings);
  if(msg.format==='csv'){
    const lines=[['Term','Scope','Department','Course','Title','Section',...columns.map(c=>c[1])],
      ...[...items,summary].map(r=>[term.name,scope,r.department||'Total',r.code,r.title,r.section,...columns.map(([k])=>r[k])])];
    return new Blob(['\ufeff'+lines.map(row=>row.map(x=>'"'+String(x??'').replaceAll('"','""')+'"').join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'});
  }
  return {kind:msg.kind,scope,term,terms:[term],date:now().slice(0,10),items,columns,totals:summary};
}

function staffRequest(path,msg){
  const directory=readDirectory(),p=activeOfflineAccount(directory);
  requireValue(!msg.actor||msg.actor===user,403,'Use your own account.');
  if(path==='/admin'){
    requireValue(p.role==='Administrator',403,'Administrator access required.');
    return accountRequest(directory,msg);
  }
  if(path==='/inbox'){
    requireValue(!msg.dataset||msg.dataset==='sample',403,'Use My sample.');
    return personalInbox(load('sample'),p,msg);
  }
  requireValue(p.role==='Head of Department'&&(!msg.department||msg.department===p.department),403,'Department access required.');
  const db=load('sample');
  let view=departmentData(db,directory.accounts,p.department);
  if(path==='/reports')return departmentReport(db,view,msg);
  requireValue(path==='/department',404,'Unknown resource.');
  if(msg.action==='staff'||msg.action==='offering'){
    const rows=msg.action==='staff'?view.staff:view.offerings;
    const record=rows.find(x=>x.id===msg.id);
    requireValue(record,403,'Record outside your department.');
    return {record};
  }
  requireValue(['view','result'].includes(msg.action),400,'Choose a department view.');
  if(msg.action==='result'){
    reviewOfflineResult(db,view,msg);
    view=departmentData(db,directory.accounts,p.department);
  }
  return view;
}
