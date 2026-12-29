# SPDX-License-Identifier: Apache-2.0
"""Offline C33 development link. Retains one opaque vendor object.

Prepare an input directory once from an accepted typed resource build.
A new source tree can change C function lengths and retire unused symbolic
aliases. Both layouts share the same C compilation and external object.
No original KNL, earlier executable or emulator is used in 'build'.
"""
import argparse
from io import BytesIO
import re
import struct
import subprocess
from pathlib import Path

from elftools.elf.elffile import ELFFile
import external_link as ext
import fixed_c_data_symbols as owners
import provider_interface
import ros_roots
import geometry_probe
import nls_probe
import usb_probe
import media_probe
import window_probe
import display_probe
import launcher_probe
import mmio_ports
import compiler_integer_exports
import audio_exports
import support_sections
import bda_exports
import dictionary_exports
import resource_build as base
from resource_build import FW, LAYOUTS, need, pin, digest, existing, persist, load

PROFILE = FW/'profiles/system-c-recovery-9288s.json'
VENDOR = 'external.o'
PLAN = 'portable.json'


def source_hash():
    roots = ['src','profiles','tools','abi']
    files = sorted(f for name in roots for f in (FW/name).rglob('*')
                   if f.is_file() and f.suffix in ('.py','.h','.c','.inc','.json','.ld'))
    return digest(''.join(f.relative_to(FW).as_posix()+' '+pin(f)+'\n' for f in files).encode())


def prepare(args):
    source, out = args.resources.resolve(), args.out.resolve()
    doc = base.check_bundle(source, args.manifest_sha256)
    need(doc.get('resource_format') in (base.SOURCE_MODE,base.NLS_MODE), 'typed declarations required')
    profile = load(args.profile)
    need(pin(args.profile)==doc['profile'], 'baseline profile')
    key = LAYOUTS[0]
    need(pin(args.elf)==doc['layouts'][key]['budget']['elf'], 'baseline executable')
    report = load(args.validation)
    need(report['C_profile_sha256']==doc['profile'], 'validation profile')
    obj = existing(source,key+'/external.o').read_bytes()
    with args.elf.open('rb') as stream:
        linked = ELFFile(stream)
        need(linked.get_section_by_name(ext.SECTION).data()==ELFFile(BytesIO(obj)).get_section(2).data(),
             'vendor input does not match accepted link')
        refs = ext.references(report,profile,linked)
    relocatable = ext.relocatable(obj,refs)
    out.mkdir(parents=True,exist_ok=False)
    copied = {}
    for name, stamp in doc['files'].items():
        if name.endswith('/external.o'):
            continue
        target = out/name
        target.parent.mkdir(parents=True,exist_ok=True)
        raw = existing(source,name).read_bytes()
        need(digest(raw)==stamp, 'changed input '+name)
        with target.open('xb') as f:
            f.write(raw)
        copied[name] = stamp
    with (out/VENDOR).open('xb') as f:
        f.write(relocatable)
    copied[VENDOR] = digest(relocatable)
    copied['base-profile.json'] = digest(args.profile.read_bytes())
    with (out/'base-profile.json').open('xb') as f:
        f.write(args.profile.read_bytes())
    doc.update(files=copied,reference_contract=ext.CONTRACT,
               original_manifest=args.manifest_sha256,reference_table=refs,
               validation=pin(args.validation),external_bytes=ext.SIZE)
    print(persist(out/PLAN,doc))


def check(folder, stamp):
    path=existing(folder,PLAN)
    need(pin(path)==stamp,'portable manifest hash')
    doc=load(path)
    need(doc['reference_contract']==ext.CONTRACT==ext.signature(doc['reference_table']),
         'external link contract')
    need(doc.get('resource_format') in (base.SOURCE_MODE,base.NLS_MODE), 'expected C declarations')
    names=({VENDOR,'base-profile.json','template.hdr','tables/native_recovered_api_prototypes.h'}
           | {'tables/'+q+'.c' for q in base.GENERATED_C} | base.typed_files()
           | {k+'/direct.ld' for k in LAYOUTS})
    need(names==set(doc['files']) and names|{PLAN}=={f.relative_to(folder).as_posix()
         for f in folder.rglob('*') if f.is_file()},'portable input set')
    need(len(doc['order'])==len(set(doc['order']))==608 and set(doc['order'])==set(doc['objects']),
         'object count')
    for name,h in doc['files'].items():
        need(pin(existing(folder,name))==h, 'changed resource '+name)
    need(doc['profile']==doc['files']['base-profile.json'], 'base profile identity')
    return doc


def retired(old, new):
    need(old.keys()==new.keys(), 'profile fields')
    need(all(old[k]==new[k] for k in old if k not in ('bindings','functions')), 'profile changes outside bindings')
    a,b=old['bindings'],new['bindings']
    need(all(a.get(k)==v for k,v in b.items()), 'new or redirected binding')
    removed={k:a[k] for k in sorted(a.keys()-b.keys())}
    for name,target in removed.items():
        need(all(re.fullmatch(r'[a-zA-Z_]\w*',s) for s in (name,target)), 'non-symbolic binding')
    # An obsolete annotation can disappear together with its exact alias.
    for before, after in zip(old['functions'],new['functions'],strict=True):
        if before==after:
            continue
        previous=dict(before)
        alias=previous.pop('future_same_type_old_symbol_binding',None)
        need(previous==after and alias in removed and removed[alias]==before['name'],
             'function signature, position or metadata changed')
    return removed


