"""Exercise the local session and data boundaries with disposable accounts."""
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sqlite3
import secrets
import time
from qa import TEST_PASSWORD, http, sessions, login
from verify import running, message, read
from security import Accounts, Invalid, IDLE


def run(folder, url):
    with closing(sqlite3.connect(folder/'accounts.sqlite3')) as db:
        hashes = db.execute('SELECT hash FROM account').fetchall()
        assert len(set(hashes))==8 and all(x[0].startswith(b'$2') for x in hashes)
    print('PASS Eight separate bcrypt hashes')
    http(url,'/auth/setup',{'password':'cannot-replace'},expect=409)
    http(url,'/auth/login',{'id':'S01','password':'incorrect'},expect=401)
    print('PASS Repeat setup and incorrect password refused')
    view={'actor':'S01','dataset':'sample','action':'view'}
    http(url,'/api',view,expect=401)
    http(url,'/api',view,(sessions['S01'][0],''),403)
    http(url,'/api',{**view,'actor':'R01'},sessions['S01'],403)
    http(url,'/api',{**view,'actor':'I01'},sessions['I02'],403)
    print('PASS Unsigned, missing CSRF, and mismatched identities refused')
    for who in ['S01','I01','S02','I02']:
        http(url,'/api',message(read(url,who),'reset'),sessions[who],403)
    http(url,'/demo/auth/login',dict(id='S01',password='AMSdemo7'),expect=401)
    http(url,'/auth/login',dict(id='S01',password='AMSdemo7'),expect=401)
    print('PASS Only the Registrar can reset shared data and sample credentials grant no local access')
    original=sessions['S01']
    http(url,'/auth/logout',{},original)
    http(url,'/api',view,original,401)
    print('PASS Logout invalidates the session')
    new=secrets.token_urlsafe(18)
    other=login(url,'I01')
    http(url,'/auth/password',{'old':TEST_PASSWORD,'password':new},other)
    http(url,'/session',session=other)
    assert http(url,'/session',session=sessions['I01'])[1]['actor'] is None
    http(url,'/auth/login',{'id':'I01','password':TEST_PASSWORD},expect=401)
    login(url,'I01',new)
    print('PASS Individual password change ends other sessions and replaces the old password')
    for _ in range(5):
        http(url,'/auth/login',{'id':'S02','password':'wrong'},expect=401)
    http(url,'/auth/login',{'id':'S02','password':TEST_PASSWORD},expect=401)
    with closing(sqlite3.connect(folder/'accounts.sqlite3')) as db:
        until=db.execute("SELECT locked_until FROM account WHERE id='S02'").fetchone()[0]
        assert 875<until-time.time()<=900
    print('PASS Five consecutive failures trigger a 15-minute lock')
    accounts=Accounts(folder,['R01'])
    token,_=accounts.create('R01',TEST_PASSWORD,'')
    now=time.monotonic()
    with patch('security.time.monotonic',return_value=now+IDLE+1):
        assert accounts.describe(token)['actor'] is None
    print('PASS Session expires after 30 idle minutes under simulated time')


if __name__=='__main__':
    with TemporaryDirectory() as tmp, running(Path(tmp)) as address:
        run(Path(tmp),address)
