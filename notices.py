"""Durable, recipient-scoped notices and a local test mailbox. No SMTP transport."""
from contextlib import closing
from datetime import date, datetime
from email.message import EmailMessage
from email.policy import SMTP
from email.utils import format_datetime
import sqlite3
import sys

from directory import check, HEAD, ADMIN
import registry
from registry import one, rows, now

TABLES=('notice','test_mail')
SCHEMA="""
CREATE TABLE notice(
    id INTEGER PRIMARY KEY AUTOINCREMENT, event TEXT NOT NULL, recipient TEXT NOT NULL,
    role TEXT NOT NULL, department TEXT, category TEXT NOT NULL, title TEXT NOT NULL,
    body TEXT NOT NULL, created TEXT NOT NULL, opened TEXT,
    UNIQUE(event,recipient));
CREATE INDEX personal_inbox ON notice(recipient,role,department,id);
CREATE TABLE test_mail(notice INTEGER PRIMARY KEY REFERENCES notice(id) ON DELETE CASCADE,
    delivered TEXT NOT NULL, message TEXT NOT NULL);
"""


def migrate(db):
    if db.execute('PRAGMA user_version').fetchone()[0]==5:
        return
    db.executescript('BEGIN IMMEDIATE;'+SCHEMA+'PRAGMA user_version=5;COMMIT;')


def scope(person):
    return person.get('department') if person['role'] in (HEAD,'Instructor') else None


def recipients(people,role,dept=None):
    return [sid for sid,p in people.items() if p['role']==role and p.get('active',True)
            and (dept is None or p.get('department')==dept)]


def send(db,people,ids,event,category,title,body):
    for sid in set(ids):
        p=people.get(sid)
        if not p or not p.get('active',True) or (p['role']==ADMIN and category!='Support'):
            continue
        db.execute("""INSERT INTO notice(event,recipient,role,department,category,title,body,created)
                      VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(event,recipient) DO NOTHING""",
                   (event,sid,p['role'],scope(p),category,title,body,now()))


def support(db,people,actor,cid):
    # Route only a reference and status. Descriptions and replies stay on the scoped timeline.
    case=one(db,'SELECT reporter,status,version FROM incident WHERE id=?',cid)
    status={'Reported':'Open','Closed':'Resolved'}.get(case['status'],'In progress')
    ids=recipients(people,ADMIN) if actor==case['reporter'] else [case['reporter']]
    send(db,people,set(ids)-{actor},f"support/{cid}/{case['version']}",'Support',
         f"Support request #{cid} · {status}",'Open Help & support to see the latest update.')


def result(db,people,r,op):
    # Use the committed transition version as the event identity. Never include marks or notes.
    event='result/'+r['id']+'/'+str(r['version'])+'/'+op
    who=r['student']
    tutor=r['instructor']
    section=one(db,"""SELECT s.name,t.name AS term FROM offering o JOIN section s ON s.id=o.section
                       JOIN academic_term t ON t.id=s.term WHERE o.id=?""",r['offering'])
    label=f"{r['code']} · {section['term']} · Section {section['name']}"
    staff=f"{label} · {who} · v{r['version']}"
    if op in ('submit','amend'):
        send(db,people,recipients(people,HEAD,r['department']),event,'Review','Result ready for review',
             staff+'. Open Result approvals to review the submission.')
    elif op=='approved':
        send(db,people,recipients(people,'Registrar'),event,'Review','Department approved a result',
             staff+'. Open Review queue for final review.')
    elif op=='return' and tutor in recipients(people,'Instructor',r['department']):
        send(db,people,[tutor],event,'Decision','Result returned for correction',
             staff+'. Open Returned to review the feedback.')
    elif op=='publish':
        changed=one(db,"SELECT 1 FROM submission WHERE id=? AND amendment<>''",r['id'])
        title='Amended result published' if changed else 'Result published'
        if who in recipients(people,'Student'):
            send(db,people,[who],event,'Release',title,label+'. View your released grade in My results.')
        if tutor in recipients(people,'Instructor',r['department']):
            send(db,people,[tutor],event,'Release',title,staff+'. The result is available to the student.')


def deadlines(db,people,day=None):
    day=date.fromisoformat(day or registry.today())
    term=one(db,"""SELECT t.id,t.name,d.closes,p.deadline FROM academic_term t
                LEFT JOIN term_dates d ON d.id=t.id LEFT JOIN term_rule p ON p.term=t.id WHERE t.active=1""")
    if not term:
        return
    for field,title in [('closes','Registration closes'),('deadline','Add/drop deadline')]:
        due=term[field]
        if not due or not 0<=(date.fromisoformat(due)-day).days<=3:
            continue
        students=[sid for sid in recipients(people,'Student') if registry.student(db,people,sid)['status']=='Active']
        send(db,people,students,f"deadline/{term['id']}/{field}/{due}",'Deadline',title+' · '+due,
             term['name']+'. The final day is '+due+' in Addis Ababa. Check Add / drop for your term rules.')