def fixed_tables(old, new):
    """The probe may stop importing tables already defined in both full links."""
    keys = {row.name: hex(row.address) for row in owners.FIXED_DATA
            if row.name.startswith('native_dictionary_')}
    first, last = old['bindings'], new['bindings']
    need(len(keys)==4, 'dictionary table set')
    for bindings in (first,last):
        present = keys.keys() & bindings.keys()
        need(not present or (present==keys.keys() and all(bindings[k]==v for k,v in keys.items())),
             'partial or redirected dictionary tables')
    if not keys.keys().isdisjoint(last):
        need(not keys.keys().isdisjoint(first), 'dictionary imports reintroduced')
        return {}
    return {k:v for k,v in keys.items() if k in first}


def rewrite(text, removed):
    for name, target in removed.items():
        line=name+' = '+target+';\n'
        need(text.count('\n'+line)==1,'missing or ambiguous alias '+name)
        text=text.replace('\n'+line,'\n')
    return text


def emit(objects, folder, out, key, doc, tc, spec, removed):
    d=out/key
    d.mkdir()
    script=d/'direct.ld'
    text=(folder/key/'direct.ld').read_text('utf8')
    slots, aliases = bda_exports.inventory(spec)
    text=bda_exports.remove_aliases(support_sections.separate(text), aliases)
    script.write_text(ext.replace_absolute_imports(media_probe.portable_layout(window_probe.portable_layout(rewrite(text,removed))),spec),encoding='utf8',newline='\n')
    elf=d/'output.elf'
    base.run_linker(tc/'ld.lld.exe',['--emit-relocs',*ext.externals(doc['reference_table']),
                    '-T',script,'-Map='+str(d/'output.map'), *objects, out/'provider.o',
                    '-o',elf],d/'link.rsp')
    fixes=base.repair(elf)
    support=support_sections.audit(elf,d/'output.map',objects)
    body=subprocess.check_output([tc/'llvm-objcopy.exe','-O','binary',elf,'-'])
    header=bytearray((folder/'template.hdr').read_bytes())
    need(len(header)==64 and header[20:32]==bytes(12),'header fields')
    struct.pack_into('<IQ',header,20,len(body),base.checksum(body))
    image=bytes(header)+body
    base.validate_knl(image)
    audio = audio_exports.verify(elf, body, spec)
    api = bda_exports.verify(elf, body, slots, aliases)
    dictionary = dictionary_exports.verify(elf, body, spec)
    compiler_integer_exports.verify(elf,spec,script)
    ports=mmio_ports.verify(elf,script)
    media_probe.inspect(elf,full=True)
    window_probe.extract(elf,linked=True)
    display_probe.extract(elf,linked=True,full=True)
    launcher_probe.extract(elf,linked=True,full=True)
    budget=base.image_map.audit(elf.read_bytes(),body,spec,int(doc['layouts'][key]['budget']['code_base'],16))
    need('mixed_support' not in budget['payload_bytes'] and
         budget['payload_bytes']['support_constants']==
         int(support['constants_end'],16)-int(support['constants_start'],16),
         'support load budget')
    fixed=base.fixed_ram.audit(spec,elf)
    need(fixed['total_bytes']==budget['named_ram_bytes']==sum(v['bytes']for v in spec['fixed_RAM_objects'].values()),
         'static RAM')
    need(budget['payload_bytes']['external']==ext.SIZE and budget['image_to_heap_gap']>0,'layout budget')
    with elf.open('rb') as f:
        linked=ELFFile(f)
        need([s.name for s in linked.iter_sections() if s.name.startswith('.recovered_')]==[ext.SECTION],
             'additional original sections')
        provider_interface.inspect(linked,body,section_defined=True)
        actual=linked.get_section_by_name('.rela'+ext.SECTION)
        need(actual and actual.num_relocations()==404, 'external relocation count')
        symbols={s.name:s['st_value'] for s in linked.get_section_by_name('.symtab').iter_symbols()
                 if s['st_info']['type']=='STT_FUNC' and s['st_shndx']!='SHN_UNDEF'}
        need({x['name']for x in spec['functions']}<=symbols.keys(), 'missing functions')
        ext.verify_link(linked,body,doc['reference_table'],symbols,folder/VENDOR)
    table_data={r.name:body[r.address-0x2000000:r.address-0x2000000+r.size]
                for r in owners.FIXED_DATA}
    need(digest(table_data[geometry_probe.NAME])==geometry_probe.physical.EXPECT_GEOMETRY_SHA,'NAND geometry payload')
    owners.verify_elf_bytes(elf.read_bytes(),mode='whole',active_names=list(table_data),
                            expected_payloads=table_data)
    rom=objects[doc['order'].index('native_fs_usb_rom')]
    table=base.offline_fs_usb.verify_object(rom.read_bytes())
    installed=base.offline_fs_usb.verify_image(elf.read_bytes(),image)
    need(table['materialized_sha256']==installed['materialized_sha256'],'filesystem ROM')
    registry,_=ros_roots.inspect(elf.read_bytes())
    need(registry==body[ros_roots.BASE-0x2000000:ros_roots.END-0x2000000],'ROS registry payload')
    with (d/'guest-only.knl').open('xb') as f:
        f.write(image)
    return dict(kernel=digest(image),support=support,bda=api,audio=audio,peripheral_ports=ports,dictionary=dictionary,elf=pin(elf),ld=pin(script),budget=budget,
                external_calls=134,external_addresses=1,relative_triples=len(fixes))


