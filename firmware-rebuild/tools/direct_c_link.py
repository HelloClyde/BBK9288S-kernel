"""Link the audited C sources without building the retired assembly modules.

A separate vendor object for the exact layout is mandatory. It is obtained
from a validated compatibility build and kept out of the source archive.
Only emit a guest image when every byte matches the accepted reduced link.
"""
from legacy_sources import flat_sources
import argparse
import json
import struct
import subprocess
from pathlib import Path

import build_system_c as whole
import config
import fixed_ram
import image_map
import link_reduced as reduced
from c33_assembly import qualify, symbols
from c33_link_relocations import repair
from knl_format import checksum, validate_knl
from llvm_response_link import run_linker
from native_flow import Image
from rebuild_native import emit_app_registry, validate_profile
from rebuild_subsystems import subsystem_layout, validate_spec
from link_reduced import sha, load, require, allocated, BASE

FW=config.ROOT/'firmware-rebuild'
TC=config.TOOLCHAIN
MANIFEST='9f7f5f12797e8fdc6d124a683896d17678b2c9b0fae531d15fe8e384e37a9ebb'

def inputs(layout,external,reference,reference_sha256):
    path=FW/'profiles/direct-layout-9288s.json'
    require(sha(path.read_bytes())==MANIFEST,'layout inventory changed')
    plan=load(path)
    row=plan['layouts'][layout]
    raw=reference.read_bytes()
    require(sha(raw)==reference_sha256,'changed reference receipt')
    ref=json.loads(raw)
    profile=FW/'profiles/system-c-recovery-9288s.json'
    require(ref['layout']==layout and ref['profile']==sha(profile.read_bytes()),'reference layout or profile mismatch')
    require(ref['removed']==plan['retired'] and ref['initializers_checked']==22110,'reference inventory mismatch')
    require(ref['entries']==len(load(profile)['functions']),'reference entry count mismatch')
    row.update(expected_kernel=ref['kernel'],external_sha256=ref['external_sha256'],
               payload=ref['external_payload_sha256'],receipt=reference_sha256)
    require(sha(external.read_bytes())==row['external_sha256'],'missing or stale external object')
    require(allocated(external)=={'.recovered_0346':(0,3186,1,6)},'unexpected external object sections')
    image=config.SOURCE.read_bytes()
    require(sha(image)==reduced.FACTORY==plan['factory'],'factory data changed')
    return plan,row,image

def regions(plan,profile):
    bounds=[int(x,16) for x in plan['boundaries']]
    require(bounds[0]==int(profile['candidate_instruction_start'],16) and
            bounds[-1]==int(profile['candidate_instruction_end'],16),'section inventory extent')
    require(len(bounds)==609 and all(a<b and not (a|b)&1 for a,b in zip(bounds,bounds[1:])),
            'nonmonotonic or odd section boundary')
    return [dict(start=a,end=b,section=f'.recovered_{i:04d}') for i,(a,b) in enumerate(zip(bounds,bounds[1:]))]

def prepare_objects(out,plan,image,spec,address):
    body=image[64:]
    profiles=FW/'profiles'
    profile=load(profiles/'9288s-20060802.json')
    validate_profile(image,profile)
    api=load(profiles/'subsystems-9288s.json')
    names=validate_spec(image,profile,api)
    roots={int(f['start'],16):f['name'] for f in spec['functions']}
    aliases={k:roots[v] for k,v in names.items() if v in roots}
    segments=regions(plan,profile)
    layout='\n'.join(subsystem_layout(profile,api,body,segments))+'\n'
    src=flat_sources(FW/'src')
    code=out/'opcode-check'
    code.mkdir(exist_ok=True)
    op=qualify(config.QEMU,config.SOURCE,TC,code)
    memory=Image(body,BASE,segments[0]['start'],segments[-1]['end'],op['entries'])
    memory.code_end=int(api['executable_end'],16)
    slots=whole.validated_ROM_pointer_slots(body,BASE,spec,api,memory)
    adapters=whole.validated_API_adapter_slots(body,BASE,spec,api)
    for at,r in adapters.items():
        require(slots[at]['original_target']==r['original_target'],'API address changed')
        aliases[r['original_symbol']]=r['provider']
    def group(field):
        return {a:r for a,r in slots.items() if field in r}
    callbacks=whole.validate_C_callback_contracts(spec,group('provider'),src,out/'ROM-callback-C-types')
    course=group('course_app_provider')
    whole.courses.emit_registry(body,BASE,course,src,out)
    emit_app_registry(body,BASE,profile['registry'],out)
    (out/'abi_checks.c').write_text('#include "native_subsystems.h"\n',encoding='utf-8')
    whole.generate_api_registry(api,out,spec,src)
    args=(spec['runtime_table'],course,group('dictionary_method_provider'),
          group('dictionary_configure_provider'),group('dictionary_count_provider'),
          group('dictionary_classify_provider'),whole.physical_profile(spec))
    require(all(args),'required fixed tables absent')
    layout,_,_=whole.whole_layout(layout,spec,address,aliases,names,*args,True,True,True,True)
    script=reduced.rewrite(layout,plan['retired'])
    (out/'direct.ld').write_text(script,encoding='utf8',newline='\n')
    objects=whole.whole_objects(out,src,spec,*args,callbacks,True,[],[],omit_jump_tables=True)
    require(all(p.is_relative_to(out) and p.suffix=='.o' for p in objects),'unexpected non-C object')
    require(not any(p.name in ('unclassified.o','prefix.o','data.o','prefix_tail.o') for p in objects),
            'legacy object supplied')
    return objects,callbacks

