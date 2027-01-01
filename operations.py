"""Support queue, scoped timelines and operational reviews. All incidents and reviews are fictional demonstration records."""
from datetime import datetime, timedelta, timezone
import json, sqlite3

ZONE = timezone(timedelta(hours=3))
DDL = """
CREATE TABLE IF NOT EXISTS incident(
 id INTEGER PRIMARY KEY, reporter TEXT, title TEXT, severity TEXT,
 status TEXT, created TEXT, first_response TEXT, version INTEGER);
CREATE TABLE IF NOT EXISTS activity(
 seq INTEGER PRIMARY KEY, incident INTEGER REFERENCES incident(id),
 actor TEXT, step TEXT, time TEXT, message TEXT, evidence TEXT);
CREATE INDEX IF NOT EXISTS case_owner ON incident(reporter,id);
CREATE INDEX IF NOT EXISTS case_steps ON activity(incident,seq);
CREATE TABLE IF NOT EXISTS case_receipt(
 request TEXT PRIMARY KEY REFERENCES receipt(request) ON DELETE CASCADE,
 incident INTEGER REFERENCES incident(id) ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS review(
 seq INTEGER PRIMARY KEY, period TEXT, decision TEXT, owner TEXT, evidence TEXT, time TEXT);
"""
STAGES = {
    'assign': ('Reported','Analysis',['owner','due','containment']),
    'cause': ('Analysis','Correction',['method','cause','requirement','evidence']),
    'correct': ('Correction','Verification',['change','fix','prevention']),
    'verify': ('Verification','Verified',['reviewer','retest','regression','evidence','result']),
    'close': ('Verified','Closed',['lesson','risk','regression']),
    'reopen': ('Closed','Reported',[])}
PERIODS = ['Start of term','Registration and add/drop','Assessment deadline','Result release','Academic break']


def now():
    return datetime.now(ZONE).isoformat(timespec='seconds')


def workdays(dt, days):
    while days:
        dt += timedelta(days=1)
        if dt.weekday() < 5:
            days -= 1
    return dt


def targets(created, severity):
    t = datetime.fromisoformat(created)
    first, last = {
        'S1':(t+timedelta(minutes=30), t+timedelta(hours=4)),
        'S2':(t+timedelta(hours=2), workdays(t,1)),
        'S3':(workdays(t,1), workdays(t,5)),
        'S4':(workdays(t,3), None)}[severity]
    return first.isoformat(), last.isoformat() if last else 'Next release'


def log(db, cid, who, step, message, evidence):
    db.execute('INSERT INTO activity(incident,actor,step,time,message,evidence) VALUES(?,?,?,?,?,?)',
               (cid,who,step,now(),message,json.dumps(evidence,ensure_ascii=False)))


def report(db, who, title, severity, message, evidence):
    cid = db.execute("INSERT INTO incident(reporter,title,severity,status,created,version) VALUES(?,?,?,'Reported',?,1)",
                     (who,title,severity,now())).lastrowid
    log(db,cid,who,'report',message,evidence)
    return cid


def reset(db, dataset):
    for table in ('activity','incident','review'):
        db.execute('DELETE FROM '+table)
    if dataset == 'example':
        for i,(actor,title) in enumerate([('R01','Release check unavailable'),('I01','Class list failed to load'),
                                          ('S01','Seat count needs checking'),('S02','Clarify a label')],1):
            report(db,actor,title,'S'+str(i),'Fictional worked example for practice.',{})


def window(d,check):
    offset,limit=d.get('offset',0),d.get('limit',10)
    check(type(offset) is int and 0<=offset<2**31 and type(limit) is int and 1<=limit<=50,
          400,'Check the page size and offset.')
    return offset,limit


