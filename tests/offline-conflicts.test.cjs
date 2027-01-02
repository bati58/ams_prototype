// Exercise the shipped transport with separate clients sharing one browser store.
const test = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const vm = require('node:vm');
const Model = require('../model.js');
const AMSClient = require('../ams-client.js');
const offline = ['offline','offline-academic','offline-results','offline-staff']
  .map(name=>readFileSync(require.resolve('../web/'+name+'.js'),'utf8')).join('\n');

function sample(useCrypto = true,initial=null) {
  const saved = new Map();
  if(initial)saved.set('test.sample',JSON.stringify(initial));
  let seq = 0;
  const uid = () => 'request-' + (++seq);
  return async user => {
    const fetch = vm.runInNewContext(offline + '\napi', {
      Model, Policy:require('../policy.js'), AMS_SEED:require('../demo.json'), serverProfile:null, ComponentStates:require('../states.js'), user, uid, ns:'test.', mem:new Map(), navigator:{},
      crypto:useCrypto ? require('node:crypto').webcrypto : undefined, TextEncoder,
      store:{getItem:k=>saved.get(k), setItem:(k,v)=>saved.set(k,v)}
    });
    const client = new AMSClient(user, 'sample', {fetch, id:uid});
    await client.refresh(user==='A01'?{page:'queue'}:undefined);
    return client;
  };
}

const report = {title:'Example', severity:'S3', message:'Demo', release:'Test',
  test:'8A', environment:'Offline', steps:'Try', expected:'Expected', observed:'Observed', evidence:'Notes'};
const id = 'S01-CSE210';
const conflict = e => e.status === 409;

test('An unrelated ticket leaves mark entry valid and a competing mark stale', async () => {
  const open = sample();
  const student = await open('S01');
  const {series} = await student.refresh();
  await student.change('register', {code:'CSE210',series});
  const teacher = await open('I01'), other = await open('I01');
  await (await open('S02')).change('desk.report', report);
  const result = await teacher.change('submit', {id,version:1,mark:78,series});
  assert.equal(result.rows[0].mark, 78);
  await assert.rejects(other.change('submit', {id,version:1,mark:89}), conflict);
  const view = await (await open('R01')).refresh();
  assert.equal(view.events.length, 2);
  assert.equal(view.rows[0].version, 2);
});

test('A support case uses its own version and a lost response can be retried after another write', async () => {
  const open = sample();
  const student = await open('S01');
  const fetch = student.transport;
  let lost = true;
  student.transport = async (...args) => {
    const response = await fetch(...args);
    if (lost) { lost = false; throw Error('Lost response'); }
    return response;
  };
  await assert.rejects(student.change('desk.report',report), /Lost response/);
  const staff = await open('A01'), stale = await open('S01');
  await (await open('S02')).change('desk.report', report);
  const pending = JSON.parse(student.pending);
  const replay = await student.retry();
  assert.equal(replay.cases.length, 1);
  pending.data.title = 'Different request';
  const mismatch = await fetch('/api', {body:JSON.stringify(pending)});
  assert.equal(mismatch.status, 409);
  const comment = {id:1,version:1,message:'Investigating'};
  await staff.change('desk.comment', comment);
  await assert.rejects(stale.change('desk.comment', comment), conflict);
  const current = await staff.refresh({page:'queue'});
  assert.equal(current.cases.length, 2);
  assert.equal((await staff.refresh({page:'case',id:1})).cases[0].timeline.length, 2);
});

test('Reset invalidates even reused case and enrolment IDs and an old reset confirmation', async () => {
  const open = sample(false);
  const student = await open('S01');
  const seed = async () => {
    await student.refresh();
    await student.change('register',{code:'CSE210'});
    await student.change('desk.report',report);
  };
  await seed();
  const teacher = await open('I01'), staff = await open('A01'), reset = await open('R01');
  await student.change('desk.report',report);
  await assert.rejects(reset.change('reset',{}), conflict);
  await reset.refresh();
  await reset.change('reset',{});
  await seed();
  await assert.rejects(teacher.change('submit',{id,version:1,mark:90}), conflict);
  await assert.rejects(staff.change('desk.comment',{id:1,version:1,message:'Old'}), conflict);
  const view = await reset.refresh();
  assert.equal(view.rows[0].mark, null);
  assert.equal((await student.refresh({page:'case',id:1})).cases[0].timeline.length, 1);
});