def assemble(out,layout,external,plan,row,image,spec,probe):
    objects,callbacks=prepare_objects(out,plan,image,spec,int(row['address'],16))
    # Check the input objects before lld can discard a retired section.
    from direct_sources import source_inventory
    origins=source_inventory(FW,out,objects,external,plan['retired'],allocated)
    # No retired assembler inputs or whole-image ELF in the response file.
    require(sha(external.read_bytes())==row['external_sha256'],'changed external provider')
    elf=out/'direct.elf'
    args=['--emit-relocs','-T',str(out/'direct.ld'),'-Map='+str(out/'direct.map'),*objects,external,'-o',str(elf)]
    run_linker(TC/'ld.lld.exe',args,out/'direct.rsp')
    reloc=repair(elf)
    sections=allocated(elf)
    require([k for k in sections if k.startswith('.recovered_')]==['.recovered_0346'],'legacy text included')
    require(sections['.recovered_0346']==(0x2065ad6,0x2066748,1,6),'external module moved')
    tmp=out/'direct.body'
    subprocess.run([TC/'llvm-objcopy.exe','-O','binary',elf,tmp],check=True)
    body=tmp.read_bytes()
    head=bytearray(image[:64])
    struct.pack_into('<I',head,20,len(body))
    struct.pack_into('<Q',head,24,checksum(body))
    candidate=head+body
    validate_knl(candidate)
    require(sha(body[0x65ad6:0x66748])==row['payload'],'unexpected external payload')
    require(sha(candidate)==row['expected_kernel'],'image differs from accepted guest link')
    removed=0
    for a,b,n in plan['retired']:
        start,end=int(a,16),int(b,16)
        require(n not in sections and BASE<=start<end<=BASE+len(body),'retired section '+n)
        require(not any(body[start-BASE:end-BASE]),'nonzero retired region '+n)
        removed+=end-start
    symbols_c=symbols(elf,TC/'llvm-readelf.exe')
    for name,value in probe['symbols'].items():
        require(symbols_c[name]==int(value,16),'moved C provider '+name)
    require(len(probe['symbols'])==len(spec['functions']),'C profile mismatch')
    checked=reduced.check_initializers(body,plan['retired'])
    ram=fixed_ram.audit(spec,elf)
    whole.clock_owner.audit(whole.clock_owner.ELF32(elf.read_bytes()),False)
    whole.rom_calls.verify(elf,callbacks,body)
    whole.initial_records.verify(elf,image[64:],body,spec)
    budget=image_map.audit(elf.read_bytes(),body,spec,int(row['address'],16))
    require(budget['named_ram_bytes']==ram['total_bytes'],'RAM accounting mismatch')
    require(budget['payload_bytes']['external']==3186,'external module size mismatch')
    from direct_ranges import attribute
    origins['executable_map']=attribute(out,external,origins,(out/'direct.map').read_text('utf8'),
                                        elf.read_bytes(),body,allocated,image_map.sections,layout)
    manifest=json.dumps(origins,sort_keys=True,indent=2).encode('utf8')+b'\n'
    (out/'source-inventory.json').write_bytes(manifest)
    proof=dict(sources=sha(manifest),memory_budget=budget,reference=row['receipt'],layout=layout,factory=sha(image),profile=probe['profile_sha256'],external=sha(external.read_bytes()),
               result='PASS',kernel=sha(candidate),elf=sha(elf.read_bytes()),linker=sha((out/'direct.ld').read_bytes()),
               entries=len(probe['symbols']),relocations=len(reloc),external_bytes=3186,
               initializers_checked=checked,ram_bytes=ram['total_bytes'],callback_slots=len(callbacks),
               removed=len(plan['retired']),removed_bytes=removed,objects=len(objects),whole_system_C_complete=False,
               scope=__doc__)
    (out/'guest-only.knl').write_bytes(candidate)
    (out/'direct.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf8')
    return proof

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--layout',choices=reduced.LAYOUTS,required=True)
    p.add_argument('--external',type=Path,required=True,help='single approved vendor section object for this layout')
    p.add_argument('--reference',type=Path,required=True,help='verified link_reduced.py report for this layout')
    p.add_argument('--reference-sha256',required=True,help='trusted digest from the matching build evidence')
    a=p.parse_args()
    external=a.external.resolve()
    plan,row,image=inputs(a.layout,external,a.reference,a.reference_sha256)
    output=a.out.resolve()
    output.mkdir(parents=True,exist_ok=False)
    profile=FW/'profiles/system-c-recovery-9288s.json'
    spec=load(profile)
    probe=whole.link_C(output/'C',address=int(row['address'],16),profile=profile,image_link=True)
    proof=assemble(output,a.layout,external,plan,row,image,spec,probe)
    print(a.layout,proof['result'],proof['kernel'],flush=True)

if __name__=='__main__':main()
