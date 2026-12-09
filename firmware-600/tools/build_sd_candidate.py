"""Build an experimental TSW600 SD/FAT16 B-volume candidate.

Preserves the original 9288S file ABI by relocating a second instance of its
FAT engine, rather than substituting the incompatible 600 FAT32 structs.
Requires the local native-ABI C33 LLVM toolchain and both original KNLs.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
from collections import Counter

import config

from patch_firmware import SOURCE_SHA256, validate_knl, checksum, load, words, call, INIT, OLD_SET, GET

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'tools'))
from firmware_version import resolve_version
CANDIDATE_NAME='kernel-9288s-tsw600-auto-experimental'
NATIVE_NAME='kernel-9288s-native'
BUILD_DIR=ROOT/'build/sd-usb-candidate'
BASE=0x02000000
EXT=0x02400000
RESERVE=0x30000
MANAGER_BASE=EXT+0x20000
FS_START,FS_END,FS_NEW=0x02078180,0x020803f6,EXT+0x4000
SD_START,SD_END,SD_NEW=0x0208db4e,0x0208f198,EXT+0x10000
G1_OLD,G1_NEW,G1_SIZE=0x02308840,EXT+0x14000,0x400
G2_OLD,G2_NEW,G2_SIZE=0x02391878,EXT+0x14400,0x40
STATE=EXT+0x15000
BOOT2=EXT+0x1f000
FOOTER_BASE=BOOT2+0x800
DEBUG_BASE=EXT+0x16000
INPUT_BASE=EXT+0xe000
THEME_BASE=EXT+0xe800
POWER_IRAM_NEW=EXT+0xd000
POWER_IRAM_SOURCE=0x02000e54
POWER_IRAM_BYTES=0x2144-0x1400
POWER_IRAM_STUB=0x21c0
POWER_IRAM_END=POWER_IRAM_STUB+12
DONOR_SHA='0f0764b48d1d0302562b1f4e291825787d746e0d9bddd164f1dcbb8d553292dc'


def validate_signature(spec):
    vectors=[int(v,16)for v in spec['vector_words']]
    windows=spec['code_windows']
    if len(vectors)!=64 or len(windows)!=4:raise ValueError('loader signature dimensions changed')
    for address in vectors:
        if address&1 or not 0x2600100<=address<=0x263ffc0:raise ValueError('unsafe loader signature address')
    for window in windows:
        address=int(window['address'],16)
        if address not in vectors or len(bytes.fromhex(window['bytes']))!=64:
            raise ValueError('loader code window is not a validated vector target')


def sx(v,n):return (v^(1<<(n-1)))-(1<<(n-1))


def instructions(data):
    """Yield complete C33 instructions including up to two EXT words."""
    start=0;ext=[]
    for off in range(0,len(data),2):
        w=struct.unpack_from('<H',data,off)[0]
        if w&0xe000==0xc000:
            if len(ext)==2:
                raise ValueError(f'three EXT words at {off:#x}; not a code-only range')
            ext.append(w&0x1fff)
        else:
            yield start,off,w,ext
            start=off+2;ext=[]
    if ext:raise ValueError('trailing EXT')


def relative(w,ext):
    if len(ext)==2:return sx(((ext[0]>>3)<<22)|(ext[1]<<9)|((w&255)<<1),32)
    if ext:return sx((ext[0]<<9)|((w&255)<<1),22)
    return sx(w&255,8)*2


def is_relative(w):return 0x0800<=w<=0x1fff


def encode_rel(w,disp,n):
    if disp&1:raise ValueError('odd branch')
    if n==0:
        if not -256<=disp<=254:raise ValueError('short branch overflow')
        return words((w&0xff00)|((disp>>1)&255))
    if n==1:
        if not -(1<<21)<=disp<(1<<21):raise ValueError('branch overflow')
        return words(0xc000|((disp>>9)&0x1fff),(w&0xff00)|((disp>>1)&255))
    return words(0xc000|(((disp&0xffffffff)>>22)<<3),
                 0xc000|((disp>>9)&0x1fff),(w&0xff00)|((disp>>1)&255))


def immediate(w,ext):
    if len(ext)!=2:return None
    if 0x6000<=w<=0x7fff:
        return (ext[0]<<19)|(ext[1]<<6)|((w>>4)&63),6
    if 0x2000<=w<=0x3eff or (0xa800<=w<=0xb4f7 and w&0x308==0):
        return (ext[0]<<13)|ext[1],13
    return None


def encode_imm(w,value,kind):
    if kind==6:return load(w&15,value)[:-2]+words((w&0xfc0f)|((value&63)<<4))
    return words(0xc000|(value>>13),0xc000|(value&0x1fff),w)


def relocate(raw,old,new,mapping):
    out=bytearray(raw);audit=[]
    for start,off,w,ext in instructions(raw):
        if is_relative(w):
            target=old+off+relative(w,ext)
            destination=new+target-old if old<=target<old+len(raw) else mapping(target)
            replacement=encode_rel(w,destination-(new+off),len(ext))
            out[start:off+2]=replacement
            if not old<=target<old+len(raw):audit.append([hex(old+off),hex(target),hex(destination)])
        else:
            imm=immediate(w,ext)
            if imm:
                value,kind=imm;destination=mapping(value)
                if destination!=value:
                    out[start:off+2]=encode_imm(w,destination,kind)
                    audit.append([hex(old+off),hex(value),hex(destination)])
    assert len(raw)==len(out)
    return out,audit


def image_part(image,start,end):return image[start-BASE+64:end-BASE+64]


def elf_symbols(path,tool):
    text=subprocess.check_output([str(tool),'--symbols',str(path)],text=True)
    result={}
    for line in text.splitlines():
        parts=line.split()
        if len(parts)>=8 and parts[0].rstrip(':').isdigit():
            result[parts[7]]=int(parts[1],16)
    return result


def trampoline(source,destination,end):
    # r0 source, r1 destination, r2 end; copy then jump without using stack.
    if (source|destination|RESERVE)&3:raise ValueError('word copy requires aligned payload')
    b=load(0,source)+load(1,destination)+load(2,destination+RESERVE)
    b+=words(0x3104,0x3d14,0x2a21,0x0cfd) # load/store postincrement; cmp; jrlt -6
    b+=load(4,BOOT2)+words(0x0684)
    return b


def cleanup(source,end,reset,prologue):
    if (source|end|reset)&1 or end<source or len(prologue)!=8:
        raise ValueError('invalid halfword cleanup/reset range')
    b=load(0,source)+load(1,end)+words(0x6c04)
    b+=words(0x3904,0x2a10,0x0cfe) # halfword clear, including the two-byte tail
    # Preserve the original reset vector. Restore the reset entry gate from
    # its saved halfwords before resuming the native prologue. The original
    # reset entry 0200468a is only halfword-aligned: a 32-bit store faults on
    # hardware at BOOT2+20, even though the current QEMU accepts it.
    b+=load(0,reset)
    for value in struct.unpack('<4H',prologue):b+=load(4,value)+words(0x3904)
    b+=load(4,reset)+words(0x0684)
    return b


def build(source,donor,tc,out,target='auto'):
    if target not in ('9288s-reference','auto'):raise ValueError('target must be auto or 9288s-reference')
    target_file=out/((NATIVE_NAME if target=='9288s-reference' else CANDIDATE_NAME)+'.bin')
    if target_file.resolve() in (source.resolve(),donor.resolve()):
        raise ValueError('refusing to overwrite an input firmware')
    original=source.read_bytes()
    validate_knl(original)
    if hashlib.sha256(original).hexdigest()!=SOURCE_SHA256:raise ValueError('wrong 9288S source kernel')
    out.mkdir(parents=True,exist_ok=True)
    if target=='9288s-reference':
        # All changes in this project adapt 600-specific hardware. Original
        # 9288S needs none of them; preserve its known native image exactly.
        target_file.write_bytes(original)
        target_file.with_suffix('.json').write_text(json.dumps({
            'target':'9288s','stage':'native-compatibility-baseline','bytes':len(original),
            'source_sha256':SOURCE_SHA256,'output_sha256':SOURCE_SHA256,
            'backlight_levels':2,'backlight':'unaltered original GPIO and 0/1 toggle',
            'sd_drive_b':'disabled; no 600 hardware changes', 'usb_luns':1,
            'note':'Byte-identical to the pinned original 9288S kernel; not a newly modified native kernel.'
        },indent=2)+'\n')
        print(f'Built native 9288S compatibility baseline: {target_file} (unchanged original)')
        return
    version=resolve_version(ROOT.parent)
    reference=donor.read_bytes()
    validate_knl(reference)
    if hashlib.sha256(reference).hexdigest()!=DONOR_SHA:raise ValueError('wrong 600 donor kernel')
    entries=list(struct.unpack_from('<30I',original,0x2ac+64))
    b_entries=[FS_NEW+x-FS_START for x in entries]
    header=(f'#define STATE_BASE 0x{STATE:x}u\n'
            f'#define SD_SETUP 0x{SD_NEW+0x208e34a-SD_START:x}u\n'
            f'#define SD_INIT 0x{SD_NEW+0x208e3a4-SD_START:x}u\n'
            f'#define SD_READ 0x{SD_NEW+0x208ec20-SD_START:x}u\n'
            f'#define SD_WRITE 0x{SD_NEW+0x208ed1e-SD_START:x}u\n'
            f'#define SD_CSD 0x{SD_NEW+0x208eafc-SD_START:x}u\n'
            f'#define B_FS_INIT 0x{b_entries[22]:x}u\n'
            f'#define B_CURRENT_DRIVE 0x{G1_NEW:x}u\n'
            'static const unsigned short power_copy_source[3]={'+','.join(hex(w)for w in struct.unpack('<3H',load(6,POWER_IRAM_NEW)))+'};\n'
            'static const unsigned short power_copy_end[3]={'+','.join(hex(w)for w in struct.unpack('<3H',load(7,POWER_IRAM_END)))+'};\n'
            'static const unsigned int a_entries[30]={'+','.join(hex(x)+'u' for x in entries)+'};\n'
            'static const unsigned int b_entries[30]={'+','.join(hex(x)+'u' for x in b_entries)+'};\n')
    (out/'addresses.h').write_text(header)
    signature=json.loads((ROOT/'research/TSW600_LOADER_SIGNATURE.json').read_text())
    validate_signature(signature)
    signature_header='static const U known_loader_vectors[64]={'+','.join(signature['vector_words'])+'};\n'
    signature_header+='static const struct {U address;B bytes[64];} known_loader_code[4]={\n'
    for window in signature['code_windows']:
        raw=bytes.fromhex(window['bytes'])
        if len(raw)!=64:raise ValueError('loader code window must be 64 bytes')
        signature_header+='{'+window['address']+',{'+','.join(str(x)for x in raw)+'}},\n'
    signature_header+='};\n'
    (out/'board_signature.h').write_text(signature_header)
    info_native=0x2216d68
    info_at=info_native-BASE+64
    info_body=original[info_at:original.index(0,info_at)]
    if len(info_body)!=2893 or not info_body.startswith('   本产品具有'.encode('gbk')):
        raise ValueError('native version information body changed')
    # Space for the longest model, GBK labels, separators and NUL, with the
    # native body extent verified above. No heap or runtime formatter needed.
    info_size=len(info_body)+len(version['tag'])+64
    (out/'system_info_config.h').write_text(
        f'#define FIRMWARE_RELEASE_TAG "{version["tag"]}"\n'
        f'#define SYSTEM_INFO_NATIVE_TEXT 0x{info_native:x}u\n'
        f'#define SYSTEM_INFO_TEXT_BYTES {info_size}u\n',encoding='ascii')
    debug_sources=[ROOT/'vendor/9288-debug/device/usb_cdc.c',ROOT/'vendor/9288-debug/device/debug_core.c',
                   ROOT/'src/debug/usb_platform.c',ROOT/'src/debug/usb_delay.c',
                   ROOT/'src/debug/input_jobs.c',ROOT/'src/debug/debug_runtime.c']
    debug_sources += [ROOT/'src/debug'/name for name in (
        'file_native.c','file_service.c','file_runtime.c','gui_jobs.c','app_refresh.c','usb_power.c','touch_calibration.c')]
    manager_sources=[ROOT/'src/manager'/name for name in ('fm_core.c','fm_native.c','fm_ui.c','settings_store.c','settings_native.c','settings_ui.c','media_formats.c','gif_anim.c','boot_media.c')]+[ROOT/'src/system_info.c']+[
        ROOT/'src/task_manager'/name for name in ('tm_native.c','tm_ui.c')]
    theme_source=ROOT/'src/ui/xp_theme.c'
    theme_exports={8:'theme_init',16:'theme_up',20:'theme_down',24:'theme_thin_up',28:'theme_thin_down',32:'theme_border',40:'theme_control',44:'theme_flat',0x184:'theme_color'}
    theme_native={offset:struct.unpack('<I',image_part(original,BASE+0x324+offset,BASE+0x328+offset))[0]for offset in theme_exports}
    theme_names=('INIT','UP','DOWN','THIN_UP','THIN_DOWN','BORDER','CONTROL','FLAT','COLOR')
    (out/'theme_config.h').write_text(''.join(f'#define THEME_{name} 0x{address:x}u\n'for name,address in zip(theme_names,theme_native.values()))+
        '#define THEME_TEXT 0x2027574u\n#define THEME_START 0x2041c14u\n#define THEME_STATUS 0x2040aaau\n#define THEME_VOLUME 0x208ae38u\n',encoding='ascii')
    image_inputs=debug_sources+manager_sources+[theme_source]+sorted((ROOT/'src/ui').glob('*.h'))+sorted((ROOT/'src/task_manager').glob('*.h'))+sorted((ROOT/'src/manager').glob('*.h'))+sorted((ROOT/'src/debug').glob('*.h'))+[
        ROOT/'vendor/9288-debug/device/debug_core.h',ROOT/'vendor/9288-debug/device/usb_cdc.h']+[ROOT/'src'/name for name in
        ('sd_bridge.c','board_model.inc','backlight_600.inc','usb_bridge.inc')]+[Path(__file__).resolve()]
    debug_image_id=int(hashlib.sha256(b''.join(p.read_bytes()for p in image_inputs)+version['tag'].encode('ascii')).hexdigest()[:8],16)
    (out/'debug_config.h').write_text(f'#define DEBUG_IMAGE_ID 0x{debug_image_id:08x}u\n')
    linker=('ENTRY(gui_file_dialog) SECTIONS { . = 0x02400000; .bridge : { '
            '*bridge.o(.text* .rodata* .data* .bss*) } '
            '. = 0x0240e000; .input_code : { *debug-4.o(.text* .rodata* .data*) } '
            '.input_bss : { *debug-4.o(.bss*) } input_end = .; '
            f'. = 0x{THEME_BASE:x}; .theme_code : {{ *theme.o(.text*) }} theme_end = .; '
            f'. = 0x{FOOTER_BASE:x}; .theme_footer : {{ *theme.o(.theme_footer*) }} theme_footer_end = .; '
            '. = 0x02420000; .manager_code : { *manager-*.o(.text* .rodata* .data*) *debug-10.o(.text* .rodata* .data*) *theme.o(.rodata* .data* .theme_extra*) } '
            '.manager_bss : { *manager-*.o(.bss*) *debug-10.o(.bss*) *theme.o(.bss*) } manager_end = .; '
            '. = 0x02416000; .debug_code : { *(.text*) *(.rodata*) *(.data*) } '
            '.debug_bss : { *(.bss*) *(COMMON) } debug_end = .; '
            '/DISCARD/ : { *(.comment*) *(.note*) } }')
    (out/'bridge.ld').write_text(linker)
    subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf','-O2','-ffreestanding',
                    '-fno-builtin','-fno-stack-protector','-nostdlib','-I',str(out),
                    '-c',str(ROOT/'src/sd_bridge.c'),'-o',str(out/'bridge.o')],check=True)
    objects=[out/'bridge.o']
    for index,path in enumerate(debug_sources):
        obj=out/f'debug-{index}.o';objects.append(obj)
        subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf','-Os','-ffreestanding',
                        '-fno-builtin','-fno-stack-protector','-nostdlib',
                        '-DD9288_USB_PLATFORM_VERIFIED=1','-DD9288S_TIMER_IS_KEYBOARD=1',
                        '-I',str(out),'-I',str(ROOT/'vendor/9288-debug/device'),'-I',str(ROOT/'src/debug'),
                        '-c',str(path),'-o',str(obj)],check=True)
    import ast,re
    for index,path in enumerate(manager_sources):
        text=path.read_text(encoding='utf-8')
        def native_string(match):
            token=match.group(0)
            if all(ord(c)<128 for c in token):return token
            return '"'+''.join('\\x%02x'%b for b in ast.literal_eval(token).encode('gbk'))+'"'
        text=re.sub(r'"(?:[^"\\]|\\.)*"',native_string,text)
        generated=out/f'manager-{index}.c';generated.write_text(text,encoding='utf-8',newline='\n')
        obj=out/f'manager-{index}.o';objects.append(obj)
        # This pinned C33 optimizer can move flag-setting address arithmetic
        # between CMP and its conditional branch in the large settings form.
        # Keep this UI translation unit unoptimized; native regression covers
        # the actual entry/dispatch, not just its C model.
        optimization='-O0' if path.name in ('settings_ui.c','gif_anim.c','boot_media.c') else '-Os'
        subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf',optimization,'-ffreestanding',
                        '-fno-builtin','-fno-stack-protector','-nostdlib','-I',str(ROOT/'src/manager'),'-I',str(ROOT/'src/task_manager'),'-I',str(out),
                        '-c',str(generated),'-o',str(obj)],check=True)
    text=theme_source.read_text(encoding='utf-8')
    text=re.sub(r'"(?:[^"\\]|\\.)*"',native_string,text)
    generated=out/'theme.c';generated.write_text(text,encoding='utf-8',newline='\n')
    obj=out/'theme.o';objects.append(obj)
    subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf','-Os','-ffreestanding','-fno-builtin','-fno-stack-protector','-nostdlib','-I',str(out),'-I',str(ROOT/'src/ui'),'-c',str(generated),'-o',str(obj)],check=True)
    subprocess.run([str(tc/'ld.lld.exe'),'-T',str(out/'bridge.ld'),*(str(p)for p in objects),
                    '-o',str(out/'bridge.elf')],check=True,cwd=out)
    symbols=elf_symbols(out/'bridge.elf',tc/'llvm-readelf.exe')
    subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary','--only-section=.bridge',str(out/'bridge.elf'),str(out/'bridge.bin')],check=True)
    subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary','--only-section=.debug_code',str(out/'bridge.elf'),str(out/'debug.bin')],check=True)
    subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary','--only-section=.input_code',str(out/'bridge.elf'),str(out/'input.bin')],check=True)
    subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary','--only-section=.manager_code',str(out/'bridge.elf'),str(out/'manager.bin')],check=True)
    subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary','--only-section=.theme_code',str(out/'bridge.elf'),str(out/'theme.bin')],check=True)
    subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary','--only-section=.theme_footer',str(out/'bridge.elf'),str(out/'footer.bin')],check=True)
    bridge=(out/'bridge.bin').read_bytes()
    if not bridge or len(bridge)>FS_NEW-EXT:raise ValueError('bridge missing or overlaps FAT clone')
    payload=bytearray(RESERVE);payload[:len(bridge)]=bridge
    # Mid-function hooks replace a single load, not a native C call. Preserve
    # every general register except its R4 result, including the IRQ locals.
    power_gates={}
    gate_base=EXT+0x3c00
    if len(bridge)>gate_base-EXT:raise ValueError('bridge overlaps idle gates')
    for index,name in enumerate(('usb_idle_timer_gate','usb_idle_standby','usb_idle_sleep','usb_idle_backlight')):
        address=gate_base+index*16
        raw=words(0x020e)+call(address+2,symbols[name])+words(0x5c44,0x024e,0x0640)
        payload[address-EXT:address-EXT+len(raw)]=raw
        symbols[name+'_gate']=address;power_gates[name]=address
    if symbols['debug_end']>BOOT2:raise ValueError('debug module overlaps bootstrap')
    debug=(out/'debug.bin').read_bytes()
    payload[DEBUG_BASE-EXT:DEBUG_BASE-EXT+len(debug)]=debug
    if POWER_IRAM_NEW+(POWER_IRAM_END-0x1400)>INPUT_BASE or symbols['input_end']>THEME_BASE or symbols['theme_end']>SD_NEW:
        raise ValueError('native input module overlaps power template or SD code')
    input_code=(out/'input.bin').read_bytes()
    payload[INPUT_BASE-EXT:INPUT_BASE-EXT+len(input_code)]=input_code
    theme_code=(out/'theme.bin').read_bytes();payload[THEME_BASE-EXT:THEME_BASE-EXT+len(theme_code)]=theme_code
    if symbols['theme_footer_end']>MANAGER_BASE:raise ValueError('status-bar theme overlaps manager')
    footer=(out/'footer.bin').read_bytes();payload[FOOTER_BASE-EXT:FOOTER_BASE-EXT+len(footer)]=footer
    if symbols['manager_end']>EXT+RESERVE:raise ValueError('resource manager exceeds reserved region')
    manager=(out/'manager.bin').read_bytes()
    payload[MANAGER_BASE-EXT:MANAGER_BASE-EXT+len(manager)]=manager

    redirects={0x20803f6:symbols['b_raw_init'],0x2081e62:symbols['b_raw_read'],0x2081ec0:symbols['b_raw_write']}
    def fs_map(value):
        if value in redirects:return redirects[value]
        if G1_OLD<=value<G1_OLD+G1_SIZE:return G1_NEW+value-G1_OLD
        if G2_OLD<=value<G2_OLD+G2_SIZE:return G2_NEW+value-G2_OLD
        return value
    fs,fs_audit=relocate(image_part(original,FS_START,FS_END),FS_START,FS_NEW,fs_map)
    payload[FS_NEW-EXT:FS_NEW-EXT+len(fs)]=fs

    # A 600-only clone of the native SRAM power image. All routines retain
    # their original SRAM addresses. The extra SRAM stub writes the donor's
    # exact F46=0x10 shutdown value, then reproduces the replaced R5 load.
    if FS_NEW+len(fs)>POWER_IRAM_NEW or POWER_IRAM_NEW+(POWER_IRAM_END-0x1400)>SD_NEW:
        raise ValueError('shutdown SRAM template overlaps filesystem or SD code')
    power=bytearray(POWER_IRAM_END-0x1400)
    power[:POWER_IRAM_BYTES]=image_part(original,POWER_IRAM_SOURCE,POWER_IRAM_SOURCE+POWER_IRAM_BYTES)
    power_site=0x1400+0x02001592-POWER_IRAM_SOURCE
    expected=words(0x3441)+load(5,0x402df)
    if image_part(original,0x02001592,0x0200159a)!=expected:
        raise ValueError('native SRAM shutdown store signature changed')
    if image_part(reference,0x020015f4,0x020015f8)!=words(0x6d04,0x3454):
        raise ValueError('600 donor SRAM shutdown store signature changed')
    for address,raw in ((0x02008726,load(6,POWER_IRAM_SOURCE)),(0x0200872c,load(7,0x2144))):
        if image_part(original,address,address+6)!=raw:raise ValueError('native power copy setup changed')
    power[power_site-0x1400:power_site-0x1400+8]=call(power_site,POWER_IRAM_STUB)+words(0)
    power[POWER_IRAM_STUB-0x1400:]=words(0x6d05,0x3445)+load(5,0x402df)+words(0x0640)
    payload[POWER_IRAM_NEW-EXT:POWER_IRAM_NEW-EXT+len(power)]=power

    sd_redirect={0x208f330:symbols['pio_read'],0x208f29c:symbols['pio_write'],0x20a2230:0x2093e74,
                 0x2393970:G2_NEW+0x10}
    sd,sd_audit=relocate(image_part(reference,SD_START,SD_END),SD_START,SD_NEW,
                        lambda value:sd_redirect.get(value,value))
    payload[SD_NEW-EXT:SD_NEW-EXT+len(sd)]=sd
    # Fail if any donor-only external call was missed.
    for _,old,new in sd_audit:
        value=int(old,16)
        if 0x2000000<=value<0x2800000 and old==new:
            raise ValueError(f'unrelocated donor reference {old}')

    result=bytearray(original);api_map=dict(zip(entries,[symbols[f'fs_{i}'] for i in range(30)]))
    api_map[0x205b958]=symbols['gui_file_dialog']
    api_map[0x204380e]=symbols['light_display']
    api_map[0x2004768]=symbols['early_startup']
    api_map[0x206e018]=symbols['resource_manager']
    api_map[0x203f9b0]=symbols['task_tools_menu']
    api_map.update({address:symbols[theme_exports[offset]]for offset,address in theme_native.items()})
    api_map[0x2041c14]=symbols['theme_start_proc']
    api_map[0x2040aaa]=symbols['theme_status_proc']
    usb_hooks={0x20857ec:'usb_decode_cbw',0x2086c20:'usb_get_max_lun',0x2086ee0:'usb_check',
               0x2082052:'usb_raw_read',0x208206a:'usb_raw_write',0x20841ac:'usb_detach',
               0x20878f6:'usb_read10',0x2087af6:'usb_write10',0x2087a2a:'usb_start_stop',
               0x20878c8:'usb_unknown',0x208778c:'usb_prevent_allow',0x2087262:'usb_inquiry',
               0x2087180:'usb_test_ready',0x20838be:'usb_init',0x2085992:'usb_bot_init'}
    api_map.update({address:symbols[name]for address,name in usb_hooks.items()})
    # Retarget all direct call sites outside the original FAT engine.
    calls=[]
    # Stock executable code ends before readonly data at 0x020cxxxx.
    for start,off,w,ext in instructions(original[64:0x9a000+64]):
        pc=BASE+off
        if FS_START<=pc<FS_END:continue
        if 0x1c00<=w<=0x1dff:
            target=pc+relative(w,ext)
            if target in api_map:
                replacement=encode_rel(w,api_map[target]-pc,len(ext))
                result[64+start:64+off+2]=replacement
                calls.append([hex(pc),hex(target),hex(api_map[target])])
        else:
            imm=immediate(w,ext)
            if imm and imm[0] in api_map:
                result[64+start:64+off+2]=encode_imm(w,api_map[imm[0]],imm[1])
    # Fixed exported FS table is the API passed to download applications.
    struct.pack_into('<30I',result,0x2ac+64,*(api_map[x] for x in entries))
    struct.pack_into('<I',result,0x324+0x5c0+64,symbols['gui_file_dialog'])
    for offset,name in theme_exports.items():struct.pack_into('<I',result,0x324+offset+64,symbols[name])
    caption_site=0x202f72e
    caption_instructions=list(instructions(image_part(original,caption_site-4,caption_site+2)))
    start,off,word,extensions=caption_instructions[0]
    if start!=0 or off!=4 or caption_site+relative(word,extensions)!=0x2027574:raise ValueError('native caption TextOut site changed')
    result[caption_site-4-BASE+64:caption_site+2-BASE+64]=encode_rel(word,symbols['theme_caption_text']-caption_site,len(extensions))
    clock_sites=(0x2040da4,0x2040dba,0x2040e94,0x2040eaa,0x2040ef2,0x2040f26)
    for site in clock_sites:
        start,off,word,extensions=list(instructions(image_part(original,site-4,site+2)))[0]
        if start!=0 or off!=4 or site+relative(word,extensions)!=0x2027574:raise ValueError('native status-clock TextOut site changed')
        result[site-4-BASE+64:site+2-BASE+64]=encode_rel(word,symbols['theme_clock_text']-site,len(extensions))
    struct.pack_into('<I',result,0xa54+64,symbols['light_display'])
    if struct.unpack_from('<I',original,0x1e8cbc+64)[0]!=0x02043408:
        raise ValueError('native USB built-in entry signature changed')
    struct.pack_into('<I',result,0x1e8cbc+64,symbols['usb_mode_menu'])
    # Native builtin records are 0x158 bytes: entry at +4, label at +0x134.
    # The resource label is at 021e8b3c, but its entry is in record 15 at
    # 021e8a0c. 021e8b64 belongs to the following time-setup record.
    manager_slot=0x21e75e0+15*0x158+4
    if struct.unpack_from('<I',original,manager_slot-BASE+64)[0]!=0x206e018:
        raise ValueError('resource manager entry changed')
    if image_part(original,0x21e8b3c,0x21e8b3c+9)!='资源管理'.encode('gbk')+b'\0':
        raise ValueError('resource manager label changed')
    for time_slot in (0x2000a5c,0x21e8b64):
        if struct.unpack_from('<I',result,time_slot-BASE+64)[0]!=0x206b0fa:
            raise ValueError('resource manager patch modified native time setup')
    struct.pack_into('<I',result,manager_slot-BASE+64,symbols['resource_manager'])
    # Expand only the native tools category; never overwrite the data after
    # the original 19 builtin records. Preserve all six existing tools/icons.
    tools_table=symbols['task_tools_records']
    tool_records=bytearray(image_part(result,0x21e8758,0x21e8758+6*344))
    new_record=bytearray(tool_records[:344])
    struct.pack_into('<I',new_record,4,symbols['task_manager'])
    title='任务管理'.encode('gbk')+b'\0'
    new_record[308:344]=title+bytes(36-len(title));tool_records+=new_record
    payload[tools_table-EXT:tools_table-EXT+len(tool_records)]=tool_records
    tools_site=0x203fa2c
    if image_part(original,tools_site,tools_site+6)!=encode_imm(0x22f3,0x21e8758,13):
        raise ValueError('native tools category pointer changed')
    result[tools_site-BASE+64:tools_site-BASE+64+6]=encode_imm(0x22f3,tools_table,13)
    # Rendering and launching use separate pointers. Updating the icon list
    # alone leaves the seventh icon looking up the old six-record table.
    tools_launch_slot=0x2252fdc
    if struct.unpack('<I',image_part(original,tools_launch_slot,tools_launch_slot+4))[0]!=0x21e8758:
        raise ValueError('native tools launch-table pointer changed')
    struct.pack_into('<I',result,tools_launch_slot-BASE+64,tools_table)
    # Extend the original System Settings icon list, keeping its native
    # listbox layout, navigation and all eleven original settings entries.
    site=0x205faa4
    expected=encode_imm(0x22f4,0x205f73a,13)
    if image_part(original,site,site+6)!=expected:raise ValueError('native settings window callback changed')
    result[site-BASE+64:site-BASE+64+6]=encode_imm(0x22f4,symbols['system_settings_proc'],13)
    site=0x205fa1e
    expected=call(site,0x2061b6c)
    expected=expected[:4]+words(struct.unpack_from('<H',expected,4)[0]|0x100)
    if image_part(original,site,site+6)!=expected:raise ValueError('native settings dispatch changed')
    replacement=call(site,symbols['system_settings_dispatch'])
    result[site-BASE+64:site-BASE+64+6]=replacement[:4]+words(struct.unpack_from('<H',replacement,4)[0]|0x100)
    # The native version page used sprintf into a 32-byte title buffer. Keep
    # its short "version information" title, and place the tag/model in its
    # existing scrollable body instead. The surrounding native UI is intact.
    info_patches=[]
    for site,old,new,register in (
        (0x20600a8,0x221797c,0x221793c,4),
        (0x2060240,info_native,symbols['system_info_text'],9)):
        expected=encode_imm(0x22f0|register,old,13)
        if image_part(original,site,site+6)!=expected:
            raise ValueError(f'native version page instruction changed at {site:#x}')
        result[site-BASE+64:site-BASE+64+6]=encode_imm(0x22f0|register,new,13)
        info_patches.append({'site':hex(site),'old':hex(old),'new':hex(new)})
    # Replace only the original NUL-terminated manager help, with a size guard.
    help_at=0x2230fb0-BASE+64
    help_end=original.index(0,help_at)
    if not original[help_at:help_end].startswith('资源管理\r\n'.encode('gbk')):
        raise ValueError('resource manager help signature changed')
    help_text=('    资源管理\n'
        '菜单：新建文件夹/空文件、复制、剪切、粘贴、重命名、删除、搜索、排序、属性。\n'
        'A/B切换磁盘；多选或全选后批量操作。双击或确定进入目录，空格切换选择。\n'
        '跨盘移动先复制并读回校验，再删除源。覆盖需确认；退出键取消。\n'
        '系统目录可操作；磁盘根目录不可删除或改名。').encode('gbk')+b'\0'
    if len(help_text)>help_end-help_at+1:raise ValueError('resource manager help overflow')
    result[help_at:help_end+1]=help_text+bytes(help_end-help_at+1-len(help_text))
    # Native disk window checks storage, then resumes task3 without USB_Init.
    # Patch that single readiness call; its delayed R1 assignment stays native.
    disk_ready_site=0x0204341a
    expected=bytearray(call(disk_ready_site,0x02067f9a));expected[-1]|=1
    if image_part(original,disk_ready_site,disk_ready_site+6)!=expected:
        raise ValueError('native disk readiness call signature changed')
    replacement=bytearray(call(disk_ready_site,symbols['usb_disk_ready']));replacement[-1]|=1
    result[disk_ready_site-BASE+64:disk_ready_site-BASE+64+6]=replacement
    disk_notice_site=0x02043440
    if image_part(original,disk_notice_site,disk_notice_site+6)!=call(disk_notice_site,0x0202a60a):
        raise ValueError('native disk storage notice signature changed')
    result[disk_notice_site-BASE+64:disk_notice_site-BASE+64+6]=call(disk_notice_site,symbols['usb_disk_notice'])
    disk_window_site=0x020433ca
    expected=words(0xd021,0xd1ae,0x22f4)
    if image_part(original,disk_window_site,disk_window_site+6)!=expected:
        raise ValueError('native disk window procedure pointer signature changed')
    result[disk_window_site-BASE+64:disk_window_site-BASE+64+6]=encode_imm(0x22f4,symbols['usb_disk_window'],13)
    connected_label=0x021e5ad4
    expected='9288S连接成功'.encode('gbk')
    if image_part(original,connected_label,connected_label+len(expected))!=expected:
        raise ValueError('native early-connection text signature changed')
    result[connected_label-BASE+64:connected_label-BASE+64+len(expected)]='9288S线路接入'.encode('gbk')
    calibration_hooks={0x02009004:(0x02008950,'calibration_boot'),
                       0x02008b80:(0x02008bb4,'calibration_commit'),
                       0x0205fd76:(0x02008bb4,'calibration_commit')}
    for address,(old,name) in calibration_hooks.items():
        if image_part(original,address,address+6)!=call(address,old):
            raise ValueError(f'native calibration call signature changed: {address:#x}')
        result[address-BASE+64:address-BASE+64+6]=call(address,symbols[name])
    # Native VBUS is independent of USB enumeration, MSC and Debug activity.
    if image_part(original,0x02004a9c,0x02004aa2)!=bytes.fromhex('84d108ccf430'):
        raise ValueError('native RTC idle gate signature changed')
    result[0x4a9c+64:0x4aa2+64]=call(0x02004a9c,power_gates['usb_idle_timer_gate'])
    idle_consumers={4:(0x02007c08,0x02008886,0x0206823e),
                    6:(0x02007c24,0x0206824a),8:(0x02007c48,0x02008912)}
    for flag,addresses in idle_consumers.items():
        name={4:'usb_idle_standby',6:'usb_idle_sleep',8:'usb_idle_backlight'}[flag]
        for address in addresses:
            expected=words(0xd1c0,0xc000+flag,0x24f4)
            if image_part(original,address,address+6)!=expected:
                raise ValueError(f'native idle consumer signature changed: {address:#x}')
            offset=address-BASE+64
            result[offset:offset+6]=call(address,power_gates[name])
    # Keep the original private entry addresses and call ABI. The old 72-byte
    # replacement folded every nonzero request into one mode; these gates
    # dispatch to the full 600 three-state implementation in the extension.
    light_hooks={INIT:'light_init',OLD_SET:'light_set',GET:'light_get'}
    for address,name in light_hooks.items():
        off=address-BASE+64
        result[off:off+8]=load(4,symbols[name])+words(0x0684)
    # Replace whole old boolean toggle blocks, including their stores, so
    # a state value of 2 can never be collapsed by an XOR-with-1 operation.
    blocks=[(0x2008832,0x200885c,'light_cycle'),
            (0x2008924,0x2008946,'light_timeout'),
            (0x204168e,0x20416a8,'light_cycle_notify'),
            (0x2041878,0x2041892,'light_cycle_notify'),
            (0x2042d7c,0x2042d96,'light_cycle_notify'),
            (0x205fcf2,0x205fd06,'light_cycle_notify')]
    for start,end,name in blocks:
        replacement=call(start,symbols[name])+encode_rel(0x1e00,end-(start+6),0)
        replacement+=bytes(end-start-len(replacement))
        result[start-BASE+64:end-BASE+64]=replacement
    # Native callback fallback and initial path both use this root string.
    for pc in (0x205adf6,0x205bb0e):
        off=pc-BASE+64
        old=struct.unpack_from('<3H',original,off-4)
        imm=immediate(old[2],[old[0]&0x1fff,old[1]&0x1fff])
        if not imm or imm[0]!=0x220fdec:raise ValueError('dialog root signature changed')
        result[off-4:off+2]=encode_imm(old[2],STATE+544,imm[1])
    # Reserve 192KiB below the original malloc pool, preserving upper bound.
    if image_part(original,0x2008576,0x200857c)!=load(6,0x23fffff):raise ValueError('heap start signature changed')
    result[0x8576+64:0x857c+64]=load(6,EXT+RESERVE-1)
    reset=struct.unpack_from('<I',result,64)[0]
    stage1=BASE+len(original)-64+RESERVE
    tail=trampoline(BASE+len(original)-64,EXT,0)
    end=stage1+len(tail)
    reset_off=reset-BASE+64
    prologue=original[reset_off:reset_off+8]
    boot=cleanup(BASE+len(original)-64,end,reset,prologue)
    if BOOT2+len(boot)>FOOTER_BASE:raise ValueError('bootstrap overlaps status-bar theme')
    payload[BOOT2-EXT:BOOT2-EXT+len(boot)]=boot
    result+=payload+tail
    result[reset_off:reset_off+8]=load(4,stage1)+words(0x0684)
    struct.pack_into('<I',result,20,len(result)-64)
    struct.pack_into('<Q',result,24,checksum(result[64:]))
    validate_knl(result)
    target_file.write_bytes(result)
    metadata={'stage':'experimental-fat16-b-usb','hardware_validation':'pending',
              'firmware_version':version['version'],'release_tag':version['tag'],'version_source':version['source'],
              'runtime_settings':{'entry_slot':hex(tools_table+4),'page_entry':hex(symbols['runtime_settings_ui']),
                  'settings_indices':[11,12,13,14],'native_settings_count':15,'native_controls':True,'control_font':'owned 12-dot LOGFONT, private client DCs','paths':['A:\\9288CFG0.DAT','A:\\9288CFG1.DAT'],
                  'record_version':2,'record_bytes':1076,'migrates_record_version':1,'usb_power_standby':'always inhibited',
                  'usb_backlight':'independent option, default on','remember':['directory','sort','reverse'],
                  'boot_media':{'hook':'startup calibration succeeded','picture':'24-bit BI_RGB BMP <=160x240',
                      'visual_modes':['original default','BMP','GIF'],'animation':'GIF87a/89a <=160x240, <=1MiB, <=256 frames',
                      'music':['MP3','PCM WAV'],'drive':'A:','duration_seconds':[1,3,5,10],'music_fixed_seconds':3,'music_header':'native monochrome notes illustration','visual_header':'native picture and play illustration','visual_controls':'mode and duration popup, file picker, preview icon',
                      'skip':'key or touch','hardware_verified':False}},
              'task_manager':{'tools_table':hex(tools_table),'tools_count':7,'tools_category':9,
                  'tools_launch_table_slot':hex(tools_launch_slot),
                  'entry_slot':hex(tools_table+6*344+4),'entry':hex(symbols['task_manager']),
                  'resource_manager_slot':hex(tools_table+2*344+4),
                  'native_tasks':8,'actions':['application WM_CLOSE','native AudioStop','Debug cleanup'],
                  'force_terminate':False,'hardware_verified':False},
              'system_info':{'settings_entry_slot':hex(tools_table+4),'title':'版本信息',
                  'models':{'native_fallback':'BBK 9288S','known_tsw600_loader':'BBK V600'},
                  'text':hex(symbols['system_info_text']),'text_capacity':info_size,'patches':info_patches},
              'target':'auto','backlight_levels':{'native_fallback':2,'known_tsw600_loader':3},
              'board_detection':signature['id'],'signature_source_sha256':signature['source_report_sha256'],
              'signature_spec_sha256':hashlib.sha256((ROOT/'research/TSW600_LOADER_SIGNATURE.json').read_bytes()).hexdigest(),
              'state_offsets':{'board':668},
              'touch_calibration':{'files':['A:\\9288CAL0.DAT','A:\\9288CAL1.DAT'],
                  'format':'36 bytes; native three raw points, model, geometry, generation and CRC32',
                  'restore':'GUI1 before startup calibration; native validator computes coefficients',
                  'save':'GUI1 after native success; alternating slots, close and readback',
                  'invalid_record':'original calibration dialog',
                  'hooks':{hex(a):name for a,(_,name)in calibration_hooks.items()}},
              'shutdown':{'native_source':hex(POWER_IRAM_SOURCE),'600_source':hex(POWER_IRAM_NEW),
                          'destination':'0x1400','native_end':'0x2144','600_end':hex(POWER_IRAM_END),
                          'sram_hook':hex(power_site),'sram_stub':hex(POWER_IRAM_STUB),
                          'source_selection':'early cached model; halfword patch of native power-copy setup',
                          '600_backlight_off':'F46=0x10, as donor; P2.3 native high',
                          'native_fallback':'original copy source, length and SRAM code unchanged'},
              'sd_probe':'only matched 600, lazy; not during A fs_init',
              'light_hooks':{hex(k):v for k,v in light_hooks.items()},
              'light_cycle_blocks':[[hex(a),hex(b),n]for a,b,n in blocks],
              'reset_strategy':'unchanged reset vector; halfword-aligned reset gate restore before native startup',
              'bootstrap_store_widths':{'reset_restore':2,'staging_clear':2,'payload_copy':4},
              'reset_entry':hex(reset),'reset_prologue':prologue.hex(),
              'source_sha256':SOURCE_SHA256,'donor_sha256':DONOR_SHA,
              'output_sha256':hashlib.sha256(result).hexdigest(),'bytes':len(result),
              'extension':hex(EXT),'reserved_bytes':RESERVE,'state':hex(STATE),
              'supported_media':'SDSC byte addressing, FAT16, 512-byte sectors, <=2 GiB',
              'gui':'native volume popup before FileDialog',
              'ui_theme':{'name':'XP-inspired gray','lcd':'native four-gray palette; no color conversion or panel-mode changes',
                  'code':hex(THEME_BASE),'end':hex(symbols['theme_end']),'limit':hex(SD_NEW),
                  'status_code':hex(FOOTER_BASE),'status_end':hex(symbols['theme_footer_end']),
                  'native_exports':{hex(offset):{'native':hex(theme_native[offset]),'themed':hex(symbols[name])}for offset,name in theme_exports.items()},
                  'start_menu':{'native_proc':'0x02041c14','themed_proc':hex(symbols['theme_start_proc']),'layout':'original hit regions and volume slider'},
                  'status_bar':{'native_proc':'0x02040aaa','themed_proc':hex(symbols['theme_status_proc']),
                      'layout':'original input/audio/keyboard/time/backlight hit regions; 1:1 high-contrast pixel sprites',
                      'clock':'native RTC/font/format/cadence; black text on continuous taskbar gray',
                      'clock_text_sites':[hex(site)for site in clock_sites],'backlight':'raw light_level, including V600 level 2'},
                  'caption_text_site':hex(caption_site),'button_class':'native input/state/notifications; CS_OWNDC and 12-dot borrowed GUI-lifetime font',
                  'icons':'original 16x16 four-gray sprites; generated native bitplanes, no filesystem resources'},
              'resource_manager':{'entry_slot':hex(manager_slot),'native_entry':'0x0206e018',
                  'entry':hex(symbols['resource_manager']),
                  'builtin_record':{'base':'0x021e75e0','index':15,'stride':344,'label_offset':308},
                  'time_setup_preserved':{'builtin_slot':'0x021e8b64','gui_export':'0x02000a5c','entry':'0x0206b0fa'},
                  'base':hex(MANAGER_BASE),'end':hex(symbols['manager_end']),
                  'operations':['browse A/B','new folder/empty file','copy/cut/paste','recursive delete',
                    'rename','multi-select','search','sort','properties'],
                  'system_directory_restriction':False,'root_mutation':False,
                  'copy':'temporary, CRC32 readback, guarded backup/rename; source removed only after commit',
                  'limits':{'path_bytes':259,'batch':256,'depth':32,'display_entries':8192},
                  'debug_file_interlock':'manager and Debug file transactions exclude each other',
                  'hardware_verified':False},
              'usb':'BOT LUN 0 native NAND, LUN 1 whole SDSC card; hardware pending',
              'usb_hooks':{hex(k):v for k,v in usb_hooks.items()},
              'usb_modes':{'entry_slot':'0x021e8cbc','native_disk_entry':'0x02043408',
                           'disk_reentry':{'readiness_hook':hex(disk_ready_site),
                                           'native_readiness':'0x02067f9a',
                              'cold_first_entry':'preserve boot-initialized controller for untouched ready+suspended task3 before first native resume',
                              'window_procedure':hex(symbols['usb_disk_window']),
                              'unplugged_exit':'clear stale early-connected GUI latch only when VBUS is physically absent; native close/suspend path',
                                           'reset':'native MSC task/IRQ pause, detach/init, restore before task3 resume; no CDC ownership/SRAM snapshot',
                                           'soft_detach':'verified >=250ms; powered-clock snooze settling before and after native init; warm clock retained for attach',
                              'task_wake':'native VBUS status 0x02308c14 bit7 plus set_flg(2,1); reset recovery latch; enable MSC USB IRQ',
                              'trace':'v2: four RAM records; 16 status words, 12 saved-stack words, 4 passive USB/EP0/SETUP register words; window events, unplugged exit and a retained last-wired slot',
                                           'hardware_verified':False},
                           'debug_base':hex(DEBUG_BASE),'debug_end':hex(symbols['debug_end']),
                           'input_base':hex(INPUT_BASE),'input_end':hex(symbols['input_end']),
                           'debug_image_id':hex(debug_image_id),'protocol':'BBK9288SDEBUG/1 KERNEL-20060802 EXPERIMENTAL',
                            'capabilities':['status','screenshot','GUI keys','GUI touch DOWN/MOVE/UP','RAM read','private scratch','stop','A file upload/download','online application refresh'],
                            'touch':{'opcode':22,'capability_bit':8,'screen':[160,240],
                                     'actions':{'1':'DOWN','2':'MOVE','3':'UP'},
                                     'dispatch':'native desktop hit testing and capture on GUI1',
                                     'disconnect':'cancel unposted DOWN or queue UP after accepted DOWN',
                                     'raw_touch_polling':False,'hardware_verified':False},
                            'files':{'drive':'A:', 'encoding':'GBK', 'max_bytes':16777216,
                                     'native_task':1,'transaction':'temporary write, CRC readback, backup rename, final readback',
                                     'directory_listing':False,'application_refresh':True},
                            'application_refresh':{'opcode':21,'capability_bit':7,'task':'unlocked GUI1',
                                'directory':'A:\\系统\\程序\\','scanner':'0x0203fb08',
                                'idle_native_home_required':True,'native_categories_unchanged':True,
                                'report':['before_total','after_total','before_games','after_games','post_result'],
                                'hardware_verified':False},
                            'idle_inhibition':{'gate':'0x02004a9c','native_msc_state':'0x02308c08',
                                               'vbus':'0x01000022 bit7; native detector 0x02067826',
                                               'consumers':{str(k):[hex(a)for a in v]for k,v in idle_consumers.items()},
                                               'settings_modified':False,'USB_backlight_option':'independent persisted flag; default on','restore':'VBUS absent and native MSC idle'},
                           'native_keyboard_timer':'unchanged 0x0200947a; USB worker task3 is paused'},
              'removal':'observed removal latches B off until reboot',
              'clone_fs':hex(FS_NEW),'clone_sd':hex(SD_NEW),'bootstrap':hex(stage1),
              'symbols':{k:hex(v)for k,v in symbols.items()},'a_entries':[hex(x)for x in entries],
              'b_entries':[hex(x)for x in b_entries],
              'fs_relocations':fs_audit,'sd_relocations':sd_audit,'api_calls':calls}
    target_file.with_suffix('.json').write_text(json.dumps(metadata,indent=2)+'\n')
    print(f'Built EXPERIMENTAL candidate: {target_file}; {len(calls)} native API calls redirected')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--target',choices=('auto','9288s-reference'),default='auto',help='auto is the single release image; reference is for regression only')
    p.add_argument('--source',type=Path,default=config.SOURCE)
    p.add_argument('--donor',type=Path,default=config.DONOR)
    p.add_argument('--toolchain',type=Path,default=config.TOOLCHAIN)
    p.add_argument('--output-dir',type=Path)
    a=p.parse_args();out=a.output_dir or (ROOT/'build/native-9288s' if a.target=='9288s-reference' else BUILD_DIR)
    build(a.source,a.donor,a.toolchain,out.resolve(),a.target)


if __name__=='__main__':main()
