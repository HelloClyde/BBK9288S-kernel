"""Independent zero-change rebuild from qualified assembly and a C registry.

Unrecovered regions are explicit incbin data, never presented as C recovery.
No extension, reset trampoline, hook or change to the native heap is added.
"""
import source_tree
from pathlib import Path
import argparse,hashlib,json,struct,subprocess,sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
import config
from knl_format import validate_knl,checksum
from c33_assembly import qualify,symbols,sha

def integer(value):return int(value,0)if isinstance(value,str)else value

def profile_symbols(profile):
    result={name:integer(address)for name,address in profile['symbols'].items()}
    for record in profile['registry']['records']:
        name,address=record['symbol'],integer(record['entry'])
        if name in result and result[name]!=address:raise ValueError('conflicting named entry')
        result[name]=address
    return result

def validate_profile(image,profile):
    validate_knl(image)
    if hashlib.sha256(image).hexdigest()!=profile['source_sha256']:
        raise ValueError('input is not the pinned original firmware')
    base=integer(profile['base']);body=image[64:]
    start,end=integer(profile['candidate_instruction_start']),integer(profile['candidate_instruction_end'])
    reg=profile['registry'];table=integer(reg['address']);records=reg['records']
    if not base<=start<end<=table or table+len(records)*344>base+len(body):
        raise ValueError('overlapping or out-of-image rebuild regions')
    if (reg['stride'],reg['entry_offset'],reg['caption_offset'])!=(344,4,308):
        raise ValueError('unsupported builtin ABI')
    names=profile_symbols(profile)
    if len({r['symbol']for r in records})!=len(records):raise ValueError('duplicate registry symbol')
    for i,record in enumerate(records):
        if record['index']!=i:raise ValueError('registry index mismatch')
        raw=body[table-base+i*344:table-base+(i+1)*344]
        if struct.unpack_from('<I',raw,4)[0]!=names[record['symbol']]:
            raise ValueError(f'entry mismatch for {record["symbol"]}')
        if raw[308:].split(b'\0',1)[0]!=record['caption'].encode('gbk'):
            raise ValueError(f'caption mismatch at record {i}')
    if not all(start<=address<end and not address&1 for address in names.values()):
        raise ValueError('named code symbol outside the instruction window')
    occupied=set()
    for slot in profile['pointer_slots']:
        address=integer(slot['address']);symbol=slot['symbol']
        if address%4 or not base<=address<start-3 or address in occupied:
            raise ValueError('invalid or duplicate export slot')
        occupied.add(address)
        if struct.unpack_from('<I',body,address-base)[0]!=names[symbol]:
            raise ValueError('export pointer differs from the named routine')
    return names

def incbin(path,start,size):
    if not size:return []
    # Generated paths are relative to the build working directory, quoted.
    return [f'.incbin "{path}", {start}, {size}']

def emit_app_registry(body,base,reg,out,*,icon_fields=None):
    table=integer(reg["address"]);count=len(reg["records"])
    c=['/* Factory AppEntry: PFUN int(int), filename[300], title[32], icon. */',
       '#include "native_registry.h"']
    if icon_fields:
        c += ['#include "native_builtin_images.h"','#include "native_option_images.h"',
              '#include "native_resource_window_rom.h"']
    c += [f'extern int {r["symbol"]}(int);'for r in reg['records']]
    c += ['__attribute__((section(".native_apps"),used,aligned(4)))',
          f'const native_app_record native_builtin_apps[{count}]={{']
    def values(raw):return ','.join(f'0x{n:02x}'for n in raw)
    for record in reg['records']:
        i=record['index'];raw=body[table-base+i*344:table-base+(i+1)*344]
        icon=struct.unpack_from("<i",raw,340)[0]
        if icon_fields and i in icon_fields:
            expected,member=icon_fields[i]
            if icon!=expected:raise ValueError('builtin icon does not match its original record')
            icon=member
        c += [f' /* {i}: {record["symbol"]} */',
            '{'+f'.attr=(char)0x{raw[0]:02x},.reserved={{'+values(raw[1:4])+'},'+f'.entry={record["symbol"]},',
            '.filename={'+values(raw[8:308])+'},',
            '.title={'+values(raw[308:340])+'},'+f'.icon={icon}'+'},']
    c+=['};']
    (out/'native_registry.c').write_text('\n'.join(c)+'\n',encoding='ascii',newline='\n')

