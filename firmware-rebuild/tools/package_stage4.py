"""Snapshot the ongoing whole-system C effort with a fresh archive rebuild."""
from pathlib import Path
import argparse,json,os,re,shutil,subprocess,sys,tempfile,uuid,zipfile
from package_stage2 import ROOT,sha,read,config

def run_unittests(source,env,log):
    """Always preserve captured output before checking the return code."""
    result=subprocess.run([sys.executable,'-m','unittest','discover','-s','firmware-rebuild/tests','-v'],cwd=source,
        env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=False)
    Path(log).write_bytes(result.stdout)
    print('Fresh unittest output: '+str(log),flush=True)
    result.check_returncode()
    return result.stdout.decode('utf-8',errors='replace')

def promote_package(staged,published,publish_repository=None):
    """Keep the accepted directory intact until every new check has passed."""
    repository=Path(publish_repository or ROOT).resolve()
    parent=(repository.parents[1]/'local').resolve();base=(repository/'firmware-rebuild/build').resolve()
    assert published.resolve()==parent/'9288S-System-C-progress'
    assert staged.resolve().is_relative_to(base) and staged.is_dir()
    assert read(staged/'CURRENT-VALIDATION-STATUS.json')['result']=='PASS_DEVELOPMENT_SNAPSHOT'
    for directory in (staged,published):
        if directory.exists():
            for path in (directory,*directory.rglob('*')):
                assert not path.is_symlink() and not(path.stat().st_file_attributes&0x400 if hasattr(path.stat(),'st_file_attributes')else False)
                assert '.git'not in path.relative_to(directory).parts
    backup=None
    if published.exists():
        old=read(published/'CURRENT-VALIDATION-STATUS.json')['kernel_sha256']
        backup=parent/(published.name+'-previous-'+old[:12]+'-'+uuid.uuid4().hex[:8])
        assert backup.parent.resolve()==parent and not backup.exists()
        os.replace(published,backup)
    try:os.replace(staged,published)
    except BaseException:
        if backup is not None:os.replace(backup,published)
        raise
    return backup

def main():
    raise SystemExit("Historical local packager is archived; it required independent alpha/private receipts. See firmware-rebuild/archive/unsupported/README.md. Build the original C candidate with tools/build_system_c.py.")
if __name__=='__main__':main()