test('Storage failures and isolated samples use the real offline adapter',()=>{
  const backing=new Map();
  const store={
    getItem:key=>backing.get(key),
    setItem:(key,value)=>backing.set(key,value)
  };
  const db=vm.runInNewContext(offline+'\n({load,save})',{
    Model, AMS_SEED:require('../demo.json'), ComponentStates:require('../states.js'), store, ns:'test.', uid:()=> 'example'
  });
  const sample=db.load('sample');
  const example=db.load('example');
  const write=store.setItem;
  store.setItem=()=>{throw Error('quota')};
  sample.academic=Model.apply(sample.academic,'S01',{action:'register',code:'CSE210'});
  assert.throws(()=>db.save('sample',sample),{status:503,kind:'write'});
  assert.equal(db.load('sample').academic.rows.length,0);
  store.setItem=write;
  db.save('sample',sample);
  assert.equal(db.load('sample').academic.rows.length,1);
  assert.equal(JSON.stringify(db.load('example')),JSON.stringify(example));
  backing.set('test.sample','{broken');
  assert.throws(()=>db.load('sample'),{kind:'damaged'});
  store.getItem=()=>{throw Error('blocked')};
  assert.throws(()=>db.load('sample'),{kind:'read'});
  assert.equal(backing.get('test.sample'),'{broken');
});

test('A saved single-mark sample upgrades without changing enrolments, grades or event history', async()=>{
  const original=Model.empty();
  const registered=Model.apply(original,'S01',{action:'register',code:'CSE210'});
  const submitted=Model.apply(registered,'I01',{action:'submit',id,version:1,mark:83});
  const published=Model.apply(submitted,'R01',{action:'publish',id,version:2});
  const old={version:'old',cases:[],reviews:[],academic:published,receipts:{}};
  const open=sample(true,old);
  const student=await open('S01');
  const first=await student.refresh();
  assert.equal(first.assessment.gpa.cumulative.gpa,3.75);
  assert.equal(first.registry.results[0].mark,83);
  await student.change('registry.request',{field:'phone',proposed:'12345',reason:'New number'});
  const office=await open('R01');
  const next=await office.refresh();
  assert.equal(next.registry.corrections.length,1);
  assert.equal(next.events.length,3);
  assert.equal(next.registry.results[0].mark,83);
  assert.equal(next.series,original.series);
  await assert.rejects(student.change('registry.department',{id:'NEW',name:'New'}),{status:403});
});

test('A new term, custom offering, CSV records and unpublished amendments survive switching roles',async()=>{
  const open=sample(),office=await open('R01');
  const setup=(kind,data)=>office.change('registry.'+kind,data);
  const imported=await setup('import',{csv:'id,name,programme,year,status,phone\nST100,Liya Alemu,CSE,1,Active,\nBAD,Unknown,XX,3,Active,\n'});
  assert.equal(imported.registry.imported.accepted,1);
  assert.equal(imported.registry.imported.errors.length,1);
  await setup('course',{id:'CS401',name:'Software design',programme:'CSE',credits:'4'});
  await setup('term',{id:'T2',name:'Second term',year:'Sample year',start:'2020-01-01',end:'2099-12-01',opens:'2020-01-01',closes:'2099-11-01'});
  await setup('section',{term:'T2',id:'T2-B',name:'B'});
  const offering={id:'LAB-B',section:'T2-B',code:'CS401',instructor:'I01',capacity:'12',published:false};
  await setup('offering',offering);
  await setup('activate',{id:'T2'});
  const student=await open('S01');
  assert.equal((await student.refresh()).offerings.length,0);
  await setup('offering',{...offering,published:true,edit:true});
  const reg=await student.change('registry.add',{term:'T2',offerings:['LAB-B']});
  const key=reg.rows[0].id;
  assert.equal(reg.schedule.confirmed,4);
  const teacher=await open('I01');
  assert.equal((await teacher.refresh()).offerings[0].sectionName,'B');
  await teacher.change('submit',{id:key,version:1,mark:81});
  await office.change('publish',{id:key,version:2});
  await teacher.change('amend',{id:key,version:3,scores:['92.25'],reason:'Corrected entry'});
  const transcript=await student.refresh();
  assert.equal(transcript.rows[0].mark,81);
  assert.equal(transcript.registry.results[0].mark,81);
  assert.equal(transcript.assessment.gpa.cumulative.credits,4);
  await assert.rejects(office.change('publish',{id:key,version:4}),conflict);
  await office.refresh();
  await setup('activate',{id:'T1'});
  const previous=await student.refresh();
  assert.equal(previous.rows.length,0);
  assert.equal(previous.registry.results[0].termId,'T2');
});

test('Role-specific reports exclude unassigned classes and unapproved marks',async()=>{
  const open=sample(),student=await open('S01'),teacher=await open('I01');
  const read=async(client,kind)=>client.transport('/reports',{body:JSON.stringify({kind,format:'view'})});
  await student.change('register',{code:'CSE210'});
  await teacher.change('submit',{id,version:1,mark:75});
  assert.equal((await read(student,'enrolment')).status,403);
  assert.equal((await read(teacher,'transcript')).status,403);
  assert.equal((await (await read(student,'transcript')).json()).items.length,0);
  const report=await (await read(teacher,'performance')).json();
  assert.equal(report.items.length,2);
  assert.equal(report.totals.released,0);
  assert.equal(report.totals.pending,1);
  const office=await open('R01');
  assert.equal((await (await read(office,'enrolment')).json()).items.length,3);
});
