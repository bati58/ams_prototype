"""Local accounts for the AMS classroom application. Sessions never go on disk."""
from contextlib import closing
import directory
from directory import Invalid, check
import hashlib
import hmac
from pathlib import Path
import secrets
import sqlite3
import subprocess
import sys
from threading import RLock
import time


def dependency():
    """Use installed bcrypt, otherwise install an integrity-checked bundled wheel locally."""
    root = Path(__file__).resolve().parent
    runtime = root / ('.runtime-' + sys.implementation.cache_tag)
    sys.path.insert(0, str(runtime))
    try:
        import bcrypt
        return bcrypt
    except ImportError:
        pass
    for wheel in (root / 'vendor').glob('bcrypt-*.whl'):
        if hashlib.sha256(wheel.read_bytes()).hexdigest() not in {
            '611f0a17aa4a25a69362dcc299fda5c8a3d4f160e2abb3831041feb77393a14a',
            '64ee8434b0da054d830fa8e89e1c8bf30061d539044a39524ff7dec90481e5c2',
        }:
            raise RuntimeError('Unexpected dependency in vendor. Extract a clean release.')
    print('Preparing the local password library…', file=sys.stderr)
    try:
        subprocess.run([sys.executable, '-m', 'pip', '--isolated', 'install',
                        '--no-index', '--no-deps', '--no-cache-dir', '--only-binary=:all:',
                        '--find-links', str(root/'vendor'), '--target', str(runtime),
                        'bcrypt==5.0.0'], check=True, stdout=sys.stderr)
        import importlib
        importlib.invalidate_caches()
        import bcrypt
        return bcrypt
    except (ImportError, subprocess.CalledProcessError):
        raise SystemExit('Install Python 3.10+ with pip and run python -m pip install -r requirements.txt') from None


bcrypt = dependency()
IDLE = 30 * 60
LOCK = 15 * 60
INVALID = 'Sign-in failed. Check your details or try again later.'


def password(value):
    check(isinstance(value, str) and len(value.strip()) >= 8 and len(value.encode()) <= 72,
          400, 'Choose at least 8 characters and at most 72 UTF-8 bytes.')
    return value.encode()


def hash_password(raw):
    return bcrypt.hashpw(raw, bcrypt.gensalt(rounds=12))


