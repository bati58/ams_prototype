"""ASTU AMS • local authenticated Phase 15 sample. Fictional data only."""
from contextlib import closing
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from http.cookies import SimpleCookie, CookieError
from security import Accounts, Invalid, check
from actors import ActorAccounts
from tools.bundle import favicon, render
import catalogue, directory, operations, registry, registration, assessment, notices, reporting
import threading
import webbrowser
import argparse, hashlib, json, re, sqlite3, uuid

ROOT = Path(__file__).resolve().parent
CONFIG = catalogue.SEED
ROLES = {k:v['role'] for k,v in CONFIG['people'].items()}
FILES = {'sample':'sample.sqlite3', 'example':'worked.sqlite3'}

DDL = """
CREATE TABLE IF NOT EXISTS meta (series TEXT NOT NULL, revision TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS enrolment (
 id TEXT PRIMARY KEY, student TEXT NOT NULL, code TEXT NOT NULL,
 state TEXT NOT NULL CHECK(state IN ('Registered','Submitted','Returned','Published')),
 version INTEGER NOT NULL CHECK(version>0), mark INTEGER CHECK(mark BETWEEN 0 AND 100),
 reason TEXT NOT NULL, UNIQUE(student,code),
 CHECK((mark IS NULL AND state='Registered') OR (mark IS NOT NULL AND state!='Registered')));
CREATE TABLE IF NOT EXISTS event (
 seq INTEGER PRIMARY KEY, id TEXT REFERENCES enrolment(id), actor TEXT NOT NULL,
 state TEXT NOT NULL, version INTEGER NOT NULL, reason TEXT NOT NULL, time TEXT NOT NULL,
 UNIQUE(id,version));
CREATE TABLE IF NOT EXISTS receipt (request TEXT PRIMARY KEY, body TEXT NOT NULL);
"""


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec='milliseconds')


def uid():
    return uuid.uuid4().hex


def encode(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, allow_nan=False)


def rows(db, sql, args=()):
    return [dict(x) for x in db.execute(sql, args)]


