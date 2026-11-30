"""Build the Windows CDC client, preserve licenses and run without a device."""
import hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
from debug_client_licenses import collect_licenses

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'firmware-600/build/debug-client'

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='client-',dir=OUT)as folder:
        work=Path(folder);licenses=work/'licenses';components=collect_licenses(licenses)
        subprocess.run([sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onefile',
            '--windowed','--name','9288SDebug-PC','--distpath',str(OUT),'--workpath',str(work/'pyinstaller'),
            '--specpath',str(work),'--paths',str(ROOT/'debugger'),
            '--add-data',str(licenses)+os.pathsep+'licenses',str(ROOT/'debugger/run_gui.py')],check=True,cwd=ROOT)
        client=OUT/'9288SDebug-PC.exe';smoke=OUT/'frozen-gui-smoke.json'
        subprocess.run([str(client),'--smoke-test-report',str(smoke)],check=True,timeout=45,cwd=ROOT)
        report=json.loads(smoke.read_text(encoding='utf-8'))
        assert report['result']=='PASS' and report['serial_opened']is False and report['worker_stopped']is True
        # A rerun replaces individual notices; no recursive deletion of user paths.
        target=OUT/'licenses';target.mkdir(exist_ok=True)
        import shutil
        for path in licenses.rglob('*'):
            if path.is_file():
                dst=target/path.relative_to(licenses);dst.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(path,dst)
        report.update({'client_sha256':hashlib.sha256(client.read_bytes()).hexdigest(),
            'client_bytes':client.stat().st_size,'components':components,
            'identity':'BBK9288SDEBUG/1 KERNEL-20060802 EXPERIMENTAL'})
        (OUT/'client-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
        print('PASS frozen client, device-free GUI startup/shutdown',report['client_sha256'])

if __name__=='__main__':main()
