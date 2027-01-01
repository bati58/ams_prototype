"""Table 19 checks for AMS Phase 15. Python 3.10+ and the AMS server dependencies.
Run python checks.py. Uses disposable databases.
Do not run with -O. The assertions are part of the test.
"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, closing
from pathlib import Path
from tempfile import TemporaryDirectory
from qa import initialize, request, approve_result
from uuid import uuid4
import json
import sqlite3
import subprocess
import sys

if not __debug__:
    raise SystemExit("Use Python with assertions enabled")
root = Path(__file__).resolve().parent
if json.loads((root / 'demo.json').read_text(encoding='utf-8'))['phase'] != '15':
    raise SystemExit('Select the extracted Phase 15 folder containing app.py')

@contextmanager
def service(folder):
    global address
    proc = subprocess.Popen([sys.executable, '-B', 'app.py', '--data-dir', str(folder),
                             '--port', '0'], cwd=root, stdout=subprocess.PIPE, text=True)
    try:
        address = proc.stdout.readline().strip()
        assert address.startswith('http://127.0.0.1:')
        initialize(address)
        yield
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=6)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        proc.stdout.close()

def send(body, expected=200):
    status, data = request(address,body,expected)
    return status if expected is None else data

def read(actor):
    return send(dict(action='view', actor=actor, dataset='sample'))

def prepare(actor, op, **data):
    v = read(actor)
    return dict(actor=actor, dataset='sample', action=op, version=v['version'],
                requestId=uuid4().hex, data=dict(series=v['series'], **data))

def act(actor, op, expected=200, **data):
    return send(prepare(actor, op, **data), expected)

def views():
    return [read(a) for a in ['S01','S02','I01','I02','R01']]

def maintenance(action, source, destination):
    subprocess.run([sys.executable, '-B', 'maintenance.py', action, str(source), str(destination)],
                   cwd=root, stdout=subprocess.PIPE, check=True)

with TemporaryDirectory() as tmp:
    base = Path(tmp)
    db, backup, restored = base/'trial', base/'copy', base/'restored'
    rid = 'S01-CSE210'
    with service(db):
        offerings = {o['code']:o for o in read('S01')['offerings']}
        assert {k:r['left'] for k,r in offerings.items()} == {'CSE210':1,'CSE220':3,'CSE310':2}
        assert offerings['CSE310']['prerequisite'] == 'CSE210'
        print('PASS P-01 Catalogue, initial seat counts and prerequisite')
        a = act('S01','register',code='CSE210')
        assert next(o for o in a['offerings'] if o['code']=='CSE210')['left']==0
        assert read('I01')['rows'][0]['id']==rid
        print('PASS P-02 Seat reserved and assigned roster updated')
        before = views()
        act('S01','register',409,code='CSE210')
        assert before==views()
        print('PASS P-03 Duplicate refused without changes to views or events')
        act('S01','register',409,code='CSE310')
        act('S02','register',code='CSE310')
        assert read('I02')['rows'][0]['student']=='S02'
        print('PASS P-04 Prior pass enforced for CSE310')
        with ThreadPoolExecutor(2) as pool:
            for _ in range(25):
                act('R01','reset')
                requests = [prepare(w,'register',code='CSE210') for w in ('S01','S02')]
                codes = list(pool.map(lambda cmd: send(cmd,None),requests))
                assert sorted(codes)==[200,409]
                latest = read('R01')
                assert len(latest['events'])==len(latest['rows'])==1
                assert latest['rows'][0]['student']==['S01','S02'][codes.index(200)]
        print('PASS P-05 One registration, one conflict, one event in each of 25 simultaneous pair trials')
        act('R01','reset')
        for actor, score in [('S01',0),('S02',100)]:
            regid = actor+'-CSE220'
            act(actor,'register',code='CSE220')
            for bad in [True, None, -1, 101, '1.5', 'x', '']:
                act('I01','submit',400,id=regid,version=1,mark=bad)
            response=act('I01','submit',id=regid,version=1,mark=score)
            assert next(x for x in response['rows'] if x['id']==regid)['mark']==score
        print('PASS P-06 Both endpoints accepted and invalid marks refused')
        act('R01','reset')
        act('S01','register',code='CSE210')
        for actor in ['I02','R01','S01']:
            act(actor,'submit',403,id=rid,version=1,mark=78)
        act('I01','submit',id=rid,version=1,mark=78)
        for actor in ['I01','I02','S01']:
            act(actor,'publish',403,id=rid,version=2)
        assert len(read('R01')['events'])==2
        print('PASS P-07 Role and assignment guards for selected identities')
        assert read('R01')['rows'][0]['mark']==78
        assert read('S01')['rows'][0]['mark'] is None
        print('PASS P-08 Registrar sees 78, student does not')
        for reason in ['', '  ', 'a'*301]:
            act('R01','return',400,id=rid,version=2,reason=reason)
        act('R01','return',id=rid,version=2,reason='Please check the laboratory total.')
        assert 'reason' not in read('S01')['rows'][0]
        act('I01','submit',id=rid,version=3,mark=82)
        new = read('R01')
        assert new['rows'][0]['mark']==82 and new['rows'][0]['version']==4
        print('PASS P-09 Reason required, internal feedback hidden and 82 resubmitted')
        act('R01','publish',409,id=rid,version=2)
        assert read('R01')==new and len(new['events'])==4
        print('PASS P-10 Superseded submission refused with no event')
        act('R01','publish',409,id=rid,version=4)
        approve_result(address,rid,4)
        act('R01','publish',id=rid,version=4)
        assert read('S01')['rows'][0]['mark']==82 and not read('S02')['rows']
        assert [row['version'] for row in read('R01')['events']]==[5,4,3,2,1]
        print('PASS P-11 Only S01 sees the released 82 among the two students, five accepted events')
        act('R01','reset')
        act('S01','register',code='CSE210')
        act('I01','submit',id=rid,version=1,mark=82)
        act('R01','publish',409,id=rid,version=2)
        approve_result(address,rid,2)
        act('R01','publish',id=rid,version=2)
        before=views()
        act('I01','submit',409,id=rid,version=3,mark=90)
        assert before==views() and len(before[-1]['events'])==3
        print('PASS P-12 Published overwrite refused, three events plus department decision preserved')
        with closing(sqlite3.connect(db/'sample.sqlite3')) as conn:
            conn.execute("CREATE TRIGGER simulate_failure BEFORE INSERT ON event BEGIN SELECT RAISE(ABORT, 'test only'); END")
            act('S02','register',503,code='CSE310')
            assert before==views()
            conn.execute('DROP TRIGGER simulate_failure')
        print('PASS P-13 Temporary event failure rolled back registration, seat and event')
        act('S02','register',code='CSE310')
        act('I02','submit',id='S02-CSE310',version=1,mark=79)
        before=views()
        assert {r['state'] for r in before[-1]['rows']}=={'Published','Submitted'}
    with service(db):
        assert views()==before
        print('PASS P-14 Published and pending records preserved across restart')
    maintenance('backup',db,backup)
    maintenance('restore',backup,restored)
    assert json.loads((restored/'recovery.json').read_text())['reconciled']
    with service(restored):
        assert views()==before
        print('PASS P-15 Restored views match across all five sample identities')
print('All 15 independently reconstructed sample checks passed.')
