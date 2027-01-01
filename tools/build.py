"""Create a self-contained demo and complete source ZIP in a new output directory."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.bundle import ROOT, render

TITLE='AMS-Phase-15'
HTML='AMS-Standalone.html'
LIST=ROOT/'tools'/'release-files.txt'


def files():
    assets={}
    for rel in LIST.read_text(encoding='utf-8').splitlines():
        path=ROOT/rel
        if (not path.is_file() or path.is_symlink() or ROOT not in path.resolve().parents
                or rel in assets or '..' in Path(rel).parts or rel.startswith(('/','.','data/'))
                or path.suffix in ('.zip','.sqlite3','.db','.pyc','.env')):
            raise ValueError('Unexpected or missing release path '+rel)
        assets[rel]=path.read_bytes()
    assets[HTML]=render(offline=True).encode()
    return assets


def verify(archive):
    with ZipFile(archive) as z:
        if z.testzip() is not None or len(z.namelist())!=len(set(z.namelist())):
            raise ValueError('Invalid archive')
        title=next((name for name in (TITLE,'AMS-Phase-14','AMS-Phase-13','AMS-Phase-12','AMS-Phase-11','AMS-Phase-10','AMS-Phase-9','AMS-Phase-7-Final')
                    if name+'/MANIFEST.json' in z.namelist()),TITLE)
        manifest=json.loads(z.read(title+'/MANIFEST.json'))
        expected={title+'/'+p for p in manifest['files']}|{title+'/MANIFEST.json'}
        if set(z.namelist())!=expected:
            raise ValueError('File list mismatch')
        for name,digest in manifest['files'].items():
            if hashlib.sha256(z.read(title+'/'+name)).hexdigest()!=digest:
                raise ValueError('Checksum mismatch for '+name)
        print('Verified',len(expected),'archive entries, including MANIFEST.json')


def build(out):
    content=files()
    meta={'release':'AMS 15','files':{p:hashlib.sha256(b).hexdigest() for p,b in sorted(content.items())}}
    content['MANIFEST.json']=(json.dumps(meta,indent=2)+'\n').encode()
    out.mkdir(parents=True,exist_ok=False)
    archive=out/(TITLE+'.zip')
    with ZipFile(archive,'x',compression=ZIP_DEFLATED,compresslevel=9) as z:
        for name,raw in sorted(content.items()):
            z.writestr(TITLE+'/'+name,raw)
    verify(archive)
    (out/HTML).write_bytes(content[HTML])
    for path in (archive,out/HTML):
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        (out/(path.name+'.sha256')).write_text(digest+'  '+path.name+'\n',encoding='ascii')
        print(path.name,path.stat().st_size,'bytes',digest)
    print(out.resolve())


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,help='A new directory for this build')
    parser.add_argument('--verify',type=Path,help='Verify an existing release ZIP without extracting')
    args=parser.parse_args()
    if args.verify:
        verify(args.verify)
    else:
        build(args.out or ROOT/'dist'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f'))
