"""Private service supervision and independent HTTPS availability measurements."""
import argparse
from contextlib import closing
from datetime import datetime,timedelta,timezone
import json
from pathlib import Path
import sqlite3
import sys
import time
from urllib.request import urlopen
from uuid import uuid4

import maintenance

UTC=timezone.utc
INTERVAL=timedelta(hours=12)


def stamp(value):
    result=datetime.fromisoformat(value)
    if result.tzinfo is None:
        raise ValueError('Include the UTC offset.')
    return result.astimezone(UTC)


def log(event,**fields):
    print(json.dumps(dict(time=datetime.now(UTC).isoformat(),event=event,**fields)),file=sys.stderr,flush=True)


def snapshot(folder,root):
    root.mkdir(parents=True,exist_ok=True)
    key=uuid4().hex
    stage=root/('.pending-'+key)
    manifest=maintenance.backup(folder,stage)
    stamp_time=stamp(manifest['created'])
    dest=root/('ams-'+stamp_time.strftime('%Y%m%dT%H%M%SZ')+'-'+key[:8])
    stage.rename(dest)
    return dest


class Supervisor:
    def __init__(self,folder,root):
        self.folder,self.root=folder,root
        self.latest=None
        self.bundle=None
        self.last_check=None
        self.urgent=set()

    def tick(self):
        # Keep escalation active if the backup device goes offline.
        with closing(sqlite3.connect((self.folder/'sample.sqlite3').resolve().as_uri()+'?mode=ro',uri=True)) as db:
            current=set(db.execute("""SELECT id,severity,version FROM incident
                WHERE severity IN ('S1','S2') AND status!='Closed'"""))
        for key,severity,version in current-self.urgent:
            log('escalation',severity=severity,case=key,version=version,owner='technical lead')
        self.urgent=current
        now=datetime.now(UTC)
        if self.bundle and not (self.bundle/'manifest.json').is_file():
            raise RuntimeError('Verified backup is unavailable. Check the backup device.')
        if not self.latest or now-self.latest>=INTERVAL:
            path=snapshot(self.folder,self.root)
            self.latest=stamp(json.loads((path/'manifest.json').read_text(encoding='utf-8'))['created'])
            self.bundle=path
            log('backup_verified',bundle=path.name)
        self.last_check=time.monotonic()

    def ready(self):
        if self.last_check is None or time.monotonic()-self.last_check>150:
            return False
        if not self.latest or not timedelta(0)<=datetime.now(UTC)-self.latest<timedelta(hours=24):
            return False
        try:
            for name,table in [('sample','meta'),('worked','meta'),('accounts','account')]:
                url=(self.folder/(name+'.sqlite3')).resolve().as_uri()+'?mode=ro'
                with closing(sqlite3.connect(url,uri=True,timeout=1)) as db:
                    if not db.execute('SELECT 1 FROM '+table+' LIMIT 1').fetchone():
                        return False
        except sqlite3.Error:
            return False
        return True

    def run(self,stop):
        while not stop.is_set():
            try:
                self.tick()
            except Exception as exc:
                self.last_check=None
                log('supervision_failed',severity='S1',owner='technical lead',error=type(exc).__name__)
            stop.wait(60)


def probe(url,journal):
    if not url.startswith('https://') or not url.endswith('/healthz'):
        raise ValueError('Use the public HTTPS health URL.')
    when=datetime.now(UTC)
    try:
        with urlopen(url,timeout=8) as response:
            ok=response.url==url and response.status==200 and json.load(response)=={'ready':True}
    except (OSError,ValueError):
        ok=False
    with journal.open('a',encoding='utf-8') as stream:
        stream.write(json.dumps(dict(time=when.isoformat(),ok=ok))+'\n')
    if not ok:
        log('probe_failed',severity='S1',owner='technical lead')
    return ok


def minutes(ranges,maintenance=False):
    slots=set()
    for item in ranges:
        start,end=stamp(item['start']),stamp(item['end'])
        if not start<end or end-start>timedelta(days=31) or any(v.second or v.microsecond for v in (start,end)):
            raise ValueError('Use increasing, minute-aligned windows of at most 31 days.')
        if maintenance and not str(item.get('approval') or '').strip():
            raise ValueError('Maintenance needs a recorded approval reference.')
        slots.update(range(int(start.timestamp()//60),int(end.timestamp()//60)))
    return slots


def availability(config,journal):
    expected=minutes(config['busy'])-minutes(config.get('maintenance',[]),True)
    if not expected:
        raise ValueError('No operating minutes to measure.')
    samples={}
    for line in journal:
        row=json.loads(line)
        key=int(stamp(row['time']).timestamp()//60)
        if key in expected:
            samples[key]=samples.get(key,True) and row['ok'] is True
    good=sum(samples.values())
    return dict(minutes=len(expected),available=good,failed=len(samples)-good,missing=len(expected)-len(samples),
                percent=round(100*good/len(expected),3),met=100*good>=99*len(expected))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['probe','summary'])
    parser.add_argument('journal',type=Path)
    parser.add_argument('source',help='HTTPS health URL or JSON operating windows')
    args=parser.parse_args()
    if args.action=='probe':
        raise SystemExit(0 if probe(args.source,args.journal) else 1)
    with args.journal.open(encoding='utf-8') as stream:
        print(json.dumps(availability(json.loads(Path(args.source).read_text(encoding='utf-8')),stream),indent=2))
