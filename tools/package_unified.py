"""Package one automatically selected kernel, its source and exact-build evidence."""
import hashlib,json,subprocess,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'firmware-600/tools'))
from build_sd_candidate import BUILD_DIR,CANDIDATE_NAME
from patch_firmware import validate_knl
from firmware_version import resolve_version

def main():
    version_info=resolve_version(ROOT);version=version_info['version']
    out=ROOT/'dist'/('v'+version);out.mkdir(parents=True,exist_ok=True)
    archive=f'BBK9288S-kernel-v{version}.zip'
    binary=BUILD_DIR/(CANDIDATE_NAME+'.bin')
    expected={archive,binary.name,'9288SDebug-PC.exe','SHA256SUMS.txt'}
    stale={p.name for p in out.iterdir()if p.is_file()}-expected
    if stale:raise ValueError(f'release folder contains unrelated or old board-specific files: {stale}')
    validate_knl(binary.read_bytes());digest=hashlib.sha256(binary.read_bytes()).hexdigest()
    meta=json.loads(binary.with_suffix('.json').read_text())
    assert meta['target']=='auto' and meta['output_sha256']==digest
    assert meta['release_tag']==version_info['tag'],'rebuild firmware for this tag before packaging'
    assert meta['backlight_levels']=={'native_fallback':2,'known_tsw600_loader':3}
    spec=(ROOT/'firmware-600/research/TSW600_LOADER_SIGNATURE.json').read_bytes()
    assert hashlib.sha256(spec).hexdigest()==meta['signature_spec_sha256']
    sources=subprocess.check_output(['git','-c',f'safe.directory={ROOT.as_posix()}',
                                     'ls-files','-z'],cwd=ROOT).decode('utf-8').split('\0')
    files={f'source/{name}':(ROOT/name).read_bytes()for name in sources if name}
    # A tagged CI build takes its version from GitHub. Pin that effective
    # version in the source archive so an offline rebuild needs no CI env/Git.
    files['source/VERSION']=(version+'\n').encode('ascii')
    reports=[CANDIDATE_NAME+'.json','sd-qemu-validation.json','usb-qemu-validation.json',
        'model-backlight-validation.json','unified-model-validation.json','bootstrap-alignment-validation.json',
        'debug-qemu-validation.json','debug-idle-qemu-validation.json','debug-files-qemu-validation.json',
        'shutdown-qemu-validation.json','calibration-qemu-validation.json','disk-reconnect-qemu-validation.json',
        'manager-qemu-validation.json','task-manager-qemu-validation.json','runtime-settings-qemu-validation.json']
    for name in reports:
        raw=(BUILD_DIR/name).read_bytes();report=json.loads(raw)
        assert report.get('kernel_sha256',report.get('output_sha256'))==digest,name
        if name=='debug-files-qemu-validation.json':
            assert report['caps']==511 and report['app_refresh']['registered_icon_verified']
            assert report['app_refresh']['added']['after_total']==1
            assert report['app_refresh']['removed']['after_total']==0
        files['reports/'+name]=raw
    for board in ('native','600'):
        name=f'runtime-settings-{board}-validation.json'
        raw=(ROOT/'evidence'/name).read_bytes();report=json.loads(raw)
        assert report['kernel_sha256']==digest and len(report['cases'])==9,name
        assert report['model']==('BBK 9288S' if board=='native' else 'BBK V600'),name
        metrics=report['button_text_metrics'];assert len(metrics)==8,name
        assert all(m['font_height']==12 and m['text'][0]+12<=m['client'][0] and m['text'][1]+10<=m['client'][1] for m in metrics),name
        assert report['caption_and_speaker_DC_pool_restored'] and report['fixed_music_seconds']==3,name
        assert report['display_header_art']['native_painted'] and report['display_mode_dropdown_and_preview_icon'],name
        assert report['music_header_art']['native_painted'] and report['music_header_art']['decorative'],name
        assert report['caption_glyph_y']=={'display':[4,15],'music':[4,15]} and report['filename_and_speaker_center_aligned'],name
        assert report['speaker_icon_touch_preview_calls'][0]=='0x2087cd8' and report['speaker_icon_touch_preview_calls'][-1]=='0x208815e',name
        files['local-boot-evidence/'+name]=raw
        name=f'theme-{board}-validation.json'
        raw=(ROOT/'evidence'/name).read_bytes();report=json.loads(raw)
        assert report['kernel_sha256']==digest and len(report['cases'])==7,name
        assert report['model']==('BBK 9288S'if board=='native'else'BBK V600'),name
        assert report['font_and_dc_pool_restored'] and report['statusbar_themed'],name
        assert report['status_icons_pixel_exact'] and len(report['clock_cases'])==5,name
        assert [v['level']for v in report['status_icon_levels']]==list(range(2 if board=='native'else 3)),name
        assert all(v['white_inset']is False for v in report['clock_cases']),name
        assert report['status_panel_flush']=='native MemToScreen, screen rectangle 0,220..159,239',name
        assert report['button_font_height']==12 and len(report['button_glyph_bounds'])==2,name
        for bounds in report['button_glyph_bounds']:
            assert abs(sum(bounds['glyph_y'])/2-(sum(bounds['button_y'])-1)/2)<=1,name
        files['local-boot-evidence/'+name]=raw
        for name in (f'settings-{board}.png',f'music-{board}.png',f'boot-picture-{board}.png',f'boot-gif-first-{board}.png',f'boot-gif-next-{board}.png'):
            files['local-boot-evidence/'+name]=(ROOT/'evidence'/name).read_bytes()
        name=f'task-manager-{board}-validation.json'
        raw=(ROOT/'evidence'/name).read_bytes();report=json.loads(raw)
        assert report['kernel_sha256']==digest and len(report['cases'])==7,name
        assert 'ordinary native time-setup application handles WM_CLOSE and returns after cleanup' in report['cases'],name
        files['local-boot-evidence/'+name]=raw
        name=f'system-info-{board}-validation.json'
        raw=(ROOT/'evidence'/name).read_bytes();report=json.loads(raw)
        assert report['kernel_sha256']==digest and report['release_tag']==version_info['tag'],name
        assert report['model']==('BBK 9288S' if board=='native' else 'BBK V600'),name
        files['local-boot-evidence/'+name]=raw
        name=f'system-info-{board}.png'
        files['local-boot-evidence/'+name]=(ROOT/'evidence'/name).read_bytes()
        name=f'manager-{board}-validation.json'
        raw=(ROOT/'evidence'/name).read_bytes();report=json.loads(raw)
        assert report['kernel_sha256']==digest and len(report['cases'])==6,name
        assert report['entry'].startswith('system launcher resource-manager builtin record at '),name
        assert report['entry_slot']==meta['task_manager']['resource_manager_slot'],name
        assert report['time_setup']['native_returned'] is True,name
        assert report['font_and_dc_pool_restored'] and report['caption_glyph_y']==[4,15],name
        assert report['dialog_caption_glyph_y']==[52,63] and len(report['list_checks'])==9,name
        metrics=report['button_text_metrics'];assert len(metrics)==10,name
        assert all(m['font_height']==12 and m['text'][0]+12<=m['client'][0] and m['text'][1]+10<=m['client'][1] for m in metrics),name
        files['local-boot-evidence/'+name]=raw
    for name in ('task-manager-tools.png','task-manager-background.png','task-manager-system.png','task-manager-applications.png','task-manager-after-stop.png','manager-main.png','manager-actions.png','manager-name-dialog.png','manager-more-actions.png','manager-long-names.png','manager-multi-selected.png','manager-created-folder.png','manager-empty-folder.png'):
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
    files['TASK_MANAGER.md']=(ROOT/'TASK_MANAGER.md').read_bytes()
    files['THEME.md']=(ROOT/'THEME.md').read_bytes()
    for name in ('theme-start-menu.png','theme-desktop.png','theme-buttons-normal.png','theme-buttons-pressed.png','theme-buttons-disabled.png','theme-time-setup.png','theme-icons.png','theme-status-preview.png','theme-clock-24h.png','theme-clock-12h-AM.png','theme-clock-12h-PM.png','theme-status-light-0.png','theme-status-light-1.png','theme-status-light-2.png'):
        files['local-boot-evidence/'+name]=(ROOT/'evidence'/name).read_bytes()
    files['SETTINGS.md']=(ROOT/'SETTINGS.md').read_bytes()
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
