"""Bundle six-module recovery and prove fresh source-ZIP reproducibility."""
from pathlib import Path
import hashlib,json,os,re,shutil,subprocess,sys,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
import config

def sha(path):
    with Path(path).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def main():
    raise SystemExit("Historical local packager is archived; it required independent alpha/private receipts. See firmware-rebuild/archive/unsupported/README.md. Build the original C candidate with tools/build_system_c.py.")
if __name__=='__main__':main()
