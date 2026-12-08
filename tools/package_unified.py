"""Package one automatically selected kernel, its source and exact-build evidence."""
import hashlib,json,subprocess,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'firmware-600/tools'))
from build_sd_candidate import BUILD_DIR,CANDIDATE_NAME
from patch_firmware import validate_knl

def main():
    version=(ROOT/'VERSION').read_text().strip()
    out=ROOT/'dist'/('v'+version);out.mkdir(parents=True,exist_ok=True)
    archive=f'BBK9288S-kernel-v{version}.zip'
    binary=BUILD_DIR/(CANDIDATE_NAME+'.bin')
    expected={archive,binary.name,'9288SDebug-PC.exe','SHA256SUMS.txt'}
    stale={p.name for p in out.iterdir()if p.is_file()}-expected
    if stale:raise ValueError(f'release folder contains unrelated or old board-specific files: {stale}')
    validate_knl(binary.read_bytes());digest=hashlib.sha256(binary.read_bytes()).hexdigest()
    meta=json.loads(binary.with_suffix('.json').read_text())
    assert meta['target']=='auto' and meta['output_sha256']==digest
    assert meta['backlight_levels']=={'native_fallback':2,'known_tsw600_loader':3}
    spec=(ROOT/'firmware-600/research/TSW600_LOADER_SIGNATURE.json').read_bytes()
    assert hashlib.sha256(spec).hexdigest()==meta['signature_spec_sha256']
    sources=subprocess.check_output(['git','-c',f'safe.directory={ROOT.as_posix()}',
                                     'ls-files','-z'],cwd=ROOT).decode('utf-8').split('\0')
    files={f'source/{name}':(ROOT/name).read_bytes()for name in sources if name}
    reports=[CANDIDATE_NAME+'.json','sd-qemu-validation.json','usb-qemu-validation.json',
        'model-backlight-validation.json','unified-model-validation.json','bootstrap-alignment-validation.json',
        'debug-qemu-validation.json','debug-idle-qemu-validation.json','debug-files-qemu-validation.json',
        'shutdown-qemu-validation.json','calibration-qemu-validation.json','disk-reconnect-qemu-validation.json',
        'manager-qemu-validation.json']
    for name in reports:
        raw=(BUILD_DIR/name).read_bytes();report=json.loads(raw)
        assert report.get('kernel_sha256',report.get('output_sha256'))==digest,name
        if name=='debug-files-qemu-validation.json':
            assert report['caps']==511 and report['app_refresh']['registered_icon_verified']
            assert report['app_refresh']['added']['after_total']==1
            assert report['app_refresh']['removed']['after_total']==0
        files['reports/'+name]=raw
    for board in ('native','600'):
        name=f'manager-{board}-validation.json'
        raw=(ROOT/'evidence'/name).read_bytes();report=json.loads(raw)
        assert report['kernel_sha256']==digest and len(report['cases'])==6,name
        assert report['entry'].startswith('system launcher resource-manager builtin record at 0x021e8a0c'),name
        assert report['time_setup']['native_returned'] is True,name
        files['local-boot-evidence/'+name]=raw
    for name in ('manager-main.png','manager-actions.png','manager-name-dialog.png'):
        files['local-boot-evidence/'+name]=(ROOT/'evidence'/name).read_bytes()
    for name in ('unified-native-boot.json','unified-600-boot.json'):
        raw=(ROOT/'evidence'/name).read_bytes()
        assert json.loads(raw)['kernel_sha256']==digest,name
        files['local-boot-evidence/'+name]=raw
    for name in ('unified-native-boot.png','unified-600-boot.png'):
        files['local-boot-evidence/'+name]=(ROOT/'evidence'/name).read_bytes()
    for name in ('disk-task-native-validation.json','disk-task-600-validation.json'):
        raw=(ROOT/'evidence'/name).read_bytes();report=json.loads(raw)
        assert report['kernel_sha256']==digest and report['expect_stall'] is False,name
        assert report.get('expect_suspend_stall') is False,name
        assert len(report['cases'])==7 and all(c['resume_alone_reached_detector'] for c in report['cases']),name
        assert report['cases'][-1]['fresh_attach_entries']==1,name
        assert report['cold_first_entry']['native_controller_reinitialized'] is False,name
        assert report['cold_first_entry']['clock_and_irq_preserved'] is True,name
        files['local-boot-evidence/'+name]=raw
    raw=(ROOT/'evidence/debug-runtime-validation.json').read_bytes()
    assert json.loads(raw)['kernel_sha256']==digest
    assert len(json.loads(raw)['cases'])==6
    assert len(json.loads(raw)['touch'])==4
    assert len(json.loads(raw)['escape_file_dialogs'])==3
    assert all(c['fixed_route']=='validated active main; native IDCANCEL=2' for c in json.loads(raw)['escape_file_dialogs'])
    assert len(json.loads(raw)['file_dialog_touch'])==1
    assert json.loads(raw)['file_dialog_touch'][0]['native_return']==2
    assert json.loads(raw)['touch_reentry_limit']['status']=='not accepted; physical device pending'
    files['local-boot-evidence/debug-runtime-validation.json']=raw
    files['local-boot-evidence/usb-mode-menu.png']=(ROOT/'evidence/usb-mode-menu.png').read_bytes()
    client_dir=ROOT/'firmware-600/build/debug-client'
    client=(client_dir/'9288SDebug-PC.exe').read_bytes()
    report=json.loads((client_dir/'client-validation.json').read_text())
    assert report['result']=='PASS' and report['serial_opened']is False
    assert report['touch_bindings_queue_mapping_focus_release']=='PASS'
    assert report['app_refresh_capability_gates']=='PASS'
    assert report['client_sha256']==hashlib.sha256(client).hexdigest()
    files['pc/9288SDebug-PC.exe']=client
    (out/'9288SDebug-PC.exe').write_bytes(client)
    files['reports/client-validation.json']=(client_dir/'client-validation.json').read_bytes()
    for name in ('LICENSE','requirements.txt','requirements-build.txt'):
        files['pc/'+name]=(ROOT/'debugger'/name).read_bytes()
    for record in report['components']['files']:
        path=record['path'];raw=(client_dir/'licenses'/path).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==record['sha256'],path
        files['pc/licenses/'+path]=raw
    files['pc/licenses/BUILD-COMPONENTS.json']=(client_dir/'licenses/BUILD-COMPONENTS.json').read_bytes()
    files['USB_DEBUG.md']=(ROOT/'USB_DEBUG.md').read_bytes()
    files['FILE_MANAGER.md']=(ROOT/'FILE_MANAGER.md').read_bytes()
    files['INSTRUCTIONS.md']=(ROOT/'MODEL_SELECTION.md').read_bytes()
    files[binary.name]=binary.read_bytes();(out/binary.name).write_bytes(binary.read_bytes())
    with zipfile.ZipFile(out/archive,'w',zipfile.ZIP_DEFLATED,compresslevel=9)as z:
        for name,raw in sorted(files.items()):
            info=zipfile.ZipInfo(name,(2026,11,30,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,raw,compresslevel=9)
    with zipfile.ZipFile(out/archive)as z:
        assert z.testzip()is None
        firmware=[n for n in z.namelist()if n.endswith('.bin')]
        assert firmware==[binary.name],firmware
    sums=''.join(f'{hashlib.sha256((out/name).read_bytes()).hexdigest()}  {name}\n'for name in (archive,binary.name,'9288SDebug-PC.exe'))
    (out/'SHA256SUMS.txt').write_text(sums,encoding='utf-8',newline='\n')
    print(sums)

if __name__=='__main__':main()
