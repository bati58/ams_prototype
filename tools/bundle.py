"""Assemble the shared login and portal views for either runtime."""
import base64
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TYPES = dict(woff2="font/woff2",svg="image/svg+xml",png="image/png",css="text/css;charset=utf-8",js="text/javascript;charset=utf-8")


def text(name):
    return (ROOT/name).read_text(encoding='utf-8')


def favicon():
    # SVG favicons cannot depend on external files when loaded as browser icons.
    return text('assets/favicon.svg').replace('astu-emblem.png',url('assets/astu-emblem.png')).encode()


def url(name):
    ext=name.rsplit('.',1)[-1]
    if name=='assets/favicon.svg':
        raw=favicon()
    elif ext in ('js','css'):
        content=text(name)
        if ext=='js':
            if name=='app.js':
                content=content.replace('/* REGISTRY */',text('web/registry.js')+'\n'+text('web/schedule.js')+'\n'+text('web/assessment.js'))
                content=content.replace('/* ACADEMIC_FORMS */',text('web/forms.js'))
                content=content.replace('/* ACADEMIC_SAVES */',text('web/saves.js'))
            if name=='model.js':
                content="const AMS_SEED="+text('demo.json')+";\n"+content
        else:
            content=re.sub(r"""url\(['"]?(assets/[\w.-]+)['"]?\)""",lambda m:'url("'+url(m[1])+'")',content)
        raw=content.encode()
    else:
        raw=(ROOT/name).read_bytes()
    return 'data:'+TYPES[ext]+';base64,'+base64.b64encode(raw).decode('ascii')


def embed(name):
    return re.sub(r'((?:src|href)=")((?:assets/|web/)?[\w.-]+\.(?:css|js|svg))"',
                  lambda m:m[1]+url(m[2])+'"',text(name))


def render(offline=True):
    # Share the embedded circular emblem between the tab, login and both portal frames.
    shell=embed('index.html')
    if not offline:
        shell=shell.replace("connect-src 'none'","connect-src 'self'")
        shell=shell.replace('Enter your account ID','Enter your account ID or email')
        shell=shell.replace('for="user-id">Account ID','for="user-id">Account ID or email')
        shell=shell.replace('maxlength="20" required autocapitalize="characters"','maxlength="160" required autocapitalize="none"')
    views={'index.html':embed('portal.html'),
           'management.html':embed('management.html')}
    transport=('\n'.join(text(name) for name in ('policy.js','web/offline.js','web/offline-academic.js',
               'web/offline-results.js','web/offline-staff.js')) if offline else text('web/server.js'))
    script='const offline='+json.dumps(offline)+';\nconst documents='+json.dumps(views).replace('<','\\u003c')+';\n'
    script+=text('web/account.js').replace('/* TRANSPORT */',transport).replace('/* AUTH */',text('web/signin.js'))
    script=script.replace('/* SESSION */',text('web/session.js'))
    script=script.replace('/* ACCOUNT_PAGES */',text('web/account-pages.js'))
    if '</script' in script.lower():
        raise ValueError('Unexpected script terminator')
    notices='\n'.join(text('assets/'+x+'-LICENSE.txt') for x in ('Inter','Lucide')).replace('--','- -')
    return shell.replace('<!-- AMS_ENTRY -->','<script>\n'+script+'\n</script>\n<!--\n'+notices+'\n-->')