def deliver(db,people):
    # The test sink is a second SQLite table. Insertion and delivery status are the same write.
    series=db.execute('SELECT series FROM meta').fetchone()[0]
    pending=rows(db,"""SELECT n.* FROM notice n LEFT JOIN test_mail m ON n.id=m.notice
                       WHERE m.notice IS NULL ORDER BY n.id""")
    for n in pending:
        person=people.get(n['recipient'])
        if not person or not person.get('active',True) or (person['role'],scope(person))!=(n['role'],n['department']):
            continue
        msg=EmailMessage(policy=SMTP)
        msg['From']='AMS Classroom <notices@ams.example>'
        msg['To']=person.get('email') or n['recipient'].lower()+'@ams.example'
        msg['Date']=format_datetime(datetime.fromisoformat(n['created']))
        msg['Message-ID']=f"<{series}.{n['id']}@ams.example>"
        msg['Subject']='[AMS test] '+n['title']
        msg.set_content(n['body']+'\n\nLocal classroom test. No external email was sent.',cte='quoted-printable')
        db.execute('INSERT INTO test_mail VALUES(?,?,?) ON CONFLICT(notice) DO NOTHING',
                   (n['id'],now(),msg.as_bytes().decode('ascii')))


def job(folder,people,day=None):
    with closing(sqlite3.connect(folder/'sample.sqlite3',timeout=10)) as db,db:
        db.row_factory=sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('BEGIN IMMEDIATE')
        deadlines(db,people,day)
        deliver(db,people)


def worker(stop,folder,accounts):
    while not stop.wait(60):
        try:
            job(folder,accounts.directory())
        except (sqlite3.Error,ValueError) as exc:
            print('Notice delivery will retry:',type(exc).__name__,file=sys.stderr)


VISIBLE='recipient=? AND role=? AND department IS ?'


def unread(db,actor,p):
    return db.execute('SELECT count(*) FROM notice WHERE opened IS NULL AND '+VISIBLE,
                      (actor,p['role'],scope(p))).fetchone()[0]


def inbox(db,actor,people,msg):
    p=people[actor]
    op=msg.get('action','view')
    check(msg.get('recipient',actor)==actor,403,'Open only your own inbox.')
    if op=='count':
        return dict(unread=unread(db,actor,p))
    if p['role']==ADMIN and msg.get('personal') is not True:
        check(op in ('view','retry'),403,'Mailbox contents are private.')
        if op=='retry':
            deadlines(db,people)
            deliver(db,people)
        return one(db,"""SELECT count(*) AS total,count(m.notice) AS delivered,
                      count(*)-count(m.notice) AS pending,max(m.delivered) AS latest
                      FROM notice n LEFT JOIN test_mail m ON m.notice=n.id""")
    check(op in ('view','read','readAll','email'),400,'Choose an inbox action.')
    from operations import window
    offset,limit=window(msg,check)
    params=(actor,p['role'],scope(p))
    if op in ('read','email'):
        key=msg.get('id')
        check(type(key) is int and 0<key<2**63 and one(db,'SELECT 1 FROM notice WHERE id=? AND '+VISIBLE,key,*params),
              403,'Notice unavailable.')
        if op=='email':
            deliver(db,people)
            return db.execute('SELECT message FROM test_mail WHERE notice=?',(key,)).fetchone()[0].encode('ascii')
        db.execute('UPDATE notice SET opened=coalesce(opened,?) WHERE id=?',(now(),key))
    if op=='readAll':
        upto=msg.get('through')
        check(type(upto) is int and 0<upto<2**63,400,'Refresh the inbox.')
        db.execute('UPDATE notice SET opened=? WHERE opened IS NULL AND id<=? AND '+VISIBLE,(now(),upto,*params))
    deadlines(db,people)
    deliver(db,people)
    summary=one(db,'SELECT count(*) AS total,max(id) AS newest FROM notice WHERE '+VISIBLE,*params)
    offset=min(offset,max(0,(summary['total']-1)//limit*limit))
    items=rows(db,"""SELECT n.id,n.category,n.title,n.body,n.created,n.opened,m.delivered
                  FROM notice n LEFT JOIN test_mail m ON m.notice=n.id WHERE """+VISIBLE+' ORDER BY n.id DESC LIMIT ? OFFSET ?',*params,limit,offset)
    return dict(items=items,unread=unread(db,actor,p),offset=offset,limit=limit,**summary)
