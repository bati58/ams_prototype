"""Disposable Phase 14 checks. Requires the optional QA packages."""
from contextlib import closing,redirect_stderr
from datetime import datetime,timedelta,timezone
from http.client import HTTPSConnection
from io import StringIO
import json
from pathlib import Path
import secrets
import ssl
from tempfile import TemporaryDirectory
from threading import Thread
import time
from wsgiref.simple_server import make_server,WSGIRequestHandler

from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import ec
import yaml

import app, deployed, maintenance, notices, operations, supervision
from directory import Invalid
from verify import message


class Quiet(WSGIRequestHandler):
    def log_message(self,*args):
        pass


def tls_contexts(folder):
    key=ec.generate_private_key(ec.SECP256R1())
    now=datetime.now(timezone.utc)
    name=x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME,'localhost')])
    certificate=(x509.CertificateBuilder().issuer_name(name).subject_name(name)
                 .serial_number(x509.random_serial_number()).public_key(key.public_key())
                 .add_extension(x509.SubjectAlternativeName([x509.DNSName('localhost')]),critical=False)
                 .not_valid_before(now-timedelta(minutes=1)).not_valid_after(now+timedelta(hours=1))
                 .sign(key,hashes.SHA256()))
    cert_file,private_file=folder/'test.pem',folder/'test-key.pem'
    cert_file.write_bytes(certificate.public_bytes(serialization.Encoding.PEM))
    private_file.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,
                                              serialization.NoEncryption()))
    server=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    server.minimum_version=ssl.TLSVersion.TLSv1_2
    server.load_cert_chain(cert_file,private_file)
    client=ssl.create_default_context(cafile=str(cert_file))
    client.minimum_version=ssl.TLSVersion.TLSv1_2
    return server,client


def https(folder,records,health,password):
    server_ctx,client_ctx=tls_contexts(folder)
    with make_server('127.0.0.1',0,None,handler_class=Quiet) as server:
        host='localhost:'+str(server.server_port)
        service=deployed.Service(records,host,health.ready)
        server.set_app(service)
        server.base_environ['HTTPS']='on'
        server.socket=server_ctx.wrap_socket(server.socket,server_side=True)
        worker=Thread(target=server.serve_forever,daemon=True)
        worker.start()
        def call(path,body=None,status=200,**extra):
            headers={'Origin':'https://'+host,'X-AMS-Client':'portal','Content-Type':'application/json',**extra}
            with closing(HTTPSConnection('localhost',server.server_port,context=client_ctx,timeout=15)) as conn:
                conn.connect()
                assert conn.sock.version() in ('TLSv1.2','TLSv1.3')
                conn.request('POST' if body is not None else 'GET',path,
                             json.dumps(body) if body is not None else None,headers)
                reply=conn.getresponse()
                result=json.loads(reply.read())
                assert reply.status==status,(path,reply.status,status,result.get('error'))
                assert reply.getheader('Strict-Transport-Security')
                return result,reply.getheader('Set-Cookie')
        try:
            client_ctx.maximum_version=ssl.TLSVersion.TLSv1_2
            assert call('/healthz')[0]=={'ready':True}
            client_ctx.maximum_version=ssl.TLSVersion.MAXIMUM_SUPPORTED
            call('/session',status=400,Host='wrong.example')
            assert 'actors' not in call('/session')[0]
            call('/auth/setup',{},403)
            call('/auth/actor',{'id':'A01'},404)
            body=dict(id='admin@ams.example',password=password)
            call('/auth/login',body,403,Origin='http://'+host)
            auth,cookie=call('/auth/login',body)
            assert auth['actor']=='A01' and cookie.startswith('__Host-ams=')
            assert all(x in cookie for x in ('HttpOnly','Secure','SameSite=Strict','Path=/'))
            headers={'Cookie':cookie.split(';')[0]}
            call('/admin',dict(action='view'),403,**headers)
            headers['X-AMS-CSRF']=auth['csrf']
            assert len(call('/admin',dict(action='view'),**headers)[0]['accounts'])==1
            call('/api',dict(action='reset',dataset='sample'),403,**headers)
            call('/reports',dict(kind='performance'),403,**headers)
            call('/auth/logout',{},**headers)
            call('/admin',dict(action='view'),401,**headers)
        finally:
            server.shutdown()
            worker.join()
    print('PASS Local TLS, origin, cookie, session, deployment restrictions and private bootstrap')


