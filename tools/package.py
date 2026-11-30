"""Package only tracked source and verified outputs; never include .deps or NAND."""
import hashlib, json, subprocess, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
KERNEL=ROOT.name.endswith('-kernel')
NAME='kernel-9288s-tsw600-sd-usb-experimental'
def main():
    out=ROOT/'dist';out.mkdir(exist_ok=True)
    sources=subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode('utf-8').split('\0')
    files={f'source/{n}':(ROOT/n).read_bytes() for n in sources if n}
    if KERNEL:
        build=ROOT/'firmware-600/build/sd-usb-candidate'
        binary=build/(NAME+'.bin');digest=hashlib.sha256(binary.read_bytes()).hexdigest()
        assert digest=='078c62b8e1cef83e6582ad726d8c7133b36c5c59c2106853cc1e1acd5f445dc1',digest
        reportnames=[NAME+'.json',NAME+'.qemu-validation.json','sd-qemu-validation.json','usb-qemu-validation.json']
        for name in reportnames:
            data=(build/name).read_bytes();report=json.loads(data)
            assert report.get('kernel_sha256',report.get('output_sha256'))==digest,name
            files['reports/'+name]=data
        files[binary.name]=binary.read_bytes()
        for p in (ROOT/'evidence').glob('*'):files['evidence/'+p.name]=p.read_bytes()
        archive='BBK9288S-kernel-v0.1.0-alpha.1.zip'
    else:
        build=ROOT/'build/hello';binary=build/'Hello9288S.exe'
        report=json.loads((build/'build-report.json').read_text())
        check=json.loads((build/'qemu-validation.json').read_text())
        digest=hashlib.sha256(binary.read_bytes()).hexdigest()
        assert digest==report['d300_sha256']==check['d300_sha256']
        for name in ('Hello9288S.exe','hello.elf','hello.bin','build-report.json','qemu-validation.json'):
            files['example/'+name]=(build/name).read_bytes()
        archive='BBK9288S-sdk-v0.1.0-alpha.1.zip'
    (out/binary.name).write_bytes(binary.read_bytes())
    with zipfile.ZipFile(out/archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,raw in sorted(files.items()):
            info=zipfile.ZipInfo(name,(2026,11,30,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,raw,compresslevel=9)
    with zipfile.ZipFile(out/archive) as z:assert z.testzip() is None
    sums=''.join(f'{hashlib.sha256((out/name).read_bytes()).hexdigest()}  {name}\n' for name in (archive,binary.name))
    (out/'SHA256SUMS.txt').write_text(sums,encoding='utf-8',newline='\n')
    print(sums)
if __name__=='__main__':main()