def page(db,who,staff,d,check):
    check(isinstance(d,dict),400,'Choose a support page.')
    mode=d.get('page','queue')
    check(mode in ('queue','case','reviews','export'),400,'Choose a support page.')
    offset,limit=window(d,check)
    clause,params=('1',[]) if staff else ('reporter=?',[who])
    out=dict(cases=[])
    if mode=='reviews':
        check(staff,403,'Administrator access required.')
        count=db.execute('SELECT count(*) FROM review').fetchone()[0]
        out.update(total=count,offset=offset,limit=limit,periods=PERIODS,
                   integrity=db.execute('PRAGMA quick_check').fetchone()[0],
                   reviews=[dict(r) for r in db.execute('SELECT * FROM review ORDER BY seq DESC LIMIT ? OFFSET ?',(limit,offset))])
        return out
    if mode=='case':
        key=d.get('id')
        check(type(key) is int and 0<key<2**63,400,'Choose a case.')
        clause+=' AND id=?'
        params.append(key)
    if mode=='queue':
        stats=db.execute("""SELECT count(*),count(*) FILTER(WHERE status='Closed'),
                   count(*) FILTER(WHERE status!='Closed' AND severity IN ('S1','S2'))
                   FROM incident WHERE """+clause,params).fetchone()
        query,status=d.get('query',''),d.get('status','')
        check(isinstance(query,str) and len(query)<=120 and isinstance(status,str) and
              status in ('',*(v[0] for v in STAGES.values())),400,'Check the search and status.')
        if query.strip():
            clause+=" AND instr(lower(id||' '||title||' '||severity||' '||reporter),lower(?))>0"
            params.append(query.strip())
        if status:
            clause+=' AND status=?'
            params.append(status)
        total=db.execute('SELECT count(*) FROM incident WHERE '+clause,params).fetchone()[0]
        offset=min(offset,max(0,(total-1)//limit*limit))
        out.update(total=total,offset=offset,limit=limit,stats=dict(open=stats[0]-stats[1],closed=stats[1],urgent=stats[2]))
    sql='SELECT * FROM incident WHERE '+clause+' ORDER BY id DESC'
    if mode=='queue':
        sql+=' LIMIT ? OFFSET ?'
        params.extend([limit,offset])
    for hit in db.execute(sql,params):
        case=dict(hit)
        case['respond_by'],case['resolve_by']=targets(case['created'],case['severity'])
        out['cases'].append(case)
    if mode=='case':
        check(out['cases'],403,'Case unavailable.')
    if mode in ('case','export'):
        cases={r['id']:r for r in out['cases']}
        for item in cases.values():
            item['timeline']=[]
        # One scoped query, even for an explicit export of the entire queue.
        for hit in db.execute('SELECT * FROM activity WHERE incident IN (SELECT id FROM incident WHERE '+
                              clause+') ORDER BY seq',params):
            e=dict(hit)
            if staff or e['step']=='report':
                e['evidence']=json.loads(e['evidence'])
            else:
                del e['evidence']
            cases[e['incident']]['timeline'].append(e)
        if mode=='export' and staff:
            out['reviews']=[dict(r) for r in db.execute('SELECT * FROM review ORDER BY seq DESC')]
    return out


def update(db, who, op, d, check, staff):
    def field(k, limit=1500):
        x = d.get(k)
        check(isinstance(x,str) and 0<len(x.strip())<=limit,400,'Check '+k+' (required, up to '+str(limit)+').')
        return x.strip()
    if op == 'review':
        check(staff,403,'Only the Administrator can record this check.')
        check(d.get('period') in PERIODS and d.get('decision') in ('Checked','Needs work'),400,'Select a valid period and decision.')
        db.execute('INSERT INTO review(period,decision,owner,evidence,time) VALUES(?,?,?,?,?)',
                   (d['period'],d['decision'],field('owner'),field('evidence'),now()))
        return
    message = field('message')
    if op == 'create':
        return report(db,who,field('title',120),'S3',message,{})
    if op == 'report':
        check(d.get('severity') in ('S1','S2','S3','S4'),400,'Choose a severity.')
        return report(db,who,field('title',120),d['severity'],message,
               {k:field(k) for k in ('release','test','environment','steps','expected','observed','evidence')})
    check(type(d.get('id')) is int and 0<d['id']<2**63,400,'Choose a case.')
    r = db.execute('SELECT * FROM incident WHERE id=?',(d['id'],)).fetchone()
    check(r and (staff or who==r['reporter']),403,'Case unavailable.')
    check(type(d.get('version')) is int and d['version']==r['version'],409,'Refresh this case.')
    state, first = r['status'],r['first_response']
    evidence = {}
    if op in ('start','resolve'):
        check(staff,403,'Only an Administrator can update the status.')
        check(state!='Closed' and (op=='resolve' or state=='Reported'),409,'Refresh this request.')
        first=first or now()
        state='Analysis' if op=='start' else 'Closed'
    elif op == 'comment':
        check(state!='Closed',409,'Reopen this case before commenting.')
    else:
        check(op in STAGES,400,'Unknown case operation.')
        check(staff or op=='reopen',403,'Administrator review required.')
        start, finish, keys = STAGES[op]
        check(state==start,409,'Complete the current step first.')
        evidence = {k:field(k) for k in keys}
        if op == 'assign':
            deadline = datetime.fromisoformat(evidence['due']).replace(tzinfo=ZONE)
            check(deadline > datetime.now(ZONE),400,'Select a future due date in EAT.')
            evidence['route'] = 'Technical lead' if r['severity'] in ('S1','S2') else 'Help desk'
            first = first or now()
        if op == 'verify':
            check(evidence['result'] in ('Pass','Fail'),400,'Select Pass or Fail.')
            if evidence['result']=='Fail':
                finish = 'Analysis'
        state = finish
    db.execute('UPDATE incident SET status=?,first_response=?,version=version+1 WHERE id=?',
               (state,first,r['id']))
    log(db,r['id'],who,op,message,evidence)
