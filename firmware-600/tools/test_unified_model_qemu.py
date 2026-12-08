"""Execute one kernel on both captured-600 and unrecognized-loader fixtures.

This is CPU/ABI/MMIO component verification. No physical 9288S has been
tested. Captured loader bytes are injected; storage, RTOS and GUI are fixtures.
"""
import hashlib,json,struct
import config
from build_sd_candidate import BUILD_DIR,CANDIDATE_NAME,STATE,EXT,SD_NEW,SD_START,RESERVE
from model_fixture import inject_loader,signature
from verify_model_backlight_qemu import Guest
from test_sd_candidate_qemu import fat16_fixture,RET,DATA
from patch_firmware import words

def main():
    image=BUILD_DIR/(CANDIDATE_NAME+'.bin')
    meta=json.loads(image.with_suffix('.json').read_text());syms={k:int(v,16)for k,v in meta['symbols'].items()}
    records=[]
    reference=BUILD_DIR/'reference-native-for-unified.bin';reference.write_bytes(config.SOURCE.read_bytes())
    for matched in (False,True):
        g=Guest(image);ref=Guest(reference)
        try:
            r=g.r
            if matched:inject_loader(r)
            g.call(int(meta['bootstrap'],16),stop=0x200468a)
            # Run the actual patched startup call. Intercept only the original
            # IRAM copier to check forwarding and avoid starting the RTOS.
            original_copy=0x2004768
            assert r.command(f'Z0,{original_copy:x},2')=='OK'
            forwarded=[]
            def copy(reg):
                assert reg[6:10]==[0x10,0x2001b98,0x14e,0]
                forwarded.append(tuple(reg[6:10]));return 0
            g.call(0x20046ca,(0x10,0x2001b98,0x14e,0),stop=0x20046d0,handlers={original_copy:copy})
            assert r.command(f'z0,{original_copy:x},2')=='OK'
            assert len(forwarded)==1
            expected_board=2 if matched else 1
            assert g.call(syms['board_kind'])==expected_board
            expected_model='BBK V600' if matched else 'BBK 9288S'
            info_prefix=('机型：'+expected_model+'\r\n系统版本：\r\n'+meta['release_tag']+'\r\n\r\n').encode('gbk')
            original=config.SOURCE.read_bytes();at=0x216d68+64
            expected_info=info_prefix+original[at:original.index(0,at)]+b'\0'
            info_address=syms['system_info_text']
            actual_info=r.read(info_address,len(expected_info))
            assert actual_info==expected_info,(actual_info[:120],expected_info[:120],next((i for i,(a,b) in enumerate(zip(actual_info,expected_info))if a!=b),None),len(actual_info),len(expected_info))
            assert len(expected_info)<=meta['system_info']['text_capacity']
            records.append({'known_600_fixture':matched,'early_startup':'detected before forwarding original IRAM copy'})
            records[-1]['system_info']={'model':expected_model,'release_tag':meta['release_tag'],'native_description_retained':True}
            if not matched:
                # A late heap image must not change a choice made at startup.
                inject_loader(r)
                assert g.call(syms['board_signature_matches'])==1
                assert g.call(syms['board_kind'])==1
                assert r.read(info_address,len(expected_info))==expected_info
                records.append({'known_600_fixture':False,'late_signature':'cached native fallback retained'})
            else:
                spec=signature()
                # Every instruction window and both ends of the vector table
                # contribute to the match, not just one pointer or hash.
                addresses=[0x2600000,0x26000fc]+[int(w['address'],16)for w in spec['code_windows']]
                for address in addresses:
                    saved=r.read(address);r.write(address,bytes([saved[0]^1]))
                    assert g.call(syms['board_signature_matches'])==0
                    assert g.call(syms['board_kind'])==2,'cached board changed after heap reuse'
                    assert r.read(info_address,len(expected_info))==expected_info
                    r.write(address,saved)
                    assert g.call(syms['board_signature_matches'])==1
                    records.append({'known_600_fixture':True,'mismatch_at':hex(address),'rejected':True,'cached_board_retained':True})
            # Cross-check the same unified binary's unknown/native branch
            # against the actual original 9288S GPIO routines.
            if not matched:
                ports=(0x300f46,0x300f47,0x300021,0x300049,0x402d9,0x402da)
                for seed in (0,255,85,170):
                    g.seed(seed);ref.seed(seed)
                    g.call(0x2008412);ref.call(0x2008412)
                    assert g.pins()==ref.pins()
                    for mode in (1,0,255,256):
                        g.call(0x2008428,(mode,));ref.call(0x2008428,(mode,))
                        assert g.pins()==ref.pins()
                        assert g.call(0x200844a)==ref.call(0x200844a)
                        records.append({'known_600_fixture':False,'GPIO_seed':seed,'mode':mode,'matches_original_9288s':True})
                # A pin pattern that looks like an inserted SD card must not
                # enable any 600 operation on an unrecognized board.
                r.write(0x300f46,b'\0')
                before={p:r.read(p)for p in ports}
                assert g.call(syms['mount_b'])==0xffffffff
                assert all(r.read(p)==v for p,v in before.items())
                assert r.read(STATE+548,4)==bytes(4)
                records.append({'known_600_fixture':False,'B_mount':'rejected without SD setup despite card GPIO low'})
            # Real native BOT class-request dispatch chooses LUN count from
            # the cached model. USB setup memory is a controlled fixture.
            fifo=0x2083a5e
            assert r.command(f'Z0,{fifo:x},2')=='OK'
            if not matched:
                # New lifecycle hooks must leave native-fallback bridge state
                # alone, and reproduce the original controller initialization.
                sentinel=bytes([0xa5])*40
                r.write(STATE+560,sentinel)
                assert ref.r.command(f'Z0,{fifo:x},2')=='OK'
                ref.call(0x2042946,stop=0x204294c,handlers={fifo:lambda _:0})
            g.call(0x2042946,stop=0x204294c,handlers={fifo:lambda _:0})
            if not matched:
                assert r.read(STATE+560,40)==sentinel
                for address,size in ((0x2268200,16),(0x2308c08,4),(0x2308c31,8),(0x2308dc8,3)):
                    assert r.read(address,size)==ref.r.read(address,size)
                r.write(STATE+560,bytes(40))
            assert r.command(f'z0,{fifo:x},2')=='OK'
            records.append({'known_600_fixture':matched,'USB_menu_entry':'actual native call; fallback compared with original'})
            g.call(0x2085992)
            r.write(0x1000030,b'\xa1\xfe');r.write(0x1000032,bytes(4))
            r.write(0x1000036,b'\1\0');r.write(0x2308c54,b'\2');r.write(0x2308c69,b'\0')
            assert g.call(0x2085db8)==0
            assert r.read(0x2308c7c)==bytes([int(matched)])
            records.append({'known_600_fixture':matched,'GET_MAX_LUN':int(matched)})
            if not matched:
                raw=struct.pack('<4sIIBBB',b'USBC',1,0,0x80,1,6)+bytes(16)
                r.write(0x2308d8c,raw);r.write(0x2308c38,b'\0');r.write(0x2308c32,b'\2\2')
                r.write(0x2318dec,b'\0');g.call(syms['usb_decode_cbw'])
                assert r.read(0x2308c32)==b'\3'
                records.append({'known_600_fixture':False,'CBW_LUN1':'rejected by original native decoder'})
                # Test the actual original FAT engine through unified A
                # wrappers; only sector I/O and semaphores are substituted.
                r.write(RET,words(0x0640))
                for addr in (0x209331c,0x2093274,0x20803f6):r.write(addr,words(0x6c04,0x0640))
                g.call(0x2004772);g.call(0x209727a,(EXT+RESERVE-1,0x26fffff))
                r.a_disk=fat16_fixture();r.a_disk[224*512:224*512+12]=b'native A OK!'
                disk=fat16_fixture()
                for addr in (0x2081e62,0x2081ec0):assert r.command(f'Z0,{addr:x},2')=='OK'
                def filecall(name,*args):return r.invoke4(syms[name],args,disk=disk)[0]
                assert filecall('fs_22')==0
                r.write(DATA,b'A:\\TEST.TXT\0rb\0')
                fd=filecall('fs_0',DATA,DATA+12);assert fd
                assert filecall('fs_2',DATA+0x100,1,12,fd)==12
                assert r.read(DATA+0x100,12)==b'native A OK!'
                assert filecall('fs_1',fd)==0
                r.write(DATA,b'B:\\TEST.TXT\0rb\0')
                assert filecall('fs_0',DATA,DATA+12)==0
                assert r.read(STATE,4)==bytes(4) and r.read(STATE+548,4)==bytes(4)
                records.append({'known_600_fixture':False,'files':'native A init/open/read/close succeeds; B rejected'})
                # Every actual key/status-bar block cycles only 0/1 in the
                # same binary when the early matcher selected native fallback.
                notifications=[]
                r.write(0x2380668,struct.pack('<I',0x1234))
                assert r.command('Z0,2038024,2')=='OK'
                def notify(reg):notifications.append(tuple(reg[6:10]));return 0
                for start,end,name in meta['light_cycle_blocks']:
                    if name=='light_timeout':continue
                    g.call(0x2008428,(0,))
                    for level in (1,0,1,0):
                        g.call(int(start,16),stop=int(end,16),handlers={0x2038024:notify})
                        assert g.call(syms['light_level'])==level
                        records.append({'known_600_fixture':False,'UI_block':start,'level':level})
        finally:
            ref.close();g.close()
    report={'scope':__doc__,'kernel_sha256':meta['output_sha256'],
        'signature_source_sha256':meta['signature_source_sha256'],
        'qemu_sha256':hashlib.sha256(config.QEMU.read_bytes()).hexdigest(),'cases':records}
    (BUILD_DIR/'unified-model-validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(f'PASS {len(records)} unified model operations; early detection/cache, strict rejection, native GPIO/UI, A files, SD/USB gating')

if __name__=='__main__':main()
