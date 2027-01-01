"""Private, single-process WSGI deployment behind the HTTPS gateway."""
import argparse
from contextlib import closing
from email.message import Message
from getpass import getpass
from http import HTTPStatus
from io import BytesIO
import os
from pathlib import Path
import re
import sqlite3
import threading

import app
import directory
import notices
import supervision
from security import Accounts,hash_password,password


def bootstrap(folder,email,value):
    """Create only an administrator, without a web setup endpoint or demo passwords."""
    info=directory.fields(dict(name='AMS Administrator',role=directory.ADMIN,department=None,email=email),{})
    if not info['email']:
        raise ValueError('Provide an administrator email.')
    digest=hash_password(password(value))
    if folder.exists() and any(folder.iterdir()):
        raise ValueError('Initialise an empty private volume only.')
    app.init(folder)
    accounts=Accounts(folder,[])
    with closing(accounts.connect()) as db,db:
        db.execute("INSERT INTO account(id,name,role,email,hash) VALUES('A01',?,?,?,?)",
                   (info['name'],info['role'],info['email'],digest))
        directory.audit(db,'System','A01','Provisioned',{'role':info['role']})


class Request(app.Routes):
    def __init__(self,service,env):
        self.server=service
        self.origin=service.origin
        self.path=env['PATH_INFO']
        self.headers=Message()
        for key,value in env.items():
            if key.startswith('HTTP_'):
                self.headers[key[5:].replace('_','-')]=value
        self.headers['Content-Type']=env.get('CONTENT_TYPE') or 'application/octet-stream'
        self.headers['Content-Length']=env.get('CONTENT_LENGTH') or '0'
        self.rfile=env['wsgi.input']
        self.wfile=BytesIO()
        self.out=[]

    def send_response(self,code):
        self.status=str(code)+' '+HTTPStatus(code).phrase

    def send_header(self,name,value):
        self.out.append((name,value))

    def end_headers(self):
        self.send_header('Strict-Transport-Security','max-age=31536000')
        self.send_header('Permissions-Policy','camera=(), microphone=(), geolocation=()')


class Service:
    cookie_name='__Host-ams'

    def __init__(self,folder,host,ready):
        if not re.fullmatch(r'[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?(?::[0-9]{1,5})?',host):
            raise ValueError('Set AMS_HOST to the public hostname without a scheme or path.')
        self.origin='https://'+host
        self.ready=ready
        self.folder=folder
        if not all((folder/name).is_file() for name in (*app.FILES.values(),'accounts.sqlite3')):
            raise RuntimeError('Missing private databases. Initialise or restore before starting.')
        with closing(sqlite3.connect((folder/'accounts.sqlite3').resolve().as_uri()+'?mode=ro',uri=True)) as db:
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='actor_workspace'").fetchone():
                raise RuntimeError('A classroom database cannot be deployed.')
            if not db.execute("SELECT 1 FROM account WHERE active AND role='Administrator'").fetchone():
                raise RuntimeError('An active administrator is required.')
        app.init(folder)
        self.accounts=Accounts(folder,[])
        self.home=app.render(offline=False).encode()

    def __call__(self,env,start_response):
        req=Request(self,env)
        method=env['REQUEST_METHOD']
        if env['wsgi.url_scheme']!='https':
            req.reply(400,dict(error='HTTPS required.'))
        elif method=='GET':
            req.do_GET()
        elif method=='POST':
            req.do_POST()
        else:
            req.reply(405,dict(error='Use GET or POST.'))
        start_response(req.status,req.out)
        return [req.wfile.getvalue()]


def main():
    os.umask(0o077)
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['init','serve'])
    parser.add_argument('--data',type=Path,default=Path('/records'))
    parser.add_argument('--backups',type=Path,default=Path('/backups'))
    args=parser.parse_args()
    if args.action=='init':
        address=input('Administrator email > ').strip()
        value=getpass('Administrator password > ')
        if value!=getpass('Repeat password > '):
            parser.error('Passwords differ.')
        bootstrap(args.data,address,value)
        return
    from waitress import serve
    stop=threading.Event()
    health=supervision.Supervisor(args.data,args.backups)
    service=Service(args.data,os.environ['AMS_HOST'],lambda:delivery.is_alive() and health.ready())
    delivery=threading.Thread(target=notices.worker,args=(stop,args.data,service.accounts),daemon=True)
    jobs=threading.Thread(target=health.run,args=(stop,),daemon=True)
    delivery.start()
    jobs.start()
    try:
        # Only the gateway is published. Do not infer scheme or host from forwarding headers.
        serve(service,host='0.0.0.0',port=8080,threads=12,url_scheme='https',connection_limit=800,
              max_request_body_size=65536,channel_timeout=30,expose_tracebacks=False)
    finally:
        stop.set()
        jobs.join(timeout=30)
        delivery.join(timeout=15)


if __name__=='__main__':
    main()
