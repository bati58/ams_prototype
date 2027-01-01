"""Two synchronized bursts against an ephemeral loopback-only service with synthetic sessions."""
import argparse
import asyncio
from contextlib import closing
import json
import math
from pathlib import Path
import secrets
import sys
from tempfile import TemporaryDirectory
import threading
import time

from waitress import create_server
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import deployed


async def burst(port,clients,limit):
    async def connect():
        return await asyncio.wait_for(asyncio.open_connection('127.0.0.1',port),20)
    connections=await asyncio.gather(*(connect() for _ in clients))
    start=time.perf_counter()
    async def send(stream,client):
        reader,writer=stream
        actor,packet=client
        try:
            writer.write(packet)
            await writer.drain()
            headers=await reader.readuntil(b'\r\n\r\n')
            body=await reader.read()
            elapsed=time.perf_counter()-start
            if b' 200 ' not in headers.splitlines()[0]:
                return None
            value=json.loads(body)
            if value.get('actor',value.get('student'))!=actor:
                return None
            return elapsed
        except (OSError,ValueError,asyncio.IncompleteReadError):
            return None
        finally:
            writer.close()
    response=await asyncio.wait_for(asyncio.gather(*(send(*pair) for pair in zip(connections,clients))),120)
    valid=sorted(x for x in response if x is not None)
    count=len(response)
    met=sum(x<=limit for x in valid)
    pos=math.ceil(.95*count)-1
    return dict(users=count,seconds=limit,successful=len(valid),within=met,
                p95=round(valid[pos],3) if len(valid)>pos else None,met=met>=.95*count)


def run(folder):
    deployed.bootstrap(folder,'admin@ams.example',secrets.token_urlsafe(24))
    service=deployed.Service(folder,'load.test',lambda:True)
    clients=[]
    # Isolate read latency from bcrypt and connection setup. No reusable credentials.
    from security import hash_password
    fixture=hash_password(secrets.token_bytes(24))
    with closing(service.accounts.connect()) as db,db:
        for i in range(500):
            sid=f'USER{i:04d}'
            db.execute("""INSERT INTO account(id,name,role,department,hash)
                          VALUES(?,?,'Student','CSE',?)""",(sid,'Fictional student',fixture))
            token,csrf=secrets.token_hex(24),secrets.token_hex(20)
            service.accounts.sessions[token]=[sid,csrf,time.monotonic(),1]
            path,body=[('/api',dict(dataset='sample',action='view')),
                       ('/api',dict(dataset='sample',action='view',desk=dict(page='queue'))),
                       ('/reports',dict(kind='transcript')),('/session',None)][i%4]
            payload=json.dumps(body) if body else ''
            packet=(f"{'POST' if body else 'GET'} {path} HTTP/1.1\r\nHost: load.test\r\nOrigin: https://load.test\r\n"
                    f"Cookie: __Host-ams={token}\r\nX-AMS-Client: portal\r\nX-AMS-CSRF: {csrf}\r\n"
                    f"Content-Type: application/json\r\nContent-Length: {len(payload)}\r\nConnection: close\r\n\r\n{payload}")
            clients.append((sid,packet.encode('ascii')))
    server=create_server(service,host='127.0.0.1',port=0,threads=12,url_scheme='https',
                         connection_limit=800,backlog=1024,channel_timeout=90)
    worker=threading.Thread(target=server.run,daemon=True)
    worker.start()
    try:
        results=[]
        for count,limit in [(200,3),(500,5)]:
            results.append(asyncio.run(burst(int(server.effective_port),clients[:count],limit)))
            print(results[-1],flush=True)
        return results
    finally:
        server.close()
        worker.join(2)


if __name__=='__main__':
    import logging
    logging.getLogger('waitress.queue').setLevel(logging.ERROR)
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    with TemporaryDirectory() as temp:
        results=run(Path(temp))
    if args.output:
        args.output.write_text(json.dumps(results,indent=2)+'\n',encoding='utf-8')
    if not all(row['met'] for row in results):
        raise SystemExit('One or more sample latency targets were missed')
