// node test-client.cjs
const AMSClient = require('./ams-client.js');

async function test() {
  let count = 0, id = 0;
  const history = [];
  let status = 200, fail = false, other = false;
  const check = (value, label) => {
    if (!value) throw Error(label);
    console.log('PASS', ++count, label);
  };
  const options = {
    id: () => 'test-request-' + (++id),
    fetch: async (url, config) => {
      if (url !== '/api' || config.method !== 'POST') throw Error('Wrong endpoint');
      const m = JSON.parse(config.body);
      history.push(config.body);
      if (fail) throw Error('No connection');
      return {ok: status === 200, status, json: async () => ({
        actor: other ? 'S02' : m.actor, version: 'v' + history.length, series: 'sample-generation',
        dataset: m.dataset, error: 'Rejected'
      })};
    }
  };
  async function rejected(call) {
    try { await call(); return false; } catch (error) { return error; }
  }
  const s = new AMSClient('S01', 'sample', options);
  check(await rejected(() => s.change('register', {})) && !history.length,
    'Must load a current version before writing');
  await s.refresh();
  const inflight = s.change('register', {course: 'C01'});
  check(await rejected(() => s.change('register', {course: 'C01'})) && history.length === 2,
    'A fast double click submits once');
  await inflight;
  check(JSON.parse(history[1]).version === 'v1' && s.version === 'v2' &&
      JSON.parse(history[1]).data.series === 'sample-generation',
    'Each write includes the sample generation and advances the version on success');
  fail = true;
  const data = {course: 'C01'};
  await rejected(() => s.change('drop', data));
  const original = history.at(-1);
  data.course = 'C02';
  check(!s.busy && s.pending === original, 'Network failure preserves the original request');
  check(await rejected(() => s.change('drop', data)) && history.at(-1) === original,
    'An unresolved save blocks a competing change');
  fail = false;
  await s.retry();
  check(history.at(-1) === original && !s.pending, 'Retry reuses the exact payload and ID');
  status = 409;
  const conflict = await rejected(() => s.change('register', data));
  check(conflict.status === 409 && s.version === null && !s.pending,
    'A stale change requires a refresh');
  status = 200;
  await s.refresh();
  status = 422;
  await rejected(() => s.change('register', {}));
  check(!s.pending && s.version && !s.busy, 'Validation failure permits a corrected submission');
  status = 200;
  other = true;
  check(await rejected(() => s.refresh()) && s.version === null, 'Wrong identity is rejected');
  other = false;
  for (const actor of ['S01', 'I01', 'R01']) {
    const fresh = new AMSClient(actor, 'example', options);
    await fresh.refresh();
    const m = JSON.parse(history.at(-1));
    check(m.actor === actor && m.dataset === 'example', 'Preserve the active sample for ' + actor);
  }
}
test().catch(e => { console.error(e); process.exitCode = 1; });
