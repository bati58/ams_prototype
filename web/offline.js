  const now=()=>new Date().toISOString();
  const copy=x=>JSON.parse(JSON.stringify(x));
  const requireValue=(ok,code,message)=>{
    if(!ok) throw Object.assign(new Error(message),{status:code});
  };
  const periods=['Start of term','Registration and add/drop','Assessment deadline','Result release','Academic break'];
  const steps={
    assign:['Reported','Analysis','owner due containment'],
    cause:['Analysis','Correction','method cause requirement evidence'],
    correct:['Correction','Verification','change fix prevention'],
    verify:['Verification','Verified','reviewer retest regression evidence result'],
    close:['Verified','Closed','lesson risk regression'],
    reopen:['Closed','Reported','']
  };
  function deadlines(created, sev) {
    const ms=Date.parse(created);
    function days(n){
      const d=new Date(ms+10800000);
      while(n>0){
        d.setUTCDate(d.getUTCDate()+1);
        if(d.getUTCDay()%6!==0)n--;
      }
      return new Date(d.getTime()-10800000).toISOString();
    }
    const hours=n=>new Date(ms+n*3600000).toISOString();
    const [respond_by,resolve_by]={S1:[hours(.5),hours(4)],S2:[hours(2),days(1)],
      S3:[days(1),days(5)],S4:[days(3),'Next release']}[sev];
    return {respond_by,resolve_by};
  }
  function report(db,who,title,severity,message,evidence) {
    const created=now(),id=(db.cases[0]?.id||0)+1;
    db.cases.unshift({id,reporter:who,title,severity,created,status:'Reported',version:1,
      first_response:null,...deadlines(created,severity),
      timeline:[{actor:who,time:created,step:'report',message,evidence}]});
  }
  function initial(key){
    const example=key==='example';
    const db={academic:example?Model.example():Model.empty(),cases:[],reviews:[],version:uid(),receipts:{}};
    if(example) [['R01','Release check unavailable'],['I01','Class list failed to load'],
        ['S01','Seat count needs checking'],['S02','Clarify a label']].forEach(([a,t],i)=>
          report(db,a,t,'S'+(i+1),'Fictional worked example for practice.',{}));
    return db;
  }
  const damaged = new Map();
  function readRaw(key){
    try{return store?store.getItem(ns+key):mem.get(key)}
    catch{throw ComponentStates.readFailure()}
  }
  function save(key,db){
    const serialized=JSON.stringify(db);
    if(store){
      try{store.setItem(ns+key,serialized)}
      catch{throw ComponentStates.writeFailure()}
    }else mem.set(key,serialized);
  }
  function validate(db){
    const str=x=>typeof x==='string'&&!!x.trim();
    const date=x=>str(x)&&Number.isFinite(Date.parse(x));
    const id=x=>Number.isSafeInteger(x)&&x>0;
    const record=x=>x&&typeof x==='object'&&!Array.isArray(x);
    function valid(ok){if(!ok)throw Error('Invalid stored record')}
    valid(record(db)&&str(db.version)&&Array.isArray(db.cases)&&Array.isArray(db.reviews));
    ComponentStates.decode(JSON.stringify(db.academic));
    valid(db.receipts==null||record(db.receipts)&&Object.entries(db.receipts).every(([k,v])=>k.startsWith('request:')&&str(v)));
    valid(db.last==null||str(db.last.id)&&str(db.last.body));
    const {accounts}=readDirectory();
    let previous=Infinity;
    for(const c of db.cases){
      valid(id(c.id)&&c.id<previous&&Object.hasOwn(accounts,c.reporter)&&str(c.title)&&
        ['S1','S2','S3','S4'].includes(c.severity)&&date(c.created)&&date(c.respond_by)&&
        (date(c.resolve_by)||c.resolve_by==='Next release')&&(c.first_response===null||date(c.first_response))&&
        Array.isArray(c.timeline)&&id(c.version)&&c.version===c.timeline.length);
      previous=c.id;
      let state;
      for(const [i,e] of c.timeline.entries()){
        // Earlier files used the Registrar for support. Retain their existing history.
        const operator=accounts[e.actor]?.role;
        valid((c.reporter===e.actor||['Administrator','Registrar'].includes(operator))&&str(e.message)&&date(e.time)&&record(e.evidence)&&
          Object.values(e.evidence).every(str));
        if(!i){
          valid(e.actor===c.reporter&&e.step==='report');
          state='Reported';
        }else if(e.step==='comment')valid(state!=='Closed');
        else if(['start','resolve'].includes(e.step)){
          valid(operator==='Administrator'&&state!=='Closed'&&(e.step==='resolve'||state==='Reported'));
          state=e.step==='start'?'Analysis':'Closed';
        }else{
          valid(Object.hasOwn(steps,e.step)&&(['Administrator','Registrar'].includes(operator)||e.step==='reopen'));
          const [from,to,fields]=steps[e.step];
          valid(from===state&&fields.split(' ').filter(Boolean).every(k=>str(e.evidence[k])));
          if(e.step==='verify')valid(['Pass','Fail'].includes(e.evidence.result));
          state=e.step==='verify'&&e.evidence.result==='Fail'?'Analysis':to;
        }
      }
      valid(state===c.status);
    }
    for(const r of db.reviews)valid(periods.includes(r.period)&&['Checked','Needs work'].includes(r.decision)&&
      str(r.owner)&&str(r.evidence)&&date(r.time));
    return db;
  }
  function load(key){
    const raw=readRaw(key);
    damaged.delete(key);
    if(raw==null){const db=initial(key);save(key,db);return db}
    try{return validate(JSON.parse(raw))}
    catch{
      damaged.set(key,raw);
      throw Object.assign(new Error('This sample is damaged. Its original contents are still available. The Registrar can export or reset this sample.'),{status:503,kind:'damaged'});
    }
  }
  async function locked(key,work){
    if(!navigator.locks?.request)return work();
    // Firefox reports rejected Web Locks callbacks as page errors, even for handled conflicts.
    const result=await navigator.locks.request(ns+key,async()=>{
      try{return {value:await work()}}
      catch(error){return {error}}
    });
    if('error' in result)throw result.error;
    return result.value;
  }
  // Do not parse the damaged value or overwrite a concurrent repair.
  async function recovery(key,operation){
    return locked(key,()=>{
      requireValue(user==='R01'&&damaged.has(key),403,'Registrar recovery requires a damaged sample.');
      const original=damaged.get(key);
      requireValue(readRaw(key)===original,409,'Storage changed. Reload before continuing.');
      if(operation==='export')return original;
      requireValue(operation==='reset',400,'Unknown recovery operation.');
      save(key,initial(key));
      damaged.delete(key);
    });
  }
  function support(db,actor,staff,op,d){
    const field=(k,max=1500)=>{
      const value=typeof d[k]==='string'?d[k].trim():'';
      requireValue(value&&value.length<=max,400,'Check the '+k+' field.');
      return value;
    };
    const message=field('message');
    if(op==='create'||op==='report'){
      const severity=op==='create'?'S3':d.severity;
      requireValue(['S1','S2','S3','S4'].includes(severity),400,'Choose severity.');
      const evidence=op==='create'?{}:Object.fromEntries(
        'release test environment steps expected observed evidence'.split(' ').map(k=>[k,field(k)]));
      report(db,actor,field('title',120),severity,message,evidence);
      return db.cases[0].id;
    }
    const row=db.cases.find(c=>c.id===d.id);
    requireValue(row&&(staff||row.reporter===actor),403,'Request unavailable.');
    requireValue(row.version===d.version,409,'Refresh this request.');
    requireValue(['comment','reopen','start','resolve'].includes(op),400,'Choose a support action.');
    requireValue(staff||op==='reopen'||op==='comment',403,'Administrator required.');
    requireValue((row.status==='Closed')===(op==='reopen')&&(op!=='start'||row.status==='Reported'),409,'Refresh this request.');
    if(op==='start'||op==='resolve')row.first_response ||= now();
    row.status=({start:'Analysis',resolve:'Closed',reopen:'Reported'})[op]||row.status;
    row.timeline.push({actor,time:now(),step:op,message,evidence:{}});
    row.version++;
    return row.id;
  }
  function supportView(db,actor,dataset,staff,desk){
    const base={actor,dataset,version:db.version,series:db.academic.series};
    const visible=db.cases.filter(c=>staff||c.reporter===actor);
    if(desk.page==='case'){
      const row=copy(visible.find(c=>c.id===desk.id)||null);
      requireValue(row,403,'Request unavailable.');
      if(!staff)for(const e of row.timeline)if(e.step!=='report')delete e.evidence;
      return {...base,cases:[row]};
    }
    const {page='queue',limit=10,offset=0,query=''}=desk;
    requireValue(page==='queue'&&Number.isInteger(limit)&&limit>=1&&limit<=50&&
      Number.isInteger(offset)&&offset>=0&&typeof query==='string'&&query.length<=120,400,'Check the search and page.');
    const rows=visible.filter(c=>[c.id,c.title,c.severity,c.reporter].join(' ').toLowerCase().includes(query.trim().toLowerCase()));
    const start=Math.min(offset,Math.max(0,Math.floor((rows.length-1)/limit)*limit));
    const cases=rows.slice(start,start+limit).map(({timeline,...row})=>row);
    return {...base,cases,offset:start,total:rows.length,limit};
  }
  // The practice term allows direct changes until an instructor submits the first mark.
  function studentSchedule(academic,actor,view){
    const rows=new Map(academic.rows.filter(r=>r.student===actor).map(r=>[r.id,r]));
    const courses=new Map(view.offerings.map(c=>{
      c.credits??=3;
      c.sectionName=AMS_SEED.sections.find(section=>section.id===c.section).name;
      return [c.code,c];
    }));
    let confirmed=0;
    for(const r of view.rows){
      const stored=rows.get(r.id),c=courses.get(r.code);
      confirmed+=c.credits;
      r.offering=c.offering;
      if(stored.state==='Registered')r.dropVersion=stored.version;
    }
    const plans=[];
    for(const event of academic.events){
      if(!rows.has(event.id)||!['Registered','Dropped'].includes(event.state))continue;
      const c=courses.get(rows.get(event.id).code);
      plans.push({id:event.seq,code:c.code,title:c.title,section:c.sectionName,submitted:event.time,
        status:event.state==='Registered'?'Approved':'Dropped'});
    }
    view.currentTerm=AMS_SEED.terms[0];
    view.schedule={practice:true,confirmed,reserved:0,classes:[],plans:plans.reverse(),
      policy:{minimum:0,approval:false,clearance:false,restrict_programme:false}};
  }
  function state(db,actor,dataset){
    const staff=Model.people[actor].role==='Registrar';
    const view=Model.view(db.academic,actor);
    if(dataset==='sample'&&Model.people[actor].role==='Student')studentSchedule(db.academic,actor,view);
    if(staff||Model.people[actor].role==='Instructor'){
      for(const row of view.rows){
        const decision=db.departmentReviews?.[row.id];
        if(decision?.version===row.version)row.offlineApproval=decision;
      }
    }
    const visible=new Set([actor,...view.rows.map(r=>r.student),...view.events.map(e=>e.actor),...view.offerings.map(c=>c.instructor)]);
    const people=Object.fromEntries([...visible].map(id=>[id,{name:Model.people[id].name,role:Model.people[id].role}]));
    return {actor,dataset,version:db.version,series:db.academic.series,...view,people};
  }
  async function receiptFor(raw){
    // Avoid keeping duplicate copies of every report and mark in browser storage.
    if(!globalThis.crypto?.subtle)return raw;
    const hash=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(raw));
    return Array.from(new Uint8Array(hash),n=>n.toString(16).padStart(2,'0')).join('');
  }
  function perform(body,raw,receipt,profile){
    const {actor,dataset,action,data,version,requestId}=body;
    const staff=profile.role==='Administrator';
    const writing=typeof action==='string'&&action.startsWith('desk.');
    const desk=action==='view'&&body.desk;
    requireValue(!!user&&actor===user&&['sample','example'].includes(dataset)&&
      (writing||desk||Object.hasOwn(Model.people,actor)),403,'Unknown sample or role.');
    let db=load(dataset);
    if(desk){
      requireValue(!body.series||body.series===db.academic.series,409,'The sample changed. Reopen Help & support.');
      return supportView(db,actor,dataset,staff,desk);
    }
    if(action!=='view'){
      requireValue(data&&typeof requestId==='string'&&/^[a-zA-Z0-9_-]{8,80}$/.test(requestId),400,'Request ID and data required.');
      const key='request:'+requestId;
      if(db.last?.id===requestId){ // Samples saved before Phase 8A.
        requireValue(db.last.body===raw,409,'Request changed.');
      }else if(db.receipts?.[key]){
        requireValue(db.receipts[key]===receipt,409,'Request changed.');
      }else{
        requireValue(data.series===db.academic.series,409,'This sample was reset. Refresh the records.');
        if(action==='reset'){
          requireValue(actor==='R01',403,'Only the Registrar can reset a sample.');
          requireValue(version===db.version,409,'The sample changed. Review it before resetting.');
          db=initial(dataset);
        }else if(writing){
          db.caseReceipts??={};
          db.caseReceipts[key]=support(db,actor,staff,action.slice(5),data);
        }else{
          if(action.startsWith('registry.'))requireValue(dataset==='sample',403,'Use My sample for Add / drop.');
          db.academic=Model.apply(db.academic,actor,{...data,action});
        }
        db.version=uid();
        db.receipts??={};
        db.receipts[key]=receipt;
        save(dataset,db);
      }
      if(writing)return supportView(db,actor,dataset,staff,{page:'case',id:db.caseReceipts?.[key]||data.id});
    }
    return state(db,actor,dataset);
  }
  const api=async (path,options)=>{
    try{
      const body=JSON.parse(options.body);
      if(path!=='/api'){
        const key=path==='/admin'?'directory':'sample';
        const output=await locked(key,()=>staffRequest(path,body));
        return {ok:true,status:200,json:async()=>copy(output),blob:async()=>output};
      }
      const receipt=body.action==='view'?null:await receiptFor(options.body);
      const commit=()=>{
        const profile=activeOfflineAccount(readDirectory());
        return perform(body,options.body,receipt,profile);
      };
      const output=await locked(body.dataset,commit);
      return {ok:true,status:200,json:async()=>copy(output)};
    }catch(e){
      return {ok:false,status:e.status||500,json:async()=>({error:e.message,kind:e.kind})};
    }
  };

