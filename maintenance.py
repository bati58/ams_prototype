"""Local backup rehearsal. Use a second storage location for real protection."""
import argparse, hashlib, json, sqlite3
from contextlib import closing, ExitStack
from datetime import datetime, timezone
from pathlib import Path


def checksum(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def validate(file):
    with closing(sqlite3.connect(file.resolve().as_uri()+'?mode=ro',uri=True)) as db:
        if db.execute('PRAGMA integrity_check').fetchall()!=[('ok',)] or db.execute('PRAGMA foreign_key_check').fetchall():
            raise RuntimeError('Database check failed')
        result = {}
        tables = ('account',) if file.name == 'accounts.sqlite3' else ('meta','event','enrolment','receipt','incident','activity','review')
        version = db.execute('PRAGMA user_version').fetchone()[0]
        if file.name=='accounts.sqlite3' and version:
            if version!=1:
                raise RuntimeError('Unsupported accounts schema')
            tables += ('account_event',)
            result['schema'] = version
        if file.name!='accounts.sqlite3' and version:
            from catalogue import TABLES
            if version not in (1,2,3,4,5):
                raise RuntimeError('Unsupported academic schema')
            tables += TABLES
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='case_receipt'").fetchone():
                tables += ('case_receipt',)
            if version>=2:
                from registry import TABLES as registry_tables
                tables += registry_tables
            if version>=3:
                from registration import TABLES as registration_tables
                tables += registration_tables
            if version>=4:
                from assessment import TABLES as assessment_tables
                tables += assessment_tables
            if version>=5:
                from notices import TABLES as notice_tables
                tables += notice_tables
            result['schema'] = version
        for t in tables:
            records = db.execute('SELECT * FROM '+t+' ORDER BY rowid').fetchall()
            result[t] = [len(records), hashlib.sha256(json.dumps(records,default=bytes.hex).encode()).hexdigest()]
        if file.name == 'accounts.sqlite3':
            return result
        published="SELECT count(*) FROM enrolment WHERE state='Published'"
        if version>=4 and file.name=='sample.sqlite3':
            published="SELECT count(DISTINCT id) FROM result_decision WHERE stage='Registrar' AND decision='Approved'"
        result['published'] = db.execute(published).fetchone()[0]
        return result


def copydb(src,dst):
    if dst.exists():
        raise FileExistsError(dst)
    with closing(sqlite3.connect(src.resolve().as_uri()+'?mode=ro',uri=True)) as a, closing(sqlite3.connect(dst)) as b:
        a.backup(b)


def backup(data, dest):
    dest.mkdir(parents=True, exist_ok=False)
    names=('accounts.sqlite3','sample.sqlite3','worked.sqlite3')
    # Hold a writer reservation on every source before the first copy. SQLite
    # still permits readers. Release reservations before hashing and validation.
    with ExitStack() as stack:
        for name in names:
            source=(data/name).resolve().as_uri()+'?mode=rw'
            db=stack.enter_context(closing(sqlite3.connect(source,uri=True,timeout=15)))
            db.execute('BEGIN IMMEDIATE')
        stamp=datetime.now(timezone.utc).isoformat()
        for name in names:
            copydb(data/name,dest/name)
    meta={name:{'sha256':checksum(dest/name),'records':validate(dest/name)} for name in names}
    meta['created']=stamp
    (dest/'manifest.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
    return meta


def restore(bundle, dest):
    if dest.exists():
        raise FileExistsError('Restore to an unused directory')
    start = datetime.now(timezone.utc)
    meta = json.loads((bundle/'manifest.json').read_text(encoding='utf-8'))
    names = ['sample.sqlite3','worked.sqlite3']
    if 'accounts.sqlite3' in meta:
        names.append('accounts.sqlite3')
    for name in names:
        src = bundle/name
        if checksum(src)!=meta[name]['sha256'] or validate(src)!=meta[name]['records']:
            raise RuntimeError('Backup content mismatch for '+name)
    dest.mkdir(parents=True, exist_ok=False)
    for name in names:
        copydb(bundle/name, dest/name)
        if validate(dest/name)!=meta[name]['records']:
            raise RuntimeError('Reconciliation failed. Do not start this copy.')
    result = {'backup':meta['created'],'started':start.isoformat(),
              'completed':datetime.now(timezone.utc).isoformat(),'reconciled':True}
    (dest/'recovery.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    return result


def plan(root):
    keep=set()
    records = sorted(((json.loads(p.read_text(encoding='utf-8'))['created'],p.parent)
                       for p in root.glob('*/manifest.json') if not p.parent.name.startswith('.pending-')), reverse=True)
    for fmt, limit in (('%Y-%m-%d',7),('%G-W%V',4),('%Y-%m',12)):
        seen=set()
        for stamp,path in records:
            label=datetime.fromisoformat(stamp).strftime(fmt)
            if label not in seen and len(seen)<limit:
                seen.add(label)
                keep.add(path)
    return {str(p):('keep' if p in keep else 'review') for _,p in records}


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['backup','restore','plan'])
    p.add_argument('source',type=Path)
    p.add_argument('destination',type=Path,nargs='?')
    a=p.parse_args()
    if a.action=='plan':
        print(json.dumps(plan(a.source),indent=2))
    else:
        if not a.destination:
            p.error('Supply a new destination folder')
        print(json.dumps((backup if a.action=='backup' else restore)(a.source,a.destination),indent=2))
