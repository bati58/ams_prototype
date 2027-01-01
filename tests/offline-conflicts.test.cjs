// Exercise the shipped transport with separate clients sharing one browser store.
const test = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const vm = require('node:vm');
const Model = require('../model.js');
const AMSClient = require('../ams-client.js');
const offline = readFileSync(require.resolve('../web/offline.js'), 'utf8')+'\n'+readFileSync(require.resolve('../web/offline-staff.js'), 'utf8');

function sample(useCrypto = true) {
  const saved = new Map();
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