def open_db(file):
    db = sqlite3.connect(file, timeout=10, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    return db


def reset(db, which):
    version=db.execute('PRAGMA user_version').fetchone()[0]
    if version>=5:
        db.execute('DELETE FROM notice')
    if version>=4:
        assessment.reset(db)
    if version>=3:
        registration.reset(db)
    if version>=2:
        db.execute('DELETE FROM import_result')
        db.execute("UPDATE academic_term SET active=0 WHERE active=1")
        db.execute("UPDATE academic_term SET active=1 WHERE id='T1'")
    for name in ('event','enrolment','receipt','meta'):
        db.execute('DELETE FROM ' + name)
    db.execute('INSERT INTO meta VALUES(?,?)', (uid(), uid()))
    data = CONFIG['example'] if which == 'example' else CONFIG['empty']
    db.executemany('INSERT INTO enrolment VALUES(:id,:student,:code,:state,:version,:mark,:reason)', data['rows'])
    db.executemany('INSERT INTO event VALUES(:seq,:id,:actor,:state,:version,:reason,:time)', data['events'])
    operations.reset(db, which)


def init(directory):
    directory.mkdir(parents=True, exist_ok=True)
    for dataset, filename in FILES.items():
        file = directory / filename
        fresh = not file.exists()
        with closing(open_db(file)) as db:
            if not fresh and not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='meta'").fetchone():
                raise RuntimeError('Use an empty data directory or a compatible database copy')
            db.executescript(DDL)
            db.executescript(operations.DDL)
            catalogue.migrate(db)
            registry.migrate(db)
            registration.migrate(db)
            assessment.migrate(db)
            notices.migrate(db)
            db.execute('BEGIN IMMEDIATE')
            if not db.execute('SELECT 1 FROM meta').fetchone():
                reset(db, dataset)
            db.commit()


def view(db, actor, dataset, people, request=None):
    role = people[actor]['role']
    dept = people[actor]['department']
    catalog = catalogue.offerings(db,actor,role,dept)
    for item in catalog:
        tutor=people.get(item['instructor'],{})
        if tutor.get('role')!='Instructor' or not tutor.get('active',True) or tutor.get('department')!=item['department']:
            item['instructor']=None
    reg = role == 'Registrar'
    source = """ FROM enrolment e JOIN offering o ON e.offering=o.id JOIN course c ON c.code=o.code
               JOIN section s ON o.section=s.id JOIN academic_term t ON t.id=s.term WHERE t.active=1 AND e.id NOT IN (SELECT id FROM withdrawn)"""
    if role == 'Student':
        data = rows(db, """SELECT e.id,e.student,o.code,e.offering,
             CASE state WHEN 'Published' THEN 'Published' ELSE 'Registered' END AS state,
             CASE state WHEN 'Published' THEN mark ELSE NULL END AS mark""" +
             source+' AND e.student=? ORDER BY e.rowid', (actor,))
    else:
        data = rows(db, 'SELECT e.*,o.code'+source+('' if reg else ' AND o.instructor=? AND c.department=?')+
                    ' ORDER BY e.rowid', () if reg else (actor,dept))
    series, version = db.execute('SELECT * FROM meta').fetchone()
    result = dict(actor=actor, dataset=dataset, series=series, version=version, rows=data,
                  offerings=catalog, events=rows(db, 'SELECT * FROM event WHERE id IN (SELECT e.id'+source+') ORDER BY seq DESC') if reg else [])
    result['currentTerm']=registry.one(db,'SELECT name,id FROM academic_term WHERE active=1')
    if dataset=='sample':
        result['schedule']=registration.snapshot(db,actor,people,catalog)
        if role in ('Student','Registrar'):
            result['registry']=registry.snapshot(db,actor,people,request)
        assessment.enrich(db,result,role)
        result['unread']=notices.unread(db,actor,people[actor])
        if role=='Student' and result['schedule']['policy']['deadline']:
            allowed={r['id']:r['version'] for r in db.execute(
                "SELECT id,version FROM active_enrolment WHERE student=? AND state='Registered'",(actor,))}
            for row in data:
                if row['id'] in allowed:
                    row['dropVersion']=allowed[row['id']]
    if reg:
        by_id={r['id']:r['offering'] for r in data}
        for event in result['events']:
            event['offering']=by_id[event['id']]
    visible={actor}|{c['instructor'] for c in catalog}|{r['student'] for r in data}|{e['actor'] for e in result['events']}
    result['people']={key:dict(name=people[key]['name'],role=people[key]['role']) for key in visible if key in people}
    for record in db.execute('SELECT id,name FROM student_record'):
        if record['id'] in result['people'] and people[record['id']]['role']=='Student':
            result['people'][record['id']]['name']=record['name']
    return result


def academic(db, who, action, d, person):
    state = {'submit':'Submitted', 'return':'Returned', 'publish':'Published'}
    check(action in state, 400, 'Unknown academic operation')
    role = {'submit':'Instructor'}.get(action, 'Registrar')
    check(person['role'] == role, 403, 'Action outside your role.')
    reason = ''
    rid = d.get('id')
    check(isinstance(rid, str), 400, 'Choose a record.')
    r = db.execute("""SELECT e.*,o.instructor,c.department FROM active_enrolment e JOIN offering o ON o.id=e.offering
                    JOIN course c ON c.code=o.code
                    JOIN section s ON s.id=o.section JOIN academic_term t ON t.id=s.term
                    WHERE e.id=? AND t.active=1""", (rid,)).fetchone()
    check(r is not None, 409, 'Record is unavailable. Refresh the list.')
    if action == 'submit':
        check(r['instructor'] == who and r['department']==person['department'], 403, 'Class outside your assignment.')
    check(type(d.get('version')) is int and d['version'] == r['version'], 409,
          'Your copy is out of date. The record is v' + str(r['version']) + '.')
    check(r['state'] != 'Published', 409, 'Published results are locked.')
    version, mark = r['version'] + 1, r['mark']
    if action == 'submit':
        check(r['state'] in ('Registered','Returned'), 409, 'This record cannot be edited.')
        raw = str(d.get('mark','')).strip()
        check(re.fullmatch(r'[0-9]{1,3}', raw) and int(raw) <= 100, 400, 'Use a whole number from 0 to 100.')
        mark = int(raw)
    else:
        check(r['state'] == 'Submitted', 409, 'Review requires a submitted mark.')
        if action == 'return':
            reason = d.get('reason')
            check(isinstance(reason,str) and reason.strip() and
                  len(reason.strip().encode('utf-16-le')) // 2 <= CONFIG['limit'],
                  400, 'Enter a correction reason of 1 to 300 characters.')
            reason = reason.strip()
    db.execute('UPDATE enrolment SET state=?,version=?,mark=?,reason=? WHERE id=?',
               (state[action],version,mark,reason,rid))
    db.execute('INSERT INTO event(id,actor,state,version,reason,time) VALUES(?,?,?,?,?,?)',
               (rid,who,state[action],version,reason,stamp()))


def process(folder, msg, people=None):
    check(isinstance(msg,dict), 400, 'Invalid message')
    actor, dataset, op = (msg.get(k) for k in ('actor','dataset','action'))
    if people is None:
        people=CONFIG['people']
    check(isinstance(actor,str) and actor in people and people[actor].get('active',True),403,'Inactive or missing account.')
    role=people[actor]['role']
    check(isinstance(dataset,str) and dataset in FILES and isinstance(op,str), 400, 'Select a sample and action.')
    support=(op=='view' and isinstance(msg.get('desk'),dict)) or op.startswith('desk.')
    check(role in ('Student','Instructor','Registrar') or
          support and role in (directory.HEAD,directory.ADMIN),403,'Academic portal access required.')
    manager=role==directory.ADMIN
    with closing(open_db(folder / FILES[dataset])) as db:
        db.execute('BEGIN' if op == 'view' else 'BEGIN IMMEDIATE')
        try:
            desk=msg.get('desk')
            case_id=None
            if op != 'view':
                rid, d = msg.get('requestId'), msg.get('data')
                check(isinstance(d,dict) and isinstance(rid,str) and re.fullmatch(r'[a-zA-Z0-9_-]{8,80}',rid),
                      400, 'Request ID and data required.')
                body = hashlib.sha256(encode(msg).encode()).hexdigest()
                prior = db.execute('SELECT body FROM receipt WHERE request=?', (rid,)).fetchone()
                if prior:
                    check(prior[0] == body, 409, 'Request identifier already used.')
                else:
                    series, revision = db.execute('SELECT * FROM meta').fetchone()
                    # A reset can reuse both IDs and row versions. Within a series,
                    # academic() and operations.update() check the specific record.
                    check(d.get('series') == series, 409, 'This sample was reset. Refresh the records.')
                    if op == 'reset':
                        check(role == 'Registrar', 403, 'Only the Registrar can reset a sample.')
                        check(msg.get('version') == revision, 409, 'The sample changed. Review it before resetting.')
                        reset(db,dataset)
                    elif op=='register':
                        registration.change(db,actor,people,op,d)
                    elif op.startswith('registry.'):
                        check(dataset=='sample',403,'Use My sample to manage academic records.')
                        registry.update(db,actor,op[9:],d,people,rid)
                        if op in ('registry.term','registry.activate','registry.policy'):
                            notices.deadlines(db,people)
                    elif op.startswith('desk.'):
                        case_id=operations.update(db,actor,op[5:],d,check,manager)
                        if dataset=='sample' and op!='desk.review':
                            notices.support(db,people,actor,case_id or d['id'])
                    elif dataset=='sample':
                        assessment.update(db,actor,people[actor],op,d)
                        if op in ('submit','amend','return','publish'):
                            notices.result(db,people,assessment.record(db,d['id']),op)
                    else:
                        academic(db,actor,op,d,people[actor])
                    db.execute('UPDATE meta SET revision=?', (uid(),))
                    db.execute('INSERT INTO receipt VALUES(?,?)', (rid,body))
                    if case_id:
                        db.execute('INSERT INTO case_receipt VALUES(?,?)',(rid,case_id))
                if op.startswith('desk.'):
                    if op in ('desk.report','desk.create'):
                        saved=db.execute('SELECT incident FROM case_receipt WHERE request=?',(rid,)).fetchone()
                        check(saved,409,'Check the case queue for this older report.')
                        case_id=saved[0]
                    desk={'page':'reviews'} if op=='desk.review' else {'page':'case','id':case_id or d.get('id')}
                else:
                    desk=None
            if desk is None:
                output=view(db,actor,dataset,people,msg.get('requestId') if op=='registry.import' else None)
            else:
                series,revision=db.execute('SELECT * FROM meta').fetchone()
                check(msg.get('series',series)==series,409,'The sample changed. Reopen Help & support.')
                output=dict(actor=actor,dataset=dataset,series=series,version=revision,
                            **operations.page(db,actor,manager,desk,check))
            db.commit()
            return output
        except Exception:
            db.rollback()
            raise


class Routes:
    """Shared request handling for the classroom server and private WSGI deployment."""
    origin=None

    def reply(self, code, data, typ='application/json; charset=utf-8', cookie=None, filename=None):
        if not isinstance(data, bytes):
            data = encode(data).encode()
        self.send_response(code)
        self.send_header('Content-Type', typ)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Frame-Options', 'DENY')
        if filename:
            self.send_header('Content-Disposition','attachment; filename="'+filename+'"')
        if cookie is not None:
            value = self.server.cookie_name + '=' + cookie + '; Path=/; HttpOnly; SameSite=Strict'
            if self.origin:
                value+='; Secure'
            self.send_header('Set-Cookie', value if cookie else value+'; Max-Age=0')
        try:
            self.end_headers()
            self.wfile.write(data)
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            # A tab can close during a session check or after a committed write.
            self.close_connection = True

    def host_ok(self):
        if self.origin:
            return self.headers.get('Host')==urlsplit(self.origin).netloc
        return self.headers.get('Host') in ('127.0.0.1:' + str(self.server.server_port),
                                            'localhost:' + str(self.server.server_port))

    def token(self):
        jar = SimpleCookie()
        try:
            jar.load(self.headers.get('Cookie',''))
        except CookieError:
            return ''
        key = self.server.cookie_name
        return jar[key].value if key in jar else ''

    def do_GET(self):
        path = urlsplit(self.path).path
        if not self.host_ok():
            return self.reply(400, {'error':'Invalid host.'})
        if path=='/healthz' and self.origin:
            ready=self.server.ready()
            return self.reply(200 if ready else 503,dict(ready=ready))
        if path == '/session':
            accounts=self.server.accounts
            session=accounts.describe(self.token())
            if isinstance(accounts,ActorAccounts):
                session['actors']=accounts.choices()
            return self.reply(200,session)
        if path == '/demo/':
            self.send_response(302)
            self.send_header('Location','/')
            self.end_headers()
            return
        if path in ('/', '/index.html', '/support.html'):
            return self.reply(200,self.server.home,'text/html; charset=utf-8')
        if path in ('/favicon.ico', '/assets/favicon.svg'):
            return self.reply(200,favicon(),'image/svg+xml')
        if path=='/assets/astu-emblem.png':
            return self.reply(200,(ROOT/'assets/astu-emblem.png').read_bytes(),'image/png')
        self.reply(404, {'error':'Resource unavailable'})

    def do_POST(self):
        try:
            check(self.host_ok(), 400, 'Invalid host.')
            origins=(self.origin,) if self.origin else (None,'http://'+self.headers['Host'])
            check(self.headers.get('Origin') in origins,403,'Invalid origin.')
            check(self.headers.get('X-AMS-Client') == 'portal',403,'Use the portal.')
            check(self.headers.get_content_type() == 'application/json',415,'Expected JSON.')
            n = int(self.headers.get('Content-Length','0'))
            check(0 < n <= 65536,400,'Check message length.')
            msg = json.loads(self.rfile.read(n))
            check(isinstance(msg,dict),400,'Invalid message.')
            token = self.token()
            csrf = self.headers.get('X-AMS-CSRF','')
            accounts = self.server.accounts
            if self.path == '/auth/actor':
                check(isinstance(accounts,ActorAccounts),404,'Actor login is unavailable.')
                sid,user=accounts.choose(msg.get('id'),token)
                return self.reply(200,user,cookie=sid)
            if self.path == '/auth/setup':
                check(not self.origin,403,'Use the private console to initialise accounts.')
                check(not isinstance(accounts,ActorAccounts),409,'Actor accounts are already configured.')
                accounts.setup(msg.get('password'),msg.get('current'))
                return self.reply(200,dict(setup=False))
            if self.path == '/auth/recover':
                accounts.recover(msg.get('token'),msg.get('password'))
                return self.reply(200,dict(done=True))
            if self.path == '/auth/login':
                sid, user = accounts.create(msg.get('id'),msg.get('password'),token)
                return self.reply(200,user,cookie=sid)
            if self.path == '/auth/logout':
                accounts.end(token,csrf)
                return self.reply(200,dict(done=True),cookie='')
            if self.path == '/auth/password':
                accounts.change(token,csrf,msg.get('old'),msg.get('password'))
                return self.reply(200,dict(done=True),cookie='')
            if self.path == '/auth/active':
                return self.reply(200,{'actor':accounts.require(token,csrf)})
            if self.path=='/admin':
                return self.reply(200,accounts.admin(token,csrf,msg))
            if self.origin:
                check(msg.get('action')!='reset',403,'Sample reset is disabled on this service.')
            with accounts.lock:
                actor=accounts.require(token,csrf)
                check(msg.get('actor',actor)==actor,403,'Your account cannot perform this action.')
                if self.path=='/api' and msg.get('action')=='view' and isinstance(msg.get('desk'),dict):
                    with closing(accounts.connect()) as db:
                        people={actor:directory.profile(db,actor)}
                else:
                    people=accounts.directory()
            if self.path in ('/reports','/inbox'):
                check(msg.get('dataset','sample')=='sample',403,'Use My sample.')
                with closing(open_db(self.server.folder/FILES['sample'])) as db,db:
                    if self.path=='/inbox':
                        db.execute('BEGIN' if msg.get('action')=='count' else 'BEGIN IMMEDIATE')
                        data=notices.inbox(db,actor,people,msg)
                    else:
                        db.execute('BEGIN')
                        data=reporting.snapshot(db,actor,people,msg)
                if isinstance(data,bytes):
                    return self.reply(200,data,'message/rfc822',filename='AMS-notice.eml')
                if self.path=='/reports' and msg.get('format','view')!='view':
                    blob,mime,name=reporting.export(data,msg['format'])
                    return self.reply(200,blob,mime,filename=name)
                return self.reply(200,data)
            if self.path=='/department':
                if msg.get('action')=='result':
                    assessment.department_decision(self.server.folder,actor,people,msg)
                    msg={'action':'view'}
                elif msg.get('action')=='decide':
                    registration.decide(self.server.folder,actor,people,msg)
                    msg={'action':'view'}
                return self.reply(200,directory.department_view(self.server.folder,actor,people,msg))
            check(self.path=='/api',404,'Resource unavailable')
            msg['actor'] = actor
            self.reply(200, process(self.server.folder,msg,people))
        except Invalid as exc:
            self.reply(exc.status, {'error':str(exc)})
        except (ValueError,UnicodeError,RecursionError,OverflowError):
            self.reply(400, {'error':'Check the submitted values.'})
        except sqlite3.Error:
            self.reply(503, {'error':'Database unavailable. Refresh before retrying.'})

    def log_message(self, *args):
        pass


class Handler(Routes,BaseHTTPRequestHandler):
    pass


def main():
    p = argparse.ArgumentParser(description='Start AMS on this computer.')
    p.add_argument('--port',type=int,default=8080)
    storage=p.add_mutually_exclusive_group()
    storage.add_argument('--data-dir',type=Path,help='Open a password-protected account directory')
    storage.add_argument('--actors-dir',type=Path,default=ROOT/'actor-data',help='Open the five-actor classroom workspace')
    p.add_argument('--auto-port', action='store_true', help='Use a free port if the preferred port is busy')
    p.add_argument('--open', action='store_true', help='Open the portal in your browser')
    args = p.parse_args()
    folder=args.data_dir or args.actors_dir
    if args.data_dir:
        init(folder)
        accounts=Accounts(folder,ROLES)
    else:
        accounts=ActorAccounts(folder)
        init(folder)
    try:
        server = ThreadingHTTPServer(('127.0.0.1',args.port), Handler)
    except OSError:
        if not args.auto_port:
            raise
        server = ThreadingHTTPServer(('127.0.0.1',0), Handler)
    with server:
        server.folder = folder
        server.home = render(offline=False).encode()
        server.accounts = accounts
        server.cookie_name = 'ams_session_' + str(server.server_port)
        address = 'http://127.0.0.1:' + str(server.server_port)
        print(address,flush=True)
        if args.open:
            threading.Timer(0.35,webbrowser.open,args=(address,)).start()
        stop=threading.Event()
        delivery=threading.Thread(target=notices.worker,args=(stop,folder,accounts),daemon=True)
        delivery.start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            stop.set()
            delivery.join(timeout=12)


if __name__ == '__main__':
    main()
