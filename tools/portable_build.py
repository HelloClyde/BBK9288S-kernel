# SPDX-License-Identifier: Apache-2.0
"""Offline C33 development link. Uses only C sources and read-only resources.

The former external account provider is now ordinary C in user_recovery_window.c
and user_storage.c. Both layouts share that C compilation and no longer carry
an external object or generated provider object.
"""
import argparse
import re
import struct
import subprocess
from pathlib import Path
from source_tree import sources

from elftools.elf.elffile import ELFFile
import fixed_c_data_symbols as owners
import ros_roots
import geometry_probe
import nls_probe
import usb_probe
import media_probe
import window_probe
import display_probe
import launcher_probe
import launcher_entries
import mmio_ports
import compiler_integer_exports
import audio_exports
import support_sections
import bda_exports
import dictionary_exports
import resource_build as base
from resource_build import FW, LAYOUTS, need, pin, digest, existing, persist, load

PROFILE = FW/'profiles/system-c-recovery-9288s.json'
PLAN = 'portable.json'
LEGACY_TABLES = {'tables/native_recovered_api_prototypes.h'} | {
    'tables/'+q+'.c' for q in base.GENERATED_C}
REGISTRY_VERSION = 'source-entries-v1'


def source_hash():
    roots = ['src','profiles','tools','abi']
    files = sorted(f for name in roots for f in (FW/name).rglob('*')
                   if f.is_file() and f.suffix in ('.py','.h','.c','.inc','.json','.ld'))
    return digest(''.join(f.relative_to(FW).as_posix()+' '+pin(f)+'\n' for f in files).encode())


def check(folder, stamp):
    path=existing(folder,PLAN)
    need(pin(path)==stamp,'portable manifest hash')
    doc=load(path)
    need(doc.get('resource_format') in (base.SOURCE_MODE,base.NLS_MODE), 'expected C declarations')
    need(not any(name.endswith('/external.o') or name=='external.o' for name in doc['files']),
         'external object is no longer accepted')
    need(not any(name.startswith('.recovered') for name in doc['files']),
         'recovered external sections are no longer accepted')
    names = {'template.hdr'} | base.typed_files()
    if 'layout_format' in doc:
        import layout_source
        need(layout_source.source_compatible(load(PROFILE),doc['profile'],pin(PROFILE)) and
             doc.get('registry_format')==REGISTRY_VERSION,
             'source layout requires current profile and registry')
        need(set(doc['layouts'])==set(LAYOUTS),'layout inventory')
        layout_source.restore(doc,load(PROFILE))
    else:
        names |= {'base-profile.json'} | {k+'/direct.ld' for k in LAYOUTS}
        need(doc['profile']==doc['files']['base-profile.json'], 'base profile identity')
    if 'registry_format' in doc:
        need(doc['registry_format']==REGISTRY_VERSION, 'unknown registry format')
    else:
        # Old sealed packs retain five checked but unused table sources.
        names |= LEGACY_TABLES
    need(names==set(doc['files']) and names|{PLAN}=={f.relative_to(folder).as_posix()
         for f in folder.rglob('*') if f.is_file()},'portable input set')
    need(len(doc['order'])==len(set(doc['order']))==608 and set(doc['order'])==set(doc['objects']),
         'object count')
    for name,h in doc['files'].items():
        need(pin(existing(folder,name))==h, 'changed resource '+name)
    return doc


def erase_state_layout(previous, spec):
    """Accept one audited transition from the previous fixed RAM map.
    Other fields and all pre-existing named objects must stay unchanged.
    """
    old = previous['fixed_RAM_objects']
    new = spec['fixed_RAM_objects']
    need(base.fixed_ram.active(spec), 'current RAM inventory')
    if old == new:
        return None
    name = 'native_gui_multiedit_erase'
    slot = {'address':'0x2292588', 'bytes':8}
    need(name not in old and new == {**old, name:slot}, 'unsupported RAM change')
    begin = int(slot['address'], 16)
    for value in old.values():
        address = int(value['address'], 16)
        need(address>=begin+8 or address+value['bytes']<=begin, 'overlapping erase state')
    layout = base.fixed_ram.layout(spec)
    lines = layout.splitlines(keepends=True)
    delta = [line for line in lines if name in line]
    need(len(delta)==2 and '(NOLOAD)' in delta[0] and 'ASSERT(' in delta[1], 'erase storage')
    prior = ''.join(line for line in lines if name not in line)
    previous['fixed_RAM_objects'] = new.copy()
    return prior, layout


