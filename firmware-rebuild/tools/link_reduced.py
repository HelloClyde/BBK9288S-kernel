"""Relink an existing verified layout for isolated guest testing only.

Omit a pinned inventory of replaced sections at link time. Keep absolute data,
IRAM load addresses and program addresses stable. The original inputs, account
module, unclassified ranges and fixed resources remain dependencies. No claim
of complete dynamic reachability, boot compatibility or flash safety.
"""
import argparse
import hashlib
import json
import re
import struct
import subprocess
from pathlib import Path
import config
import rom_tail
import rom_app_data,rom_media,rom_calls,initial_records
import format_rom,audio_rom,gui_rom_data,rom_fs_usb,ros_roots,fixed_ram
from c33_assembly import symbols
from c33_link_relocations import repair
from knl_format import checksum,validate_knl
from llvm_response_link import run_linker

FACTORY='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
REMOVALS='abd0b3086171d8df6aec2874cb9fe033b5a43ddd1b0fae61d21bd5d47a74ea83'
BASE=0x2000000
LAYOUTS=('system-linked','system-moved')

def require(ok,reason):
    if not ok:
        raise ValueError(reason)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def load(path):
    return json.loads(path.read_bytes())

def allocated(path):
    data=path.read_bytes()
    require(data[:6]==b'\x7fELF\x01\x01','requires little-endian ELF32')
    offset,=struct.unpack_from('<I',data,32)
    stride,count,table=struct.unpack_from('<HHH',data,46)
    require(stride==40 and 0<table<count and offset+count*stride<=len(data),'invalid section headers')
    rows=[struct.unpack_from('<10I',data,offset+i*stride) for i in range(count)]
    names=rows[table][4]
    result={}
    for index,kind,flags,addr,_,size,*_ in rows:
        if not flags&2 or not size:
            continue
        start=names+index
        name=data[start:data.index(0,start,names+rows[table][5])].decode()
        require(name not in result,'duplicate allocated section '+name)
        result[name]=(addr,addr+size,kind,flags)
    return result

# Entire original reset and fault block now has seven C/CPU providers.
# The four additional tail sections contain obsolete branch tables only.
# Mixed spans are split. Only four separately named read-only branch blocks may be omitted.
REPLACED={'.native_after_speech_0': (33572490, 33572756), '.recovered_0600': (34182120, 34182368), '.recovered_0602': (34183252, 34183724), '.recovered_0604': (34183788, 34183848), '.recovered_0606': (34183868, 34183976)}

def removal_plan(sections):
    omit=[]
    for name,(start,end,kind,flags) in sorted(sections.items(),key=lambda item:item[1][0]):
        if name=='.fs_tail' or (name.startswith('.recovered_') and 0x2004794<=start<0x2099016 and name!='.recovered_0346'):
            require(flags&4 and kind==1 and start<end<=0x2099016,'unexpected old code section')
            omit.append((hex(start),hex(end),name))
    require(sha(json.dumps(omit,separators=(',',':')).encode())==REMOVALS,'old section list changed')
    for name,(first,last) in REPLACED.items():
        require(sections[name][:2]==(first,last),'unexpected retained boundary '+name)
        omit.append((hex(first),hex(last),name))
    tables={**rom_app_data.GAPS,**rom_tail.GAPS,**gui_rom_data.GAPS,**audio_rom.GAPS,**format_rom.GAPS,
            '.rom_old_usb_bot':(0x224e9d4,0x224eb40)}
    require(len(tables)==45 and rom_tail.CLOCK_REGION not in tables,'retired branch table count')
    require(sections[rom_tail.CLOCK_REGION]==(0x2099080,0x2099100,1,2),'clock/pixel data must be read-only')
    for name,(first,last) in tables.items():
        require(sections[name]==(first,last,1,2),'unexpected retired table '+name)
        omit.append((hex(first),hex(last),name))
    return sorted(omit,key=lambda x:int(x[0],16))

def rewrite(text,omit):
    for _,end,name in omit:
        pattern=r'(?m)^ '+re.escape(name)+r' : \{ \*\('+re.escape(name)+r'\) \}$'
        text,n=re.subn(pattern,' . = '+end+';',text)
        require(n==1,'linker script mismatch '+name)
    mark=' /DISCARD/ : {'
    require(text.count(mark)==1,'discard rule missing or ambiguous')
    return text.replace(mark,mark+' *('+' '.join(name for _,_,name in omit)+')')

def check_initializers(body,omit):
    # The reset copy covers 88,440 bytes of initialized RAM. In particular the
    # third font descriptor is not exercised by the default font search.
    intervals=[(int(a,16),int(b,16))for a,b,_ in omit]
    begin=0x225270c
    count=88440//4
    for i,word in enumerate(struct.unpack_from('<%dI'%count,body,begin-BASE)):
        if 0x200468a<=word<0x225270c and any(a<=word<b for a,b in intervals):
            raise ValueError('initializer %#x refers to discarded %#x'%(begin+4*i,word))
    return count