def generate_sources(image,profile,opcode_map,out):
    names=validate_profile(image,profile);base=integer(profile['base']);body=image[64:]
    start,end=integer(profile['candidate_instruction_start']),integer(profile['candidate_instruction_end'])
    reg=profile['registry'];table=integer(reg['address']);count=len(reg['records'])
    (out/'original-body.bin').write_bytes(body)
    labels={}
    for name,address in names.items():labels.setdefault(address,[]).append(name)
    pre=['.section .native_prelude,"a",@progbits'];cursor=0
    for slot in sorted(profile['pointer_slots'],key=lambda x:integer(x['address'])):
        offset=integer(slot['address'])-base
        pre+=incbin('original-body.bin',cursor,offset-cursor)
        pre.append('.long '+slot['symbol']);cursor=offset+4
    pre+=incbin('original-body.bin',cursor,start-base-cursor)
    (out/'prelude.s').write_text('\n'.join(pre)+'\n',encoding='ascii',newline='\n')
    instructions=['.section .native_instructions,"ax",@progbits',
        '; Fixed-address instruction view; mixed data is not yet classified.',
        '; Relative numeric operands preserve encoded fields, not relocations.']
    stats={'candidate_words':0,'mnemonic_words':0,'explicit_raw_words':0};fallbacks={}
    listing=[]
    for address in range(start,end,2):
        for name in labels.get(address,[]):
            instructions += [f'.globl {name}',f'.type {name},@function',name+':']
        word=struct.unpack_from('<H',body,address-base)[0];entry=opcode_map['entries'][word]
        stats['candidate_words']+=1
        decoded=entry['disassembly']
        if entry['fallback']is None:
            asm=entry['assembly'];stats['mnemonic_words']+=1
        else:
            asm=f'.short 0x{word:04x}';stats['explicit_raw_words']+=1
            fallbacks[entry['fallback']]=fallbacks.get(entry['fallback'],0)+1
        instructions.append(f' {asm} ; {address:08x}: {word:04x} {decoded}')
        listing.append(f'{address:08x} {word:04x} {decoded}'+(' ; RAW: '+entry['fallback']if entry['fallback']else''))
    (out/'instructions.s').write_text('\n'.join(instructions)+'\n',encoding='ascii',newline='\n')
    (out/'instructions.lst').write_text('\n'.join(listing)+'\n',encoding='ascii',newline='\n')
    data=['.section .native_rodata_head,"a",@progbits']+incbin('original-body.bin',end-base,table-end)
    tail_start=table-base+count*344
    data+=['.section .native_rodata_tail,"a",@progbits']+incbin('original-body.bin',tail_start,len(body)-tail_start)
    (out/'data.s').write_text('\n'.join(data)+'\n',encoding='ascii',newline='\n')
    emit_app_registry(body,base,reg,out)
    layout=[f'ENTRY(native_reset)\nSECTIONS {{\n . = {base:#x};',
        ' .native_prelude : { *(.native_prelude) }',
        f' ASSERT(. == {start:#x}, "prelude extent changed")',
        ' .native_instructions : { *(.native_instructions) }',
        f' ASSERT(. == {end:#x}, "fixed-address code extent changed")',
        ' .native_rodata_head : { *(.native_rodata_head) }',
        f' ASSERT(. == {table:#x}, "registry address changed")',
        ' .native_apps : { *(.native_apps) }',
        f' ASSERT(SIZEOF(.native_apps) == {count*344}, "registry ABI changed")',
        ' .native_rodata_tail : { *(.native_rodata_tail) }',
        f' ASSERT(. == {base+len(body):#x}, "original body extent changed")',
        ' /DISCARD/ : { *(.comment*) *(.note*) *(.llvm_addrsig) }','}']
    (out/'native.ld').write_text('\n'.join(layout)+'\n',encoding='ascii',newline='\n')
    stats['raw_reasons']=fallbacks
    return names,stats