def restore_ram_layout(text, transition):
    if transition is None:
        return text
    prior, layout = transition
    need(text.count(prior)==1 and 'native_gui_multiedit_erase' not in text, 'legacy RAM layout')
    return text.replace(prior, layout)


def retired(old, new):
    need(old.keys()==new.keys(), 'profile fields')
    need(all(old[k]==new[k] for k in old if k not in ('bindings','functions')), 'profile changes outside bindings')
    a,b=old['bindings'],new['bindings']
    need(all(a.get(k)==v for k,v in b.items()), 'new or redirected binding')
    removed={k:a[k] for k in sorted(a.keys()-b.keys())}
    for name,target in removed.items():
        need(all(re.fullmatch(r'[a-zA-Z_]\w*',s) for s in (name,target)), 'non-symbolic binding')
    # An obsolete annotation can disappear together with its exact alias.
    import layout_source
    target = layout_source.prior_functions(old,new)
    for before, after in zip(old['functions'],target,strict=True):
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


def emit(objects, folder, out, key, doc, tc, spec, removed, ram_layout):
    d=out/key
    d.mkdir()
    script=d/'direct.ld'
    if 'layout_format' in doc:
        import layout_source
        need(not removed and ram_layout is None, 'unexpected migration on current profile')
        row=doc['layouts'][key]
        text=layout_source.checked_script(spec,key,row['script_sha256'],row['budget']['code_base'],doc['profile'])
    else:
        import layout_source
        original=(folder/key/'direct.ld').read_text('utf8')
        text=layout_source.stored_script(original,spec,doc['profile'],pin(PROFILE))
        text=restore_ram_layout(text,ram_layout)
        text=layout_source.idle_counter_layout(text)
    slots, aliases = bda_exports.inventory(spec)
    text=bda_exports.remove_aliases(support_sections.separate(text), aliases)
    text=bda_exports.remove_aliases(text, launcher_entries.ALIASES)
    text=media_probe.portable_layout(window_probe.portable_layout(rewrite(text,removed)))
    # In the original flat ROM this interval is observable as data by both
    # the calendar and packed-pixel routines. Keep it read-only, never call it.
    padding=' ASSERT(. == 0x2099080, "old_map_color start")\n . = 0x2099100;'
    need(text.count(padding)==1, 'calendar compatibility table not placed')
    text=text.replace(padding, ' ASSERT(. == 0x2099080, "clock compatibility start")\n'
                      ' .clock_compat : { KEEP(*(.clock_compat)) }')
    elf=d/'output.elf'
    def link(layout):
        script.write_text(layout,encoding='utf8',newline='\n')
        base.run_linker(tc/'ld.lld.exe',['--emit-relocs',
                        '-T',script,'-Map='+str(d/'output.map'), *objects,
                        '-o',elf],d/'link.rsp')
    link(text)
    aligned=support_sections.aligned_layout(elf,text)
    if aligned is not None:
        link(aligned)
    fixes=base.repair(elf)
    from iram_idle import check_counter
    check_counter(elf)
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
    applications = launcher_entries.verify(elf, body, spec)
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
    need('external' not in budget['payload_bytes'] and budget['image_to_heap_gap']>0,'layout budget')
    with elf.open('rb') as f:
        linked=ELFFile(f)
        compat=linked.get_section_by_name('.clock_compat')
        need(compat is not None and compat['sh_addr']==0x2099080 and compat['sh_flags']==2
             and compat['sh_size']==128 and compat.data()==body[0x99080:0x99100]
             and digest(compat.data())=='8689af48e6cb734eef29092545adabaa7b4f6cc97a3353d26753a732214918c3',
             'calendar and pixel ROM compatibility bytes')
        need(not [s.name for s in linked.iter_sections() if s.name.startswith('.recovered_')],
             'original recovered sections present')
        symbols={s.name:s['st_value'] for s in linked.get_section_by_name('.symtab').iter_symbols()
                 if s['st_info']['type']=='STT_FUNC' and s['st_shndx']!='SHN_UNDEF'}
        required={x['name'] for x in spec['functions']} | {
            'native_user_RecoveryProvider','native_user_ApplyRecovery'}
        need(required<=symbols.keys(), 'missing functions')
        table=linked.get_section_by_name('.symtab')
        for name in ('native_user_RecoveryProvider','native_user_ApplyRecovery'):
            matches=[s for s in table.iter_symbols() if s.name==name and
                     s['st_info']['type']=='STT_FUNC' and s['st_shndx']!='SHN_UNDEF']
            need(len(matches)==1, 'provider C definition '+name)
            code=linked.get_section(matches[0]['st_shndx'])
            need(code['sh_flags']&4 and code['sh_size']>0, 'provider is not executable '+name)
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
    return dict(kernel=digest(image),support=support,bda=api,audio=audio,applications=applications,peripheral_ports=ports,dictionary=dictionary,elf=pin(elf),ld=pin(script),budget=budget,
                relative_triples=len(fixes))


