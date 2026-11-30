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
from collections import Counter

import config

from patch_firmware import patch, validate_knl, checksum, load, words

ROOT=Path(__file__).resolve().parents[1]
CANDIDATE_NAME='kernel-9288s-tsw600-sd-usb-experimental'
BUILD_DIR=ROOT/'build/sd-usb-candidate'
BASE=0x02000000
EXT=0x02400000
RESERVE=0x20000
FS_START,FS_END,FS_NEW=0x02078180,0x020803f6,EXT+0x4000
SD_START,SD_END,SD_NEW=0x0208db4e,0x0208f198,EXT+0x10000
G1_OLD,G1_NEW,G1_SIZE=0x02308840,EXT+0x14000,0x400
G2_OLD,G2_NEW,G2_SIZE=0x02391878,EXT+0x14400,0x40
STATE=EXT+0x15000
BOOT2=EXT+0x1f000
DONOR_SHA='0f0764b48d1d0302562b1f4e291825787d746e0d9bddd164f1dcbb8d553292dc'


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
    b=load(0,source)+load(1,destination)+load(2,destination+RESERVE)
    b+=words(0x3104,0x3d14,0x2a21,0x0cfd) # load/store postincrement; cmp; jrlt -6
    b+=load(4,BOOT2)+words(0x0684)
    return b


def cleanup(source,end,reset):
    b=load(0,source)+load(1,end)+words(0x6c04)
    b+=words(0x3d04,0x2a10,0x0cfe) # zero source region after executing from reserved copy
    b+=load(0,BASE)+load(4,reset)+words(0x3c04,0x0684)
    return b


