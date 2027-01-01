"""Server-side account directory, role assignments and the account activity log."""
from contextlib import closing
from datetime import datetime, timezone
import json
import re
import sqlite3

from catalogue import SEED

ADMIN = 'Administrator'
HEAD = 'Head of Department'
ROLES = ('Student','Instructor','Registrar',HEAD,ADMIN)
EXTRA = {
    'A01': dict(name='Rahel Kebede',role=ADMIN,department=None),
    'H01': dict(name='Abel Girma',role=HEAD,department='CSE'),
    'H02': dict(name='Selam Ahmed',role=HEAD,department='IT'),
}
FIELDS = 'id, name, email, role, department, active, revision'


class Invalid(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def check(ok, status, message):
    if not ok:
        raise Invalid(status, message)


def audit(db, actor, target, action, details=None):
    db.execute('INSERT INTO account_event(actor,target,action,details,time) VALUES(?,?,?,?,?)',
               (actor,target,action,json.dumps(details or {}),datetime.now(timezone.utc).isoformat(timespec='seconds')))


def migrate(file):
    with closing(sqlite3.connect(file)) as db, db:
        db.execute('BEGIN IMMEDIATE')
        version = db.execute('PRAGMA user_version').fetchone()[0]
        if version == 1:
            return
        if version:
            raise RuntimeError('Unsupported accounts schema')
        db.execute("""CREATE TABLE IF NOT EXISTS account (
            id TEXT PRIMARY KEY, hash BLOB NOT NULL,
            attempts INTEGER NOT NULL DEFAULT 0, locked_until REAL NOT NULL DEFAULT 0)""")
        for column in ('name TEXT','email TEXT COLLATE NOCASE','role TEXT','department TEXT',
                       'active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1))',
                       'revision INTEGER NOT NULL DEFAULT 1'):
            db.execute('ALTER TABLE account ADD COLUMN '+column)
        db.execute('CREATE UNIQUE INDEX account_email ON account(email)')
        db.execute("""CREATE TABLE account_event(seq INTEGER PRIMARY KEY, actor TEXT NOT NULL,
            target TEXT NOT NULL, action TEXT NOT NULL, details TEXT NOT NULL, time TEXT NOT NULL)""")
        for (actor,) in db.execute('SELECT id FROM account').fetchall():
            p = SEED['people'][actor]
            db.execute('UPDATE account SET name=?,role=?,department=? WHERE id=?',
                       (p['name'],p['role'],p['department'],actor))
            audit(db,'System',actor,'Migrated')
        db.execute('PRAGMA user_version=1')


def profile(db, who):
    row=db.execute('SELECT '+FIELDS+' FROM account WHERE id=?',(who,)).fetchone()
    return dict(row) if row else None


def departments(folder):
    file=folder/'sample.sqlite3'
    if not file.exists():
        return SEED['departments']
    with closing(sqlite3.connect(file.resolve().as_uri()+'?mode=ro',uri=True)) as db:
        return dict(db.execute('SELECT id,name FROM department ORDER BY id'))


def fields(data, available):
    name,role,dept,email=(data.get(k) for k in ('name','role','department','email'))
    check(isinstance(name,str) and 1<=len(name.strip())<=80 and
          all(c.isalpha() or c in " .'-" for c in name) and any(c.isalpha() for c in name),
          400,'Enter a name of up to 80 letters, spaces, hyphens, dots or apostrophes.')
    check(role in ROLES,400,'Choose a role.')
    if role in (HEAD,'Instructor','Student'):
        check(isinstance(dept,str) and dept in available,400,'Choose a department.')
    else:
        dept=None
    if email not in (None,''):
        check(isinstance(email,str) and len(email)<=160 and re.fullmatch(
            r"[a-zA-Z0-9._+'-]+@[a-zA-Z0-9.-]+[.][A-Za-z]{2,}",email),400,'Check the email address.')
        email=email.lower()
    else:
        email=None
    return dict(name=name.strip(),role=role,department=dept,email=email)


def administer(db, actor, msg, initial_hash, available):
    """Validate and change one account in the transaction that records its audit entry."""
    admin=profile(db,actor)
    check(admin and admin['active'] and admin['role']==ADMIN,403,'Administrator access required.')
    action=msg.get('action')
    check(action in ('view','create','edit','recovery'),400,'Unknown account operation.')
    target=msg.get('id')
    if action!='view':
        check(isinstance(target,str) and re.fullmatch('[A-Z][A-Z0-9]{2,19}',target),
              400,'Use 3–20 letters and digits, starting with a letter.')
        old=profile(db,target)
        if action=='create':
            check(not old,409,'This account ID is already in use.')
        else:
            check(old,404,'Account unavailable.')
            check(type(msg.get('revision')) is int and old['revision']==msg['revision'],
                  409,'The account changed. Refresh and review it.')
        if action in ('create','edit'):
            values=fields(msg,available)
            if values['email']:
                check(not db.execute('SELECT 1 FROM account WHERE email=? AND id<>?',
                                     (values['email'],target)).fetchone(),409,'Email already assigned.')
            if action=='create':
                check(values['email'],400,'Enter an email address for sign-in.')
                db.execute("""INSERT INTO account(id,name,email,role,department,hash)
                           VALUES(:id,:name,:email,:role,:department,:hash)""",dict(values,id=target,hash=initial_hash()))
                audit(db,actor,target,'Created',values)
            else:
                active=msg.get('active')
                check(type(active) is bool,400,'Choose an account status.')
                check(target!=actor or (active and values['role']==ADMIN),409,
                      'You cannot deactivate your account or remove your own Administrator role.')
                values['active']=int(active)
                changes={k:[old[k],v] for k,v in values.items() if old[k]!=v}
                check(changes,400,'No changes to save.')
                db.execute("""UPDATE account SET name=:name,email=:email,role=:role,department=:department,
                           active=:active,revision=revision+1 WHERE id=:id""",dict(values,id=target))
                event=('Activated' if active else 'Deactivated') if 'active' in changes else 'Updated'
                audit(db,actor,target,event,changes)
        else:
            check(old['active'],409,'Activate this account before issuing a link.')
            audit(db,actor,target,'Recovery issued')
    return dict(accounts=[dict(r) for r in db.execute('SELECT '+FIELDS+' FROM account ORDER BY id')],
                events=[{**dict(r),'details':json.loads(r['details'])} for r in
                        db.execute('SELECT * FROM account_event ORDER BY seq DESC LIMIT 100')],
                roles=ROLES,departments=available)


def department_view(folder, actor, people, msg):
    who=people[actor]
    check(who['role']==HEAD,403,'Department access required.')
    dept=who['department']
    available=departments(folder)
    check(dept in available and msg.get('department',dept)==dept,403,'Outside your department.')
    action=msg.get('action')
    check(action in ('view','staff','offering'),400,'Choose a department view.')
    staff=[dict(id=k,name=p['name'],active=p['active']) for k,p in people.items()
           if p['role']=='Instructor' and p['department']==dept]
    with closing(sqlite3.connect((folder/'sample.sqlite3').resolve().as_uri()+'?mode=ro',uri=True)) as db:
        db.row_factory=sqlite3.Row
        import registration, assessment, notices
        db.execute('BEGIN')
        series=db.execute('SELECT series FROM meta').fetchone()[0]
        unread=notices.unread(db,actor,who)
        results=assessment.department_queue(db,dept,people)
        requests=registration.plans(db,registration.current(db),department=dept)
        for item in requests:
            item['name']=people.get(item['student'],{}).get('name',item['student'])
        courses=[dict(r) for r in db.execute("""SELECT o.id,o.code,c.title,o.capacity,o.instructor,
              t.name AS term,s.name AS section,count(e.student)-count(e.plan) AS enrolled,count(e.plan) AS pending FROM offering o
              JOIN course c ON o.code=c.code JOIN section s ON s.id=o.section
              JOIN academic_term t ON t.id=s.term LEFT JOIN places e ON e.offering=o.id
              WHERE c.department=? AND t.active=1 AND NOT EXISTS(SELECT 1 FROM draft_offering WHERE id=o.id) GROUP BY o.id ORDER BY o.code""",(dept,))]
    allowed={p['id'] for p in staff if p['active']}
    for c in courses:
        if c['instructor'] not in allowed:
            c['instructor']=None
    if action!='view':
        collection=staff if action=='staff' else courses
        item=next((r for r in collection if r['id']==msg.get('id')),None)
        check(item,403,'Record outside your department or unavailable.')
        return dict(department=dept,record=item)
    return dict(department=dept,title=available[dept],staff=staff,offerings=courses,requests=requests,series=series,results=results,unread=unread)