def queue(folder):
    app.init(folder)
    def select(actor,**desk):
        return app.process(folder,dict(actor=actor,action='view',dataset='sample',desk=desk),
                           {**app.CONFIG['people'],**app.directory.EXTRA})
    state=app.process(folder,dict(actor='S01',action='view',dataset='sample'))
    assert 'cases' not in state and 'integrity' not in state
    fields=dict(severity='S1',title='Original',message='Update',release='14',test='TC',
                steps='Test',expected='Saved',observed='Delayed',environment='Local',evidence='Example')
    first=message(state,'desk.report',**fields)
    assert app.process(folder,first)['cases'][0]['id']==1
    with closing(app.open_db(folder/'sample.sqlite3')) as db,db:
        db.execute('BEGIN IMMEDIATE')
        for i in range(22):
            operations.report(db,'S01','Question '+str(i),'S4','A question',{})
            notices.send(db,app.CONFIG['people'],['S01'],'test/'+str(i),'Review','Example','For the test only')
        operations.report(db,'S02','Other','S2','Private',{})
        page=notices.inbox(db,'S01',app.CONFIG['people'],dict(offset=10))
        assert page['total']==22 and len(page['items'])==10 and page['newest']>page['items'][0]['id']
    assert app.process(folder,first)['cases'][0]['id']==1
    a,b=select('S01'),select('S01',offset=10)
    assert a['total']==23 and a['stats']['urgent']==1 and len(a['cases'])==10
    assert not {c['id'] for c in a['cases']}&{c['id'] for c in b['cases']}
    assert all('timeline' not in c for c in a['cases'])
    assert select('S01',query='original')['total']==1 and select('S01',query='Other')['total']==0
    assert not select('R01')['cases']
    assert len(select('A01',page='export')['cases'])==24
    assert select('A01',page='case',id=24)['cases'][0]['timeline'][0]['message']=='Private'
    for desk,expected in [(dict(page='case',id=24),403),(dict(page='reviews'),403),
                          (dict(offset=-1),400),(dict(limit=51),400)]:
        try:
            select('S01',**desk)
        except Invalid as exc:
            assert exc.status==expected
        else:
            raise AssertionError('Invalid or unauthorised support selection')
    print('PASS Paged queue, inbox, history, filtered search, export and original receipt replay')


def windows():
    config=dict(busy=[dict(start='2027-01-01T10:00+03:00',end='2027-01-01T10:05+03:00')],
                maintenance=[dict(start='2027-01-01T10:04+03:00',end='2027-01-01T10:05+03:00',approval='TEST')])
    log=[json.dumps(dict(time=f'2027-01-01T07:0{i}:00+00:00',ok=value))
         for i,value in [(0,True),(1,True),(1,False),(2,True),(4,True)]]
    result=supervision.availability(config,log)
    assert result==dict(minutes=4,available=2,failed=1,missing=1,percent=50,met=False)
    config['maintenance'][0].pop('approval')
    try:
        supervision.availability(config,log)
    except ValueError:
        pass
    else:
        raise AssertionError('Maintenance without an approval reference')
    print('PASS Availability windows, missing minutes, duplicate probes and approved exclusions')


def acceptance_forms():
    from tools import acceptance
    cases=acceptance.rows(acceptance.DOCS/'Acceptance-cases.csv')
    blank=acceptance.review(cases,[])
    assert blank['mustTotal']==22 and len(blank['pending'])==30 and not blank['caseTarget']
    assert blank['study']['meanSUS'] is None
    # Check the scoring formula using synthetic extremes only. Never write these to a study.
    records=[]
    for i in range(10):
        row=dict(Participant='fixture'+str(i),Minutes='10',Unaided='Yes',Completed='Yes')
        row.update({'Q'+str(k):'5' if k%2 else '1' for k in range(1,11)})
        records.append(row)
    result=acceptance.usability(records)
    assert result['meanSUS']==100 and result['unaidedWithinTenMinutes']==10
    try:
        acceptance.usability(records+[records[0]])
    except ValueError:
        pass
    else:
        raise AssertionError('A duplicate observation was counted')
    print('PASS Pending decision register, synthetic scoring and duplicate checks')


def run(base):
    acceptance_forms()
    path=Path(__file__).parent/'deploy'
    spec=yaml.safe_load((path/'compose.yaml').read_text(encoding='utf-8'))
    assert 'ports' not in spec['services']['app'] and spec['networks']['backend']['internal']
    assert spec['services']['gateway']['ports']==['443:443']
    assert 'protocols tls1.2 tls1.3' in (path/'Caddyfile').read_text(encoding='utf-8')
    windows()
    queue(base/'queue')
    actor=base/'actors'
    app.ActorAccounts(actor)
    app.init(actor)
    try:
        deployed.Service(actor,'ams.example',lambda:True)
    except RuntimeError as exc:
        assert 'classroom' in str(exc)
    else:
        raise AssertionError('Classroom database was accepted')
    records=base/'private'
    password=secrets.token_urlsafe(20)
    deployed.bootstrap(records,'admin@ams.example',password)
    with closing(app.open_db(records/'sample.sqlite3')) as db:
        operations.report(db,'A01','Fictional case','S1','Private text',{})
    health=supervision.Supervisor(records,base/'backups')
    assert not health.ready()
    events=StringIO()
    with redirect_stderr(events):
        health.tick()
        health.tick()
    assert health.ready() and events.getvalue().count('escalation')==1
    assert 'Private text' not in events.getvalue() and 'A01' not in events.getvalue()
    https(base,records,health,password)
    health.latest-=timedelta(hours=25)
    assert not health.ready()
    health.tick()
    bundles=sorted(health.root.glob('ams-*'))
    assert health.ready() and len(bundles)==2
    started=time.monotonic()
    result=maintenance.restore(bundles[-1],base/'clean')
    restored=deployed.Service(base/'clean','ams.example',lambda:True)
    assert restored.accounts.create('A01',password,'')[1]['actor']=='A01'
    elapsed=time.monotonic()-started
    age=(datetime.now(timezone.utc)-supervision.stamp(result['backup'])).total_seconds()
    assert result['reconciled'] and elapsed<=14400 and 0<=age<=86400
    missing=health.bundle
    health.bundle=base/'missing-test-device'
    try:
        health.tick()
    except RuntimeError:
        health.bundle=missing
    else:
        raise AssertionError('Missing backup device went undetected')
    print(f'PASS Scheduled backup, escalation, clean restore and authentication in {elapsed:.2f}s, snapshot age {age:.2f}s')


if __name__=='__main__':
    with TemporaryDirectory() as temp:
        run(Path(temp))