def build(source,donor,tc,out):
    target_file=out/(CANDIDATE_NAME+'.bin')
    if target_file.resolve() in (source.resolve(),donor.resolve()):
        raise ValueError('refusing to overwrite an input firmware')
    original=source.read_bytes();reference=donor.read_bytes()
    patched,backlight=patch(original)
    validate_knl(reference)
    if hashlib.sha256(reference).hexdigest()!=DONOR_SHA:raise ValueError('wrong 600 donor kernel')
    out.mkdir(parents=True,exist_ok=True)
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
            'static const unsigned int a_entries[30]={'+','.join(hex(x)+'u' for x in entries)+'};\n'
            'static const unsigned int b_entries[30]={'+','.join(hex(x)+'u' for x in b_entries)+'};\n')
    (out/'addresses.h').write_text(header)
    linker=('ENTRY(gui_file_dialog) SECTIONS { . = 0x02400000; .text : { *(.text*) } '
            '.rodata : { *(.rodata*) } .data : { *(.data*) } '
            '.bss : { *(.bss*) *(COMMON) } /DISCARD/ : { *(.comment*) *(.note*) } }')
    (out/'bridge.ld').write_text(linker)
    subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf','-O2','-ffreestanding',
                    '-fno-builtin','-fno-stack-protector','-nostdlib','-I',str(out),
                    '-c',str(ROOT/'src/sd_bridge.c'),'-o',str(out/'bridge.o')],check=True)
    subprocess.run([str(tc/'ld.lld.exe'),'-T',str(out/'bridge.ld'),str(out/'bridge.o'),
                    '-o',str(out/'bridge.elf')],check=True)
    symbols=elf_symbols(out/'bridge.elf',tc/'llvm-readelf.exe')
    subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary',str(out/'bridge.elf'),str(out/'bridge.bin')],check=True)
    bridge=(out/'bridge.bin').read_bytes()
    if len(bridge)>FS_NEW-EXT:raise ValueError('bridge overlaps FAT clone')
    payload=bytearray(RESERVE);payload[:len(bridge)]=bridge

    redirects={0x20803f6:symbols['b_raw_init'],0x2081e62:symbols['b_raw_read'],0x2081ec0:symbols['b_raw_write']}
    def fs_map(value):
        if value in redirects:return redirects[value]
        if G1_OLD<=value<G1_OLD+G1_SIZE:return G1_NEW+value-G1_OLD
        if G2_OLD<=value<G2_OLD+G2_SIZE:return G2_NEW+value-G2_OLD
        return value
    fs,fs_audit=relocate(image_part(original,FS_START,FS_END),FS_START,FS_NEW,fs_map)
    payload[FS_NEW-EXT:FS_NEW-EXT+len(fs)]=fs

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

    result=bytearray(patched);api_map=dict(zip(entries,[symbols[f'fs_{i}'] for i in range(30)]))
    api_map[0x205b958]=symbols['gui_file_dialog']
    usb_hooks={0x20857ec:'usb_decode_cbw',0x2086c20:'usb_get_max_lun',0x2086ee0:'usb_check',
               0x2082052:'usb_raw_read',0x208206a:'usb_raw_write',0x20841ac:'usb_detach',
               0x20878f6:'usb_read10',0x2087af6:'usb_write10',0x2087a2a:'usb_start_stop',
               0x20878c8:'usb_unknown',0x208778c:'usb_prevent_allow',0x2087262:'usb_inquiry',
               0x2087180:'usb_test_ready'}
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
    # Native callback fallback and initial path both use this root string.
    for pc in (0x205adf6,0x205bb0e):
        off=pc-BASE+64
        old=struct.unpack_from('<3H',original,off-4)
        imm=immediate(old[2],[old[0]&0x1fff,old[1]&0x1fff])
        if not imm or imm[0]!=0x220fdec:raise ValueError('dialog root signature changed')
        result[off-4:off+2]=encode_imm(old[2],STATE+544,imm[1])
    # Reserve 128KiB below the original malloc pool, preserving upper bound.
    if image_part(original,0x2008576,0x200857c)!=load(6,0x23fffff):raise ValueError('heap start signature changed')
    result[0x8576+64:0x857c+64]=load(6,EXT+RESERVE-1)
    reset=struct.unpack_from('<I',result,64)[0]
    stage1=BASE+len(original)-64+RESERVE
    tail=trampoline(BASE+len(original)-64,EXT,0)
    end=stage1+len(tail)
    boot=cleanup(BASE+len(original)-64,end,reset)
    payload[BOOT2-EXT:BOOT2-EXT+len(boot)]=boot
    result+=payload+tail
    struct.pack_into('<I',result,64,stage1)
    struct.pack_into('<I',result,20,len(result)-64)
    struct.pack_into('<Q',result,24,checksum(result[64:]))
    validate_knl(result)
    target_file.write_bytes(result)
    metadata={'stage':'experimental-fat16-b-usb','hardware_validation':'pending',
              'source_sha256':backlight['source_sha256'],'donor_sha256':DONOR_SHA,
              'output_sha256':hashlib.sha256(result).hexdigest(),'bytes':len(result),
              'extension':hex(EXT),'reserved_bytes':RESERVE,'state':hex(STATE),
              'supported_media':'SDSC byte addressing, FAT16, 512-byte sectors, <=2 GiB',
              'gui':'native volume popup before FileDialog',
              'usb':'BOT LUN 0 native NAND, LUN 1 whole SDSC card; hardware pending',
              'usb_hooks':{hex(k):v for k,v in usb_hooks.items()},
              'removal':'observed removal latches B off until reboot',
              'clone_fs':hex(FS_NEW),'clone_sd':hex(SD_NEW),'bootstrap':hex(stage1),
              'symbols':{k:hex(v)for k,v in symbols.items()},'a_entries':[hex(x)for x in entries],
              'b_entries':[hex(x)for x in b_entries],
              'fs_relocations':fs_audit,'sd_relocations':sd_audit,'api_calls':calls}
    target_file.with_suffix('.json').write_text(json.dumps(metadata,indent=2)+'\n')
    print(f'Built EXPERIMENTAL candidate: {target_file}; {len(calls)} native API calls redirected')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,default=config.SOURCE)
    p.add_argument('--donor',type=Path,default=config.DONOR)
    p.add_argument('--toolchain',type=Path,default=config.TOOLCHAIN)
    p.add_argument('--output-dir',type=Path,default=BUILD_DIR)
    a=p.parse_args();build(a.source,a.donor,a.toolchain,a.output_dir.resolve())


if __name__=='__main__':main()
