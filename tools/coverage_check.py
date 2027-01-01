"""Run business-rule tests on a loopback server in the measured interpreter."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import sys
import threading

import coverage

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
MODULES=('catalogue','directory','registry','registration','assessment','reporting','notices','operations','security','app','actors','documents')


@contextmanager
def measured_server(folder,actors=False):
    import app,qa
    if actors:
        accounts=app.ActorAccounts(folder)
    app.init(folder)
    with app.ThreadingHTTPServer(('127.0.0.1',0),app.Handler) as server:
        server.folder=folder
        server.accounts=accounts if actors else app.Accounts(folder,app.ROLES)
        server.cookie_name='ams_session_'+str(server.server_port)
        server.home=b''
        worker=threading.Thread(target=server.serve_forever,daemon=True)
        worker.start()
        try:
            url='http://127.0.0.1:'+str(server.server_port)
            if not actors:
                qa.initialize(url)
            yield url
        finally:
            server.shutdown()
            worker.join()


def measure(base):
    files=[str(ROOT/(name+'.py')) for name in MODULES]
    cov=coverage.Coverage(data_file=None,include=files,config_file=False)
    with cov.collect():
        import test_registry,test_registration,test_assessment,test_reporting,test_management,verify,test_actors
        test_assessment.boundaries()
        test_assessment.upgrade(base/'upgrade')
        test_registration.upgrade(base/'terms')
        test_registry.upgrade_v1(base/'structure')
        for key,run in [('registry',test_registry.boundaries),('rules',test_registration.schedule_and_rules),
                        ('plans',test_registration.approvals),('grading',test_assessment.workflows),
                        ('management',test_management.endpoints),('support',verify.independent_edits)]:
            with measured_server(base/key) as url:
                run(url)
        with measured_server(base/'reports') as url:
            test_reporting.workflows(url,base/'reports')
        with measured_server(base/'actors',True) as url:
            for actor in test_actors.ROLES:
                test_actors.choose(url,actor)
    results={}
    for name,file in zip(MODULES,files):
        _,lines,_,missing,_=cov.analysis2(file)
        results[name]=dict(statements=len(lines),covered=len(lines)-len(missing))
    total=sum(r['statements'] for r in results.values())
    covered=sum(r['covered'] for r in results.values())
    return dict(percent=round(100*covered/total,2),statements=total,covered=covered,modules=results)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    with TemporaryDirectory() as folder:
        result=measure(Path(folder))
        print(json.dumps(result))
        if args.output:
            args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
        if result['percent']<70:
            raise SystemExit('Below the 70% target')