def development_sources(doc, src):
    """Track the source actually compiled for each editable build target.

    Three tables classed as generated C by the comparison build come from
    the project's src directory in this mode. Only the API table is
    generated in the output directory. The startup template also consumes
    two resource fields, and the NLS input may have a generated prefix.
    """
    rows = doc['objects']
    names = set(rows)
    private = set(base.DATA_GENERATORS)
    api = 'native_api_tables'
    need(private | {api,base.RECORD} <= names, 'missing development input')
    local = names - private - {api}
    paths = {name+'.c' for name in local}
    tree = sources(src)
    tree.check_units(paths)
    need(set(doc['order'])==names and len(doc['order'])==len(names), 'development order')
    entries = {}
    for name in doc['order']:
        target = rows[name]['object']
        need(target in (name+'.o','C/'+name+'.o'), 'wrong object owner '+name)
        if name == api:
            origin = 'build/'+name+'.c'
        elif name in private:
            origin = 'data/'+name+'.c'
        else:
            origin = tree.origin(name+'.c')
        entries[target] = origin
    need(len(entries)==len(rows), 'repeated development target')
    return dict(project=len(local), private_data=len(private), generated=1, origins=entries,
                startup_template=tree.origin(base.RECORD+'.c'), startup_fields=['fields/boot.labels','fields/boot.media'],
                generated_nls=doc['resource_format']==base.NLS_MODE)


def build(args):
    folder,out,tc=args.resources.resolve(),args.out.resolve(),args.bin.resolve()
    before=source_hash()
    doc=check(folder,args.manifest_sha256)
    origins=development_sources(doc,FW/'src')
    spec=load(PROFILE)
    previous=load(PROFILE if 'layout_format' in doc else folder/'base-profile.json')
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
    ram_layout=erase_state_layout(previous,spec)
    removed=retired(previous,spec)
    need(1<=args.jobs<=16, 'jobs')
    slots, _ = bda_exports.inventory(spec)
    compiler_path = existing(tc, 'clang.exe')
    with sources().header_search() as includes:
        def check_abi(module):
            return module.compile_check(spec, compiler_path, args.jobs, includes=includes)

        dictionary_contract = check_abi(dictionary_exports)
        application_contract = check_abi(launcher_entries)
        table = bda_exports.table_source(slots)
        checked = check_abi(bda_exports)
        audio_contract = check_abi(audio_exports)
        objects,values,reused,compiler=base.compile_units(
            folder,out,tc,doc,args.jobs,editable=True,bda_table=table,includes=includes)
    need(len(objects)==608 and not reused,'fresh compilation')
    audio_contract['object_units'] = audio_exports.verify_objects(spec, out/'C')
    need(dictionary_exports.check_objects(out, spec)==dictionary_contract['source_files'], 'dictionary objects')
    reports={key:emit(objects,folder,out,key,doc,tc,spec,removed,ram_layout) for key in LAYOUTS}
    need(source_hash()==before,'source changed during build')
    check(folder,args.manifest_sha256)
    data=dict(result='DEVELOPMENT_C_LINK',source_tree=before,resources=args.manifest_sha256,
              layout_format=doc.get('layout_format','legacy'),
              driver=pin(Path(__file__)),compiler=pin(compiler),linker=pin(tc/'ld.lld.exe'),
              source_inventory=origins,
              objects=values,compiled_C=len(objects),bda_contract_units=checked,dictionary_contract=dictionary_contract,
              application_contract=application_contract,registry_format=doc.get('registry_format','legacy'),
              bda_table=pin(out/"native_api_tables.c"),bda_headers=pin(bda_exports.CONTRACT),audio_contract=audio_contract,
              external_bytes=0,
              migrated_ram=['native_gui_multiedit_erase'] if ram_layout else [],
              layouts=reports,retired=removed,retired_table_imports=tables,retired_ros_imports=aliases,physical_ports=mapped,hardware_verified=False,
              whole_system_C_complete=False)
    print(persist(out/'development.json',data))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(required=True)
    p=commands.add_parser('build')
    p.set_defaults(func=build)
    for field in ['resources','out']:
        p.add_argument('--'+field,type=Path,required=True)
    p.add_argument('--manifest-sha256',required=True)
    p.add_argument('--bin',type=Path,required=True)
    p.add_argument('--jobs',type=int,default=3)
    args=parser.parse_args()
    args.func(args)
