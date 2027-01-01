"""Five fictional sign-ins for the local classroom workspace only."""
from contextlib import closing
import hmac
import secrets
import sqlite3

import directory
from security import Accounts, Invalid, hash_password

# Only these original identities can be selected on the public sign-in page.
PROFILES = {**directory.SEED['people'], **directory.EXTRA}
ACTORS = {
    code: dict(id=code, name=PROFILES[code]['name'], role=PROFILES[code]['role'],
               department=PROFILES[code]['department'], email=alias+'@ams.example')
    for code, alias in [('S01','student'),('I01','instructor'),('R01','registrar'),
                        ('A01','admin'),('H01','head')]
}


class ActorAccounts(Accounts):
    """Never enable one-click login on an existing private account database."""

    def __init__(self, folder):
        folder.mkdir(parents=True, exist_ok=True)
        file=folder/'accounts.sqlite3'
        if file.exists():
            with closing(sqlite3.connect(file.resolve().as_uri()+'?mode=ro',uri=True)) as db:
                if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='actor_workspace'").fetchone():
                    raise RuntimeError('Choose an empty actor folder. Existing accounts require --data-dir.')
        elif any(folder.iterdir()):
            raise RuntimeError('Choose an empty folder for the five actor accounts.')
        super().__init__(folder, [])
        with closing(self.connect()) as db, db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('CREATE TABLE IF NOT EXISTS actor_workspace (seed BLOB NOT NULL)')
            row=db.execute('SELECT seed FROM actor_workspace').fetchone()
            if row:
                self._seed=row[0]
                return
            if db.execute('SELECT 1 FROM account LIMIT 1').fetchone():
                raise RuntimeError('Existing accounts require --data-dir.')
            self._seed=secrets.token_bytes(32)
            db.execute('INSERT INTO actor_workspace VALUES(?)',(self._seed,))
            for code,person in ACTORS.items():
                digest=hash_password(self._password(code).encode())
                db.execute("""INSERT INTO account(id,name,email,role,department,hash)
                          VALUES(:id,:name,:email,:role,:department,:hash)""",dict(person,hash=digest))
                directory.audit(db,'System',code,'Provisioned',{'role':person['role']})

    def _password(self, code):
        # Credentials are unique to this installation and never sent to the browser.
        return hmac.digest(self._seed,code.encode(),'sha256').hex()

    def choices(self):
        return [{k:p[k] for k in ('id','role','name')} for p in ACTORS.values()]

    def choose(self, code, previous):
        if not isinstance(code,str) or code not in ACTORS:
            raise Invalid(403,'Choose a listed actor account.')
        p=ACTORS[code]
        with self.lock, closing(self.connect()) as db:
            current=directory.profile(db,code)
            if not current or current['email']!=p['email'] or current['role']!=p['role']:
                raise Invalid(403,'This account has changed. Sign in with its assigned email and password.')
            return self.create(p['email'],self._password(code),previous)