def link(fw,layout,destination):
    require(layout in LAYOUTS,'unknown layout')
    built=fw/'build'/layout
    profile=fw/'profiles/system-c-recovery-9288s.json'
    spec=load(profile)
    report=load(built/'system-C-build-validation.json')
    ref=(built/'kernel-system-C.bin').read_bytes()
    require(report['result']=='PASS' and report['output_sha256']==sha(ref),'build receipt mismatch')
    require(report['C_profile_sha256']==sha(profile.read_bytes()),'changed profile')
    require(report['input_sha256']==spec['source_sha256']==FACTORY,'unexpected factory image')
    validate_knl(ref)
    sec=allocated(built/'system-C.elf')
    rom_tail.verify(built/'system-C.elf',ref[64:],ref[64:])
    rom_fs_usb.verify(built/'system-C.elf',ref[64:],ref[64:])
    omit=removal_plan(sec)
    script=rewrite((built/'system-C.ld').read_text('utf8'),omit)
    args=[json.loads(line)for line in (built/'system-C-link.rsp').read_text('utf8').splitlines()]
    require(args[0:2]==['--emit-relocs','-T'] and args[-2]=='-o','unexpected response file')
    objects=[Path(p).resolve() for p in args[4:-2]]
    require(bool(objects) and all(p.is_relative_to(built) and p.is_file() and p.suffix=='.o' for p in objects),'invalid object path')
    out=destination/layout
    out.mkdir(parents=True,exist_ok=False)
    path=out/'new.ld'
    path.write_text(script,encoding='utf8')
    tc=config.TOOLCHAIN
    elf=out/'new.elf'
    run_linker(tc/'ld.lld.exe',['--emit-relocs','-T',str(path),'-Map='+str(out/'new.map'),*objects,'-o',str(elf)],out/'link.rsp')
    reloc=repair(elf)
    removed={name for _,_,name in omit}
    require(allocated(elf)=={k:v for k,v in sec.items() if k not in removed},'section addresses changed')
    tmp=out/'new.body'
    subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary',str(elf),str(tmp)],check=True)
    data=tmp.read_bytes()
    expected=bytearray(ref[64:])
    total=0
    for start,end,_ in omit:
        a,b=int(start,16),int(end,16)
        expected[a-BASE:b-BASE]=bytes(b-a)
        total+=b-a
    require(data==expected,'bytes changed outside the allowed omissions or gaps were not cleared')
    tail_proof=rom_tail.verify(elf,ref[64:],data,reduced=True)
    # Whole-input validators expect the original unmodified factory body.
    # The layout-specific baseline for omission checking is still ref.
    factory=config.SOURCE.read_bytes()
    require(sha(factory)==FACTORY,'factory source changed')
    table_proof={m.__name__:m.verify(elf,factory[64:],data,reduced=True) for m in [gui_rom_data,audio_rom,format_rom,rom_app_data]}
    table_proof['ROS']=ros_roots.verify(elf,ref[64:],data)
    table_proof['RAM']=fixed_ram.audit(spec,elf)
    table_proof['callbacks']=rom_calls.verify(elf,report['typed_ROM_callback_actual_C_contracts'],data)
    table_proof['media']=rom_media.verify(elf,factory[64:],data)
    table_proof['startup']=initial_records.verify(elf,factory[64:],data,spec)
    checked=check_initializers(data,omit)
    found=symbols(elf,tc/'llvm-readelf.exe')
    orig=load(built/'kernel-system-C.json')['symbols']
    for f in spec['functions']:
        name=f['name']
        require(found[name]==int(orig[name],0),'provider moved '+name)
    head=bytearray(ref[:64])
    struct.pack_into('<Q',head,24,checksum(data))
    image=head+data
    validate_knl(image)
    # The vendor object contains absolute destinations into this layout.
    # Preserve it separately as a local build product, never as source.
    vendor=out/'external.o'
    require((built/'unclassified.o').resolve() in objects,'missing external input')
    subprocess.run([tc/'llvm-objcopy.exe','--only-section=.recovered_0346','--strip-all',
                    built/'unclassified.o',vendor],check=True)
    require(allocated(vendor)=={'.recovered_0346':(0,3186,1,6)},'unexpected external object')
    expected_part=data[0x65ad6:0x66748]
    part=subprocess.check_output([tc/'llvm-objcopy.exe','-O','binary',vendor,'-'])
    require(part==expected_part and len(part)==3186,'external object mismatch')
    proof=dict(external_sha256=sha(vendor.read_bytes()),external_payload_sha256=sha(part),registries=table_proof,fixed_clock_input_and_drawing_data=tail_proof,source=sha(ref),kernel=sha(image),elf=sha(elf.read_bytes()),layout=layout,
               removed_bytes=total,removed=omit,entries=len(spec['functions']),relocations=len(reloc),
               initializers_checked=checked,imports=spec['imports'],profile=report['C_profile_sha256'],
               whole_system_C_complete=False,scope=__doc__)
    (out/'report.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf8')
    (out/'guest-only.knl').write_bytes(image)
    return proof

def main():
    p=argparse.ArgumentParser(description=__doc__)
    fw=config.ROOT/'firmware-rebuild'
    p.add_argument('--out',type=Path,default=fw/'build'/'guest-reduced',help='new folder only')
    p.add_argument('--layout',choices=LAYOUTS,help='default is both')
    args=p.parse_args()
    destination=args.out.resolve()
    destination.mkdir(parents=True,exist_ok=False)
    for k in ([args.layout] if args.layout else LAYOUTS):
        proof=link(fw,k,destination)
        print(k,proof['removed_bytes'],proof['kernel'],flush=True)
if __name__=='__main__':
    main()