def build(source,profile_path,tc,qemu,out,refresh=False):
    source,profile_path,tc,qemu,out=map(lambda p:Path(p).resolve(),(source,profile_path,tc,qemu,out))
    if source.is_relative_to(out)or profile_path.is_relative_to(out):
        raise ValueError('build output must not contain an input')
    image=source.read_bytes();original_sha=hashlib.sha256(image).hexdigest()
    profile=json.loads(profile_path.read_text(encoding='utf-8'));validate_profile(image,profile)
    out.mkdir(parents=True,exist_ok=True)
    opcode_map=qualify(qemu,source,tc,out,refresh)
    names,stats=generate_sources(image,profile,opcode_map,out)
    for name in ('prelude','instructions','data','native_registry'):
        path=out/(name+('.c'if name=='native_registry'else'.s'))
        flags=['-O0','-ffreestanding','-fno-builtin','-fno-stack-protector']if name=='native_registry'else[]
        subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf',*flags,*source_tree.sources(ROOT/'firmware-rebuild/src').includes,
            '-c',str(path),'-o',str(out/(name+'.o'))],cwd=out,check=True)
    subprocess.run([str(tc/'ld.lld.exe'),'-T',str(out/'native.ld'),
        '-Map='+str(out/'native.map'),*(str(out/(n+'.o'))for n in ('prelude','instructions','data','native_registry')),
        '-o',str(out/'native.elf')],cwd=out,check=True)
    subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary',str(out/'native.elf'),str(out/'rebuilt-body.bin')],check=True)
    body=(out/'rebuilt-body.bin').read_bytes();expected=image[64:]
    if body!=expected:
        at=next((i for i,(a,b)in enumerate(zip(body,expected))if a!=b),min(len(body),len(expected)))
        raise ValueError(f'zero-change rebuild differs at body offset {at:#x}')
    linked=symbols(out/'native.elf',tc/'llvm-readelf.exe')
    for name,address in names.items():
        if linked.get(name)!=address:raise ValueError('linked symbol moved: '+name)
    header=bytearray(image[:64]);struct.pack_into('<I',header,20,len(body));struct.pack_into('<Q',header,24,checksum(body))
    rebuilt=bytes(header)+body;validate_knl(rebuilt)
    assert rebuilt==image
    target=out/'kernel-9288s-native-rebuilt.bin';target.write_bytes(rebuilt)
    meta={'output_sha256':sha(target),'symbols':{name:hex(address)for name,address in linked.items()},
          'kind':'original zero-change reconstruction; not the alpha extension firmware'}
    target.with_suffix('.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf-8',newline='\n')
    generated=('prelude.s','instructions.s','instructions.lst','data.s','native_registry.c','native.ld')
    report={'result':'PASS','profile':profile['id'],'input_sha256':original_sha,'output_sha256':sha(target),
        'profile_sha256':sha(profile_path),'build_recipe_sha256':sha(Path(__file__)),
        'registry_header_sha256':sha(source_tree.sources(ROOT/'firmware-rebuild/src').file('native_registry.h')),
        'binary_bytes':len(rebuilt),'body_from_linked_ELF':True,'byte_identical':True,
        'KNL_header_length_and_checksum_rebuilt':True,'original_heap_preserved':profile['runtime_heap'],
        'new_hooks':0,'new_reset_trampoline':False,'extension_reservation_bytes':0,
        'registry_records_compiled_from_C':len(profile['registry']['records']),
        'symbolic_export_slots':len(profile['pointer_slots']),'instruction_view':stats,
        'opcode_qualification':opcode_map['summary'],
        'linked_symbols':{name:hex(address)for name,address in names.items()},
        'generated_sources':{name:sha(out/name)for name in generated},
        'remaining_work':['classify mixed code/data','recover function/structure semantics',
            'recover relocations before moving old code','migrate new features; not included in this baseline'],
        'physical_device':False}
    assert sha(source)==original_sha
    (out/'rebuild-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,default=config.SOURCE)
    p.add_argument('--profile',type=Path,default=ROOT/'firmware-rebuild/profiles/9288s-20060802.json')
    p.add_argument('--toolchain',type=Path,default=config.TOOLCHAIN)
    p.add_argument('--qemu',type=Path,default=config.QEMU)
    p.add_argument('--out',type=Path,default=ROOT/'firmware-rebuild/build/baseline')
    p.add_argument('--refresh-opcodes',action='store_true');a=p.parse_args()
    report=build(a.source,a.profile,a.toolchain,a.qemu,a.out,a.refresh_opcodes)
    print(json.dumps({k:report[k]for k in ('result','binary_bytes','output_sha256','registry_records_compiled_from_C','instruction_view')},indent=2))

if __name__=='__main__':main()