class Accounts:
    def __init__(self, folder, people):
        self.file = folder / 'accounts.sqlite3'
        self.people = {key:directory.SEED['people'][key] for key in people}
        self.lock = RLock()
        self.sessions = {}
        self.links = {}
        self.dummy = hash_password(secrets.token_bytes(24))
        directory.migrate(self.file)

    def connect(self):
        db=sqlite3.connect(self.file,timeout=15)
        db.row_factory=sqlite3.Row
        return db

    def directory(self):
        with closing(self.connect()) as db:
            return {p['id']:dict(p) for p in db.execute('SELECT '+directory.FIELDS+' FROM account')}

    def setup(self, value, current=None):
        raw=password(value)
        with self.lock, closing(self.connect()) as db, db:
            upgrade=db.execute('SELECT 1 FROM account LIMIT 1').fetchone() is not None
            if upgrade:
                check(not db.execute("SELECT 1 FROM account WHERE role='Administrator'").fetchone(),
                      409,'Setup is already complete. Reload and sign in.')
                check(self.verify('R01',current),401,'Check the existing Registrar password or try again later.')
            db.execute('BEGIN IMMEDIATE')
            check(not db.execute("SELECT 1 FROM account WHERE role='Administrator'").fetchone(),
                  409,'Setup is already complete. Reload and sign in.')
            users=directory.EXTRA if upgrade else {**self.people,**directory.EXTRA}
            for actor,p in users.items():
                db.execute('INSERT INTO account(id,name,role,department,hash) VALUES(?,?,?,?,?)',
                           (actor,p['name'],p['role'],p['department'],hash_password(raw)))
                directory.audit(db,'R01' if upgrade else 'System',actor,'Provisioned',{'role':p['role']})

    def verify(self, actor, value):
        raw=value.encode() if isinstance(value,str) else b''
        if not 0<len(raw)<=72:
            raw=b''
        with self.lock, closing(self.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            row=db.execute('SELECT hash,attempts,locked_until FROM account WHERE id=? AND active=1',(actor,)).fetchone()
            now=time.time()
            if row and row[2]>now:
                return False
            matches=bcrypt.checkpw(raw,row[0] if row else self.dummy)
            if not row:
                directory.audit(db,'Unknown','Unknown','Sign-in refused')
                return False
            fails=0 if matches else row[1]+1
            deadline=now+LOCK if fails>=5 else 0
            db.execute('UPDATE account SET attempts=?,locked_until=? WHERE id=?',
                       (0 if deadline else fails,deadline,actor))
            if not matches:
                directory.audit(db,actor,actor,'Sign-in locked' if deadline else 'Sign-in refused')
            return matches

    def create(self, actor, value, previous):
        check(isinstance(actor,str),401,INVALID)
        with self.lock, closing(self.connect()) as db:
            login=actor.strip().upper()
            row=db.execute('SELECT id,revision FROM account WHERE id=? OR email=?',(login,login)).fetchone()
            who=row['id'] if row else ''
            check(self.verify(who,value) and row,401,INVALID)
            with db:
                directory.audit(db,who,who,'Signed in')
            self.sessions.pop(previous,None)
            self.prune()
            token=secrets.token_urlsafe(32)
            self.sessions[token]=[who,secrets.token_urlsafe(32),time.monotonic(),row['revision']]
            result=self.describe(token)
            check(result['actor'],401,INVALID)
            return token,result

    def prune(self):
        now=time.monotonic()
        for token,session in list(self.sessions.items()):
            if now-session[2]>=IDLE:
                del self.sessions[token]
        for key,link in list(self.links.items()):
            if now>=link[2]:
                del self.links[key]

    def describe(self, token):
        with self.lock, closing(self.connect()) as db:
            self.prune()
            ready=db.execute("SELECT 1 FROM account WHERE role='Administrator'").fetchone()
            if token in self.sessions:
                actor,csrf,last,rev=self.sessions[token]
                person=directory.profile(db,actor)
                if person and person['active'] and person['revision']==rev:
                    return dict(actor=actor,profile=person,csrf=csrf,upgrade=not ready,idleSeconds=max(0,IDLE-(time.monotonic()-last)))
                del self.sessions[token]
            return dict(setup=not ready,upgrade=not ready and bool(db.execute('SELECT 1 FROM account').fetchone()),actor=None)

    def require(self, token, csrf):
        with self.lock:
            current=self.describe(token)
            check(current['actor'],401,'Session expired. Sign in again.')
            check(hmac.compare_digest(current['csrf'],csrf),403,'Session changed. Reload to sign in.')
            self.sessions[token][2]=time.monotonic()
            return current['actor']

    def revoke(self,actor):
        for store in (self.sessions,self.links):
            for key,entry in list(store.items()):
                if entry[0]==actor:
                    del store[key]

    def admin(self, token, csrf, msg):
        with self.lock:
            actor=self.require(token,csrf)
            check(msg.get('actor',actor)==actor,403,'Your account cannot perform this action.')
            op,target=msg.get('action'),msg.get('id')
            with closing(self.connect()) as db, db:
                db.execute('BEGIN IMMEDIATE')
                result=directory.administer(db,actor,msg,lambda:hash_password(password(msg.get('password'))),
                                            directory.departments(self.file.parent))
                if op=='recovery':
                    revision=directory.profile(db,target)['revision']
            if op=='edit':
                self.revoke(target)
            if op=='recovery':
                for k,link in list(self.links.items()):
                    if link[0]==target:
                        del self.links[k]
                key=secrets.token_urlsafe(32)
                self.links[key]=(target,revision,time.monotonic()+900)
                result.update(resetToken=key,expiresIn=900)
            return result

    def set_password(self, actor, revision, raw, action):
        with closing(self.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            changed=db.execute("""UPDATE account SET hash=?,attempts=0,locked_until=0,revision=revision+1
                                  WHERE id=? AND revision=? AND active=1""",(hash_password(raw),actor,revision))
            check(changed.rowcount==1,409,'Account changed. Sign in again or request a new link.')
            directory.audit(db,actor,actor,action)
        self.revoke(actor)

    def recover(self,key,new):
        with self.lock:
            self.prune()
            check(isinstance(key,str) and key in self.links,400,'Link expired or already used. Ask the Administrator for a new link.')
            actor,revision,_=self.links[key]
            self.set_password(actor,revision,password(new),'Password reset')

    def change(self, token, csrf, old, new):
        with self.lock:
            actor=self.require(token,csrf)
            raw=password(new)
            check(new!=old,400,'Choose a different password.')
            check(self.verify(actor,old),400,'Check the current password or try again later.')
            self.set_password(actor,self.sessions[token][3],raw,'Password changed')

    def end(self, token, csrf):
        with self.lock:
            actor=self.require(token,csrf)
            with closing(self.connect()) as db,db:
                directory.audit(db,actor,actor,'Signed out')
            del self.sessions[token]
