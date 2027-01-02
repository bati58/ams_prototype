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
    (['Registrar','Administrator'].includes(p.role)?p.department===null:typeof p.department==='string'&&/^[A-Z][A-Z0-9_-]{0,23}$/.test(p.department)) &&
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
  const catalog=load('sample').catalog||newCatalog();
  const departments=Object.fromEntries(catalog.department.map(d=>[d.id,d.name]));
  requireValue(['view','create','edit'].includes(msg.action),400,'Choose an account action.');
  if(msg.action!=='view'){
    const id=msg.id,old=accounts[id],creating=msg.action==='create';
    requireValue(typeof id==='string'&&/^[A-Z][A-Z0-9]{2,19}$/.test(id),400,'Enter a valid account ID.');
    requireValue(creating?!old:old&&old.revision===msg.revision,409,
      creating?'Account ID already in use.':'The account changed. Refresh the directory.');
    const next={id,name:msg.name?.trim(),email:msg.email?.trim().toLowerCase(),role:msg.role,
      department:msg.department,active:creating?true:msg.active,revision:(old?.revision||0)+1};
    requireValue(validProfile(next)&&(!next.department||Object.hasOwn(departments,next.department)),400,'Check the name, email address, role and department.');
    requireValue(!old||next.role===old.role,400,'Offline roles are fixed after creation.');
    requireValue(!old||old.department===next.department||!['Instructor','Head of Department'].includes(old.role),
      400,'Staff assignments are fixed for this sample.');
    requireValue(id!==user||next.active,409,'You cannot deactivate your own account.');
    requireValue(!Object.values(accounts).some(p=>p.id!==id&&p.email===next.email),409,'Email address already in use.');
    requireValue(!lookup(catalog.students,id)||next.role==='Student',400,'This ID is linked to a student record.');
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
    departments,events};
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
  const courses=db.catalog?catalogCourses(db.catalog):Model.courses;
  const records=new Map(db.academic.rows.map(row=>[row.id,row]));
  for(const event of db.academic.events){
    const row=records.get(event.id),course=courses.find(c=>c.offering===rowOffering(row));
    const student=role==='Student'&&row.student===user&&['Registered','Dropped','Published'].includes(event.state);
    const instructor=role==='Instructor'&&course.instructor===user&&event.actor!==user;
    const head=role==='Head of Department'&&course.department===profile.department;
    const registrar=role==='Registrar'&&event.state==='Submitted';
    if(!student&&!instructor&&!head&&!registrar)continue;
    const section=course.sectionName||AMS_SEED.sections.find(s=>s.id===course.section).name;
    add(event.seq,event.time,event.state==='Published'?'Release':'Activity',label[event.state],
      row.code+' · Section '+section+(student?'':' · '+row.student+' · v'+event.version));
  }
  for(const plan of db.catalog?.plans||[]){
    if(role==='Head of Department'&&plan.status==='Pending'&&!plan.decisions[profile.department]&&
        plan.ids.some(id=>lookup(courses,id).department===profile.department)){
      add('p'+plan.id,plan.submitted,'Registration','Registration request #'+plan.id,'Review this request in Registrations.');
    }
    if(role==='Student'&&plan.student===user){
      for(const [dept,d] of Object.entries(plan.decisions)){
        add('p'+plan.id+'d'+dept,d.time,'Registration',dept+' · '+d.decision,d.reason);
      }
    }
  }
  for(const item of db.catalog?.corrections||[]){
    if(role==='Registrar')add('c'+item.id,item.submitted,'Records','Student correction request','Review '+item.student+' in Corrections.');
    if(item.student===user&&item.reviewed)add('r'+item.id,item.reviewed,'Records','Correction '+item.status.toLowerCase(),item.response);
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
  const db=load('sample');
  const academic=academicContext(db,directory.accounts);
  if(path==='/reports')return academic.report(p,msg);
  requireValue(p.role==='Head of Department'&&(!msg.department||msg.department===p.department),403,'Department access required.');
  requireValue(path==='/department',404,'Unknown resource.');
  const view=academic.department(p);
  if(msg.action==='staff'||msg.action==='offering'){
    const rows=msg.action==='staff'?view.staff:view.offerings;
    const record=rows.find(x=>x.id===msg.id);
    requireValue(record,403,'Record outside your department.');
    return {record};
  }
  requireValue(['view','result','decide'].includes(msg.action),400,'Choose a department view.');
  if(msg.action!=='view'){
    if(msg.action==='result')academic.review(p,msg);
    else academic.decide(msg,p.department);
    db.version=uid();
    save('sample',db);
    return academicContext(db,directory.accounts).department(p);
  }
  return view;
}
