"""Run native SRAM powerdown up to SLP, including the late GPIO reset.

No physical power rail, LCD optics or charger acceptance is simulated.
Peripheral software state starts idle; native SRAM/MMIO code runs.
"""
import hashlib,json,struct
from build_sd_candidate import BUILD_DIR,CANDIDATE_NAME,STATE
from model_fixture import inject_loader
from verify_model_backlight_qemu import Guest
from test_sd_candidate_qemu import DATA
from patch_firmware import load


def main():
    image=BUILD_DIR/(CANDIDATE_NAME+'.bin');m=json.loads(image.with_suffix('.json').read_text())
    s={k:int(v,16)for k,v in m['symbols'].items()};records=[]
    for matched in (False,True):
        g=Guest(image);r=g.r
        try:
            if matched:inject_loader(r)
            g.call(int(m['bootstrap'],16),stop=0x200468a)
            r.write(0x40270,bytes(16));r.write(0x402a0,bytes(8))
            r.write(DATA+256,b'copy');g.call(s['early_startup'],(DATA,DATA+256,4,0))
            assert r.read(DATA,4)==b'copy'
            src=int(m['shutdown']['600_source'],16)if matched else 0x2000e54
            end=int(m['shutdown']['600_end'],16)if matched else 0x2144
            assert r.read(0x2008726,6)==load(6,src)
            assert r.read(0x200872c,6)==load(7,end)
            # Run the actual powerdown copy setup and word loop, not a test
            # memcpy. SRAM layout and all original instruction PCs stay fixed.
            g.call(0x2008726,stop=0x2008746)
            assert r.read(0x1400,end-0x1400)==r.read(src,end-0x1400)
            # The original SRAM image itself remains pristine for 9288S.
            if not matched:
                from config import SOURCE
                original=SOURCE.read_bytes()[64+0xe54:64+0x1b98]
                assert r.read(0x1400,len(original))==original
            notify=0x2038024;assert r.command(f'Z0,{notify:x},2')=='OK'
            handlers={notify:lambda _:0}
            # Four seeds and both power states cover both on levels and off.
            for seed in (0,0x55,0xaa,0xff):
                for usb in (0,0x80):
                    for level in (0,1,2)if matched else(0,1):
                        # Restore native SRAM after each case: its prologue
                        # updates internal vectors and scratch words itself.
                        g.call(0x2008726,stop=0x2008746)
                        g.seed(seed);g.call(0x2008412)
                        r.write(0x1000022,bytes([usb]))
                        g.call(s['light_display'],(level,),handlers=handlers)
                        # Record the bug's original late F46 store in exactly
                        # the same native code, then restore the 600 template.
                        if matched and level==1 and not seed and not usb:
                            r.write(0x1400,r.read(0x2000e54,0xd44))
                            g.call(0x1584,(0,),stop=0x1cb4,handlers=handlers)
                            assert r.read(0x300f46)[0]==0
                            assert g.call(s['light_level'])==1,'old SRAM image did not reproduce backlight-on'
                            records.append({'old_600_shutdown':'F46=0; level1 remains on at native SLP'})
                            g.call(0x2008726,stop=0x2008746)
                            g.call(s['light_display'],(level,),handlers=handlers)
                        # No actual SLP/wake is claimed. Observe all the GPIO
                        # writes before the first native sleep instruction.
                        g.call(0x1584,(0,),stop=0x1cb4,handlers=handlers)
                        pins=g.pins()
                        assert r.read(0x402d9)[0]&8,'P2.3 did not switch off'
                        if matched:assert r.read(0x300f46)[0]==0x10,pins
                        else:assert r.read(0x300f46)[0]==0,pins
                        assert g.call(s['light_level'])==0,(matched,seed,usb,level,pins)
                        records.append({'model':'600'if matched else'9288S','seed':seed,'usb':usb,
                                        'start_level':level,'at_native_SLP':'backlight off','pins':pins})
            assert r.command(f'z0,{notify:x},2')=='OK'
        finally:g.close()
    report={'scope':__doc__,'kernel_sha256':hashlib.sha256(image.read_bytes()).hexdigest(),
            'cases':records,'physical_device':False,'fixtures':'GUI notifications return 0; native peripheral state starts idle; no real SLP/wake or USB wire'}
    (BUILD_DIR/'shutdown-qemu-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(f'PASS {len(records)} shutdown cases: old 600 bug reproduced; native SRAM reaches SLP with both backlight controls off')


if __name__=='__main__':main()
