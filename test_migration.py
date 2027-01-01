"""Rehearse upgrades from the 7.1 schema on an isolated, populated copy."""
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import secrets
import sqlite3
import app, operations, maintenance
from security import Accounts, Invalid, hash_password
from verify import message


def run(tmp):
    old, trial, restored = tmp/'old', tmp/'trial', tmp/'restored'
    old.mkdir()
    with closing(sqlite3.connect(old/'accounts.sqlite3')) as db, db:
        db.execute('CREATE TABLE account(id TEXT PRIMARY KEY,hash BLOB NOT NULL,attempts INTEGER DEFAULT 0,locked_until REAL DEFAULT 0)')
        db.executemany('INSERT INTO account(id,hash) VALUES(?,?)',
                       [(p,hash_password(secrets.token_bytes(16))) for p in app.ROLES])
    for name in app.FILES.values():
        with closing(app.open_db(old/name)) as db:
            db.executescript(app.DDL+operations.DDL)
            app.reset(db,'example')
            db.execute("INSERT INTO review VALUES(1,'Start of term','Checked','R01','Demo',?)",(operations.now(),))
    maintenance.backup(old,tmp/'original')
    maintenance.restore(tmp/'original',trial)
    app.init(trial)
    Accounts(trial,app.ROLES)
    app.init(trial)
    for filename in app.FILES.values():
        with closing(app.open_db(old/filename)) as a, closing(app.open_db(trial/filename)) as b:
            for table in ('event','meta','receipt','incident','activity','review'):
                assert a.execute('SELECT * FROM '+table).fetchall()==b.execute('SELECT * FROM '+table).fetchall()
            assert [tuple(r) for r in a.execute('SELECT * FROM enrolment')]==[tuple(r) for r in b.execute('SELECT * FROM enrolment')]
            assert not b.execute('PRAGMA foreign_key_check').fetchall()
    def view(folder,who,dataset='sample'):
        return app.process(folder,dict(actor=who,dataset=dataset,action='view'))
    def views(folder):
        return [view(folder,p,d) for p in app.ROLES for d in app.FILES]
    before=views(trial)
    assert view(trial,'S02')['rows'][0]['mark']==91
    assert len(view(trial,'R01')['events'])==11
    assert len(view(trial,'I01')['rows'])==3 and len(view(trial,'I02')['rows'])==1
    maintenance.backup(trial,tmp/'upgraded')
    maintenance.restore(tmp/'upgraded',restored)
    app.init(restored)
    assert before==views(restored)
    print('PASS Legacy restore, repeat migration and upgraded restore preserve both samples and five role views')
    with closing(app.open_db(restored/'sample.sqlite3')) as db:
        db.execute('UPDATE academic_term SET active=0')
        db.execute("INSERT INTO academic_term VALUES('T2','Second term',1)")
        db.execute("INSERT INTO section VALUES('T2-A','T2','A')")
        db.execute("INSERT INTO offering VALUES('T2-CSE210','CSE210','T2-A','I01',1)")
    assert not view(restored,'S01')['rows']
    def register():
        return app.process(restored,message(view(restored,'S01'),'register',code='CSE210',offering='T2-CSE210'))
    assert register()['rows'][0]['offering']=='T2-CSE210'
    try:
        register()
    except Invalid as e:
        assert e.status==409
    else:
        raise AssertionError('Duplicate was accepted')
    with closing(app.open_db(restored/'sample.sqlite3')) as db:
        assert db.execute("SELECT count(*) FROM enrolment WHERE student='S01' AND offering IN ('CSE210','T2-CSE210')").fetchone()[0]==2
    print('PASS Same course in a later term allowed and duplicate offering refused')


if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        run(Path(tmp))
