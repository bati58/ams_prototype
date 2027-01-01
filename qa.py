"""Login helpers for disposable local servers used by the test suites."""
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import secrets
import json

TEST_PASSWORD = secrets.token_urlsafe(18)
sessions = {}


def http(url, path, values=None, session=None, expect=200):
    headers={'Content-Type':'application/json','X-AMS-Client':'portal'}
    if session:
        headers.update({'Cookie':session[0],'X-AMS-CSRF':session[1]})
    body=json.dumps(values).encode() if values is not None else None
    try:
        result=urlopen(Request(url+path, body, headers),timeout=30)
    except HTTPError as err:
        result=err
    with result as r:
        data=json.load(r)
        if expect is not None and r.status!=expect:
            raise AssertionError((path,r.status,expect,data.get('error')))
        return r.status,data,r.headers.get('Set-Cookie','')


def login(url,who,password=TEST_PASSWORD):
    _,data,cookie=http(url,'/auth/login',{'id':who,'password':password})
    assert data['actor']==who and 'HttpOnly' in cookie and 'SameSite=Strict' in cookie
    return cookie.split(';')[0],data['csrf']


def initialize(url):
    sessions.clear()
    if http(url,'/session')[1].get('setup'):
        http(url,'/auth/setup',{'password':TEST_PASSWORD})
    for who in ('S01','S02','I01','I02','R01'):
        sessions[who]=login(url,who)


def request(url,body,expected=200):
    return http(url,'/api',body,sessions[body['actor']],expected)[:2]


def approve_result(url,rid,version,head='H01'):
    session=login(url,head)
    view=http(url,'/department',dict(action='view'),session)[1]
    return http(url,'/department',dict(action='result',series=view['series'],id=rid,version=version,
            decision='Approved',reason='Reviewed the submitted scores'),session)[1]