def build(args):
    folder,out,tc=args.resources.resolve(),args.out.resolve(),args.bin.resolve()
    before=source_hash()
    doc=check(folder,args.manifest_sha256)
    spec=load(PROFILE)
    previous=load(folder/'base-profile.json')
    tables=fixed_tables(previous,spec)
    tables.update(window_probe.retired(previous,spec))
    tables.update(geometry_probe.retired(previous,spec))
    tables.update(nls_probe.retired(previous,spec))
    tables.update(usb_probe.retired(previous,spec))
    tables.update(media_probe.retired(previous,spec))
    tables.update(display_probe.retired(previous,spec))
    tables.update(launcher_probe.retired(previous,spec))
    ros_roots.names(spec)
    prior=previous['bindings']
    aliases={name:hex(addr) for name,addr in ros_roots.ROOTS.items()}
    if prior.keys() & aliases.keys():
        need(all(prior.get(n)==v for n,v in aliases.items()),'partial or redirected ROS registry')
        for n in aliases:del prior[n]
    else:
        aliases={}
    for key in tables:
        del previous['bindings'][key]
    mapped=mmio_ports.legacy(previous,spec)
    for key in mapped:
        del previous['bindings'][key]
    names=compiler_integer_exports.EXPORTS
    legacy={k:previous['bindings'][k] for k in names if k in previous['bindings']}
    need(not legacy or legacy==names,'compiler-rt input set')
    need(compiler_integer_exports.owned(spec),'compiler-rt providers')
    removed=retired(previous,spec)
    need(1<=args.jobs<=16, 'jobs')
    slots, _ = bda_exports.inventory(spec)
    dictionary_contract = dictionary_exports.compile_check(spec, existing(tc,'clang.exe'), args.jobs)
    table = bda_exports.table_source(slots)
    checked = bda_exports.compile_check(spec, existing(tc,'clang.exe'), args.jobs)
    audio_contract = audio_exports.compile_check(spec, existing(tc,'clang.exe'), args.jobs)
    objects,values,reused,compiler=base.compile_units(folder,out,tc,doc,args.jobs,
                                                      editable=True,bda_table=table)
    need(len(objects)==608 and not reused,'fresh compilation')
    audio_contract['object_units'] = audio_exports.verify_objects(spec, out/'C')
    need(dictionary_exports.check_objects(out, spec)==dictionary_contract['source_files'], 'dictionary objects')
    provider=ext.define_object(tc,folder/VENDOR,out,spec)
    reports={key:emit(objects,folder,out,key,doc,tc,spec,removed) for key in LAYOUTS}
    need(source_hash()==before,'source changed during build')
    check(folder,args.manifest_sha256)
    data=dict(result='DEVELOPMENT_C_LINK',source_tree=before,resources=args.manifest_sha256,
              driver=pin(Path(__file__)),compiler=pin(compiler),linker=pin(tc/'ld.lld.exe'),
              objects=values,compiled_C=len(objects),bda_contract_units=checked,dictionary_contract=dictionary_contract,
              bda_table=pin(out/"native_api_tables.c"),bda_headers=pin(bda_exports.CONTRACT),audio_contract=audio_contract,external=doc['files'][VENDOR],
              external_bytes=ext.SIZE,provider_object=pin(provider),provider_entries=ext.exports(spec),
              layouts=reports,retired=removed,retired_table_imports=tables,retired_ros_imports=aliases,physical_ports=mapped,hardware_verified=False,
              whole_system_C_complete=False)
    print(persist(out/'development.json',data))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(required=True)
    for name,call in [('prepare',prepare),('build',build)]:
        p=commands.add_parser(name)
        p.set_defaults(func=call)
        for field in ['resources','out']:
            p.add_argument('--'+field,type=Path,required=True)
        p.add_argument('--manifest-sha256',required=True)
        if name=='prepare':
            for field in ('elf','validation','profile'):
                p.add_argument('--'+field,type=Path,required=True)
        else:
            p.add_argument('--bin',type=Path,required=True)
            p.add_argument('--jobs',type=int,default=3)
    args=parser.parse_args()
    args.func(args)
