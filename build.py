"""Compile the local C project using source data and the bundled C33 toolchain."""
import argparse,datetime,hashlib,json,os,shutil,sys
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT/'vendor/python'))
sys.path.insert(0,str(ROOT/'tools'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out',type=Path,default=Path('build'))
    cli.add_argument('--jobs',type=int,default=4,choices=range(1,17),metavar='1-16')
    cli.add_argument('--verify-baseline',action='store_true',help='Require the tested R8 firmware bytes')
    args=cli.parse_args()
    if os.name!='nt':cli.error('The bundled C33 toolchain requires Windows.')
    out=args.out if args.out.is_absolute()else ROOT/args.out
    out=out.resolve()
    if out.exists():
        if args.out==Path('build'):
            out=ROOT/('build-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
        else:cli.error('Choose a fresh output directory with --out.')
    print('Build output '+str(out),flush=True)
    lock=json.loads((ROOT/'dependencies.lock.json').read_bytes())
    if sha(ROOT/'resources/portable.json')!=lock['resources']:raise ValueError('Resource manifest changed')
    for name,expected in lock['toolchain'].items():
        if sha(ROOT/'vendor/toolchain'/name)!=expected:raise ValueError('Toolchain changed '+name)
    from portable_build import build
    build(SimpleNamespace(resources=ROOT/'resources',manifest_sha256=lock['resources'],
          bin=ROOT/'vendor/toolchain/bin',out=out,jobs=args.jobs))
    report=json.loads((out/'development.json').read_bytes())
    assert report['compiled_C']==608 and report['external_bytes']==0
    from knl_format import validate_knl
    images={}
    for layout,expected in lock['expected_images'].items():
        source=out/layout/'guest-only.knl'
        data=source.read_bytes()
        validate_knl(data)
        actual=sha(source)
        if args.verify_baseline and actual!=expected:raise ValueError('R8 output differs '+layout)
        target=out/layout/'kernel.bin'
        shutil.copyfile(source,target)
        assert sha(target)==actual
        images[layout]={'file':target.relative_to(out).as_posix(),'bytes':len(data),'sha256':actual,
                        'matches_r8':actual==expected}
    imported={}
    for module in list(sys.modules.values()):
        location=getattr(module,'__file__',None)
        if location:
            file=Path(location).resolve()
            if file.is_relative_to(ROOT/'tools')and file.suffix=='.py':imported[file.name]=sha(file)
    proof=dict(result='PASS',compiled_C=608,external_bytes=0,images=images,
         imported_build_tools=imported,hardware_verified=False)
    (out/'BUILD-RESULT.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf8')
    print(json.dumps(images,indent=2),flush=True)
if __name__=='__main__':main()