// This file is only bundled in the standalone demonstration.
const demoPassword='AMSdemo7';
function refreshDemoActors(){
  let accounts;
  try{accounts=readDirectory().accounts}
  catch{accounts=starterAccounts()}
  actors=shortcutIds.map(id=>accounts[id]).filter(p=>p.active);
  showShortcuts();
}
// Only an opaque change marker is copied to the tab, never the password or its digest.
function passwordVersion(id){
  const raw=readRaw('credential.'+id);
  if(!raw)return '';
  try{return JSON.parse(raw).version||'legacy'}catch{return 'invalid'}
}
function verifySession(){
  if(!user)return;
  try{activeOfflineAccount(readDirectory())}
  catch{leave('Account changed or unavailable. Sign in again.')}
}
function initialize(last){
  document.querySelector('label[for="user-id"]').textContent='Account ID or email';
  el('user-id').placeholder='Enter your account ID or email';
  el('user-id').maxLength=160;
  refreshDemoActors();
  setupMode(false);
  window.addEventListener('storage',event=>{
    if(!event.key||event.key===ns+'directory'||event.key===ns+'credential.'+user){
      if(user)verifySession();
      else refreshDemoActors();
    }
  });
  if(!last||!store)return;
  try{
    const profile=readDirectory().accounts[last.actor];
    if(profile?.active&&profile.revision===last.revision&&passwordVersion(profile.id)===last.passwordVersion){
      serverProfile=profile;
      enter(profile.id,last);
      return;
    }
  }catch{}
  el('hint').textContent='Account changed or unavailable. Sign in again.';
}
// The five public practice shortcuts stay independent of manual sign-in.
function authenticateActor(id){
  const profile=readDirectory().accounts[id];
  requireValue(shortcutIds.includes(id)&&profile?.active,401,'This practice account is unavailable.');
  serverProfile=profile;
  enter(id);
}
function stopTransport(){}
function expireSession(){}
function keepSession(){verifySession()}
function signOut(){leave()}
async function passwordDigest(password,salt){
  requireValue(globalThis.crypto?.subtle,400,'This browser cannot change offline passwords. Open the file in a current browser.');
  const key=await crypto.subtle.importKey('raw',new TextEncoder().encode(password),'PBKDF2',false,['deriveBits']);
  const bits=await crypto.subtle.deriveBits({name:'PBKDF2',salt:new Uint8Array(salt),iterations:600000,hash:'SHA-256'},key,256);
  return btoa(String.fromCharCode(...new Uint8Array(bits)));
}
async function matchesPassword(id,password){
  const raw=readRaw('credential.'+id);
  if(raw==null)return password===demoPassword;
  const {salt,digest}=JSON.parse(raw);
  return await passwordDigest(password,salt)===digest;
}
async function authenticate(id,password){
  const {accounts}=readDirectory();
  const profile=Object.values(accounts).find(p=>p.id===id||p.email?.toUpperCase()===id);
  requireValue(profile?.active&&await matchesPassword(profile.id,password),401,'Check the account ID or email, password and account status.');
  serverProfile=profile;
  enter(profile.id);
}
function updatePassword(old,password){
  const id=user;
  return locked('credential.'+id,async()=>{
    requireValue(await matchesPassword(id,old),400,'Current password is incorrect.');
    const salt=Array.from(crypto.getRandomValues(new Uint8Array(16)));
    const digest=await passwordDigest(password,salt);
    requireValue(user===id,403,'Account changed. Sign in again.');
    activeOfflineAccount(readDirectory());
    save('credential.'+id,{salt,digest,version:uid()});
  });
}
