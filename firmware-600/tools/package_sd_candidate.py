"""Package the reviewed experimental candidate, sources and scoped reports."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile
from build_sd_candidate import BUILD_DIR,CANDIDATE_NAME

ROOT=Path(__file__).resolve().parents[1]


def main():
    build=BUILD_DIR;out=ROOT/'output';out.mkdir(exist_ok=True)
    name=CANDIDATE_NAME
    metadata=json.loads((build/f'{name}.json').read_text())
    kernel=(build/f'{name}.bin').read_bytes()
    assert hashlib.sha256(kernel).hexdigest()==metadata['output_sha256']
    for filename in ('sd-qemu-validation.json','usb-qemu-validation.json',f'{name}.qemu-validation.json','boot-qemu-validation.json'):
        assert json.loads((build/filename).read_text())['kernel_sha256']==metadata['output_sha256'],filename
    result=subprocess.run([sys.executable,'-m','unittest','discover','-s',str(ROOT/'tests'),'-v'],
                          capture_output=True,text=True)
    test_log=result.stdout+result.stderr
    (out/'sd-usb-unit-tests.txt').write_text(test_log,encoding='utf-8')
    if result.returncode:raise RuntimeError(test_log)
    files={}
    for filename in ('README.md','SD_EXPERIMENTAL.md','USB_EXPERIMENTAL.md','research/COMPATIBILITY.md',
                     'src/sd_bridge.c','src/usb_bridge.inc',
                     'tests/test_patch.py','tests/test_sd_candidate.py'):
        files[filename]=(ROOT/filename).read_bytes()
    for filename in ('patch_firmware.py','build_sd_candidate.py','verify_backlight_qemu.py',
                     'test_sd_candidate_qemu.py','test_usb_candidate_qemu.py','smoke_sd_boot_qemu.py','package_sd_candidate.py'):
        files[f'tools/{filename}']=(ROOT/'tools'/filename).read_bytes()
    outputs={f'{name}.bin':f'{name}.bin',f'{name}.json':f'{name}.json',
             f'{name}.qemu-validation.json':f'{name}.qemu-validation.json',
             'usb-qemu-validation.json':'usb-qemu-validation.json',
             'sd-qemu-validation.json':'sd-usb-filesystem-validation.json',
             'boot-qemu-validation.json':'sd-usb-boot-validation.json','boot-no-card.png':'sd-usb-boot.png'}
    for filename,dest in outputs.items():
        raw=(build/filename).read_bytes();(out/dest).write_bytes(raw)
        files[f'output/{dest}']=raw
    # Keep the baseline evidence separate from the candidate evidence.
    stock=ROOT/'build/boot-stock'
    for filename in ('boot-qemu-validation.json','boot-no-card.png'):
        raw=(stock/filename).read_bytes();dest=f'stock-{filename}'
        (out/dest).write_bytes(raw);files[f'output/{dest}']=raw
    comparison={'scope':'manual screenshot review: both kernels reached the same launcher after calibration',
                'A_file_io':'not accepted: A_ready=0 in both captured flows',
                'SD_and_USB_hardware':'not tested',
                'candidate_sha256':metadata['output_sha256'],
                'stock_sha256':metadata['source_sha256']}
    raw=(json.dumps(comparison,indent=2)+'\n').encode()
    (out/'sd-usb-boot-comparison.json').write_bytes(raw);files['output/sd-usb-boot-comparison.json']=raw
    files['output/sd-usb-unit-tests.txt']=test_log.encode('utf-8')
    sums=''.join(f'{hashlib.sha256(raw).hexdigest()}  firmware-600/{path}\n'for path,raw in sorted(files.items()))
    (out/'sd-usb-SHA256SUMS.txt').write_text(sums,encoding='utf-8')
    files['output/sd-usb-SHA256SUMS.txt']=sums.encode()
    archive=out/'9288s-tsw600-sd-usb-experimental.zip'
    with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9)as z:
        for path,raw in sorted(files.items()):
            info=zipfile.ZipInfo('firmware-600/'+path,date_time=(2026,11,30,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,raw,compresslevel=9)
    with zipfile.ZipFile(archive)as z:assert z.testzip()is None
    digest=hashlib.sha256(archive.read_bytes()).hexdigest()
    archive.with_suffix('.zip.sha256').write_text(f'{digest}  {archive.name}\n')
    print(f'PACKAGED {len(files)} files: {archive}\nSHA256 {digest}\nkernel {metadata["output_sha256"]}')


if __name__=='__main__':main()
