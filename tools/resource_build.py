"""Rebuild both C33 layouts without opening a factory kernel, previous executable or emulator.

Prepare the private resource directory once from the audited direct build.
It consists of non-executable data, declarative registries, layout scripts,
a KNL header, and the one explicitly tracked external object per layout.
Use --factory-data during export to retain typed C initializers instead
of precompiled read-only objects. Add --generate-nls to rebuild the two
FAT maps from the supplied generator. All formats retain the external provider.
"""
import argparse
import importlib
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from source_tree import sources
import json
import re
import struct
import subprocess

from elftools.elf.elffile import ELFFile
from knl_format import checksum, validate_knl
from llvm_response_link import run_linker
from c33_link_relocations import repair
import fixed_ram
import image_map
import initial_records as boot
import offline_fs_usb
from direct_sources import DATA_GENERATORS, GENERATED_C

FW=Path(__file__).resolve().parents[1]
LAYOUTS=('system-linked','system-moved')
RECORD='boot_initial_records'
RESOURCES=set(DATA_GENERATORS)|{RECORD}
def need(ok,reason):
    if not ok: raise ValueError(reason)
def digest(b):return sha256(b).hexdigest()
def pin(p):return digest(p.read_bytes())
def load(p):return json.loads(p.read_bytes())
def persist(p,x):
    data=(json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
    with p.open('xb') as f:f.write(data)
    return digest(data)
def existing(root,name):
    file=(root/name).resolve()
    need(file.is_relative_to(root) and file.is_file(),'bad path '+str(name))
    return file
def check_resource(path,name):
    """Only rodata is permitted. Two USB constant tables have link-time references."""
    need(name in RESOURCES,'unexpected resource')
    with path.open('rb') as f:
        elf=ELFFile(f)
        need(elf.elfclass==32 and elf.little_endian and elf['e_machine']=='EM_SE_C33' and elf['e_type']=='ET_REL','not a C33 data object')
        rows={}
        relocations={}
        for s in elf.iter_sections():
            if s['sh_type'] in ('SHT_REL','SHT_RELA'):
                target=elf.get_section(s['sh_info'])
                need(name=='native_fs_usb_rom' and target['sh_flags']==2 and
                     s['sh_type']=='SHT_RELA' and s['sh_entsize']==12 and s.num_relocations()==1,
                     'unexpected resource relocation')
                item,=s.iter_relocations()
                sym=elf.get_section(s['sh_link']).get_symbol(item['r_info_sym'])
                need(target.name not in relocations and item['r_info_type']==2 and
                     item['r_offset']==item['r_addend']==sym['st_value']==0 and
                     isinstance(sym['st_shndx'],int),'unexpected NLS relocation')
                relocations[target.name]=(target.data_size,sym.name,sym['st_size'],elf.get_section(sym['st_shndx']).name)
            if s['sh_type']=='SHT_SYMTAB':
                need(not any(sym['st_info']['type']=='STT_FUNC' for sym in s.iter_symbols()),'function in data object')
            if not s.data_size or not (s['sh_flags']&2):continue
            need(s['sh_flags']==2 and s['sh_type']=='SHT_PROGBITS' and s.name not in rows,
                 'invalid data section '+s.name)
            rows[s.name]=s.data_size
        expected={
            '.rom_fs_nls_ucs_header':(20,'native_fs_nls_ucs_data',54640,'.rom_fs_nls_ucs_data'),
            '.rom_fs_nls_oem_header':(20,'native_fs_nls_oem_data',47880,'.rom_fs_nls_oem_data')}
        need(relocations==(expected if name=='native_fs_usb_rom' else {}),'data table references')
        if name=='native_fs_usb_rom':offline_fs_usb.verify_object(path.read_bytes())
        need(bool(rows),'empty data object')
        return rows
def header(path):
    with path.open('rb') as f:b=bytearray(f.read(64))
    need(len(b)==64 and b[:4]==b'KNL ','missing KNL header')
    b[20:32]=bytes(12)
    return bytes(b)
SOURCE_MODE='typed-c-v1'
STARTUP_FILES={'fields/boot.labels','fields/boot.media'}


NLS_MODE='typed-c-nls-v1'
NLS_UNIT='native_fs_usb_rom'
NLS_ITEM='data/'+NLS_UNIT+'.c'
NLS_GATE=dict(bytes=309203,sha256='60ccc2cc870cd1b0e6ac2c15b5348b2d496b6e1abb54228d503f30d52d578d32')
NLS_REMAINDER='ed0f9da20cda987e44e0951645d09464e38b1224f2bba05fcf521d07b6385efd'

def generated_nls():
    """Header and nine FAT name definitions. Only the generator is used."""
    from rom_fs_usb import nls_declarations
    lines=['#include "native_fs_usb_rom.h"',*nls_declarations()]
    text=('\n'.join(lines)+'\n').encode('ascii')
    need(len(text)==NLS_GATE['bytes'] and digest(text)==NLS_GATE['sha256'],
         'generated filename declarations')
    return text

def split_nls(text):
    prefix=generated_nls()
    need(text.startswith(prefix),'unexpected filename declarations')
    remaining=text[len(prefix):]
    need(digest(remaining)==NLS_REMAINDER,'unexpected USB and volume declarations')
    return remaining

def typed_files():
    return {'data/'+key+'.c' for key in DATA_GENERATORS}|STARTUP_FILES

def table_source(name,source,src):
    module=importlib.import_module(DATA_GENERATORS[name])
    # Only these two inputs have no obsolete jump tables in the original.
    keywords={} if name in ('native_media_rom','speech_iram_data') else {'omit_jump_tables':True}
    return module.declaration_source(source,src,**keywords)

# Earlier developer kits contain the same twelve backgrounds with anonymous
# record types and address-named fields. Convert only this exact generator
# transition, keeping strict build inputs and the frozen resource tree intact.
def named_dictionary_sheets(text, unit, generator):
    need(unit['source_sha256']=='1c84e4da0698a4dff748bbf0d9200331c77b06882fe0e79c453692e3f2148807'
         and generator=='02aee93595fb1fef710ddbb2cdb934c3ee5fcc87f3a39639992e8185a0891aa9',
         'unexpected dictionary generator transition')
    need(unit['sha256']=='69126a784338398d208de8dd6ab81492f32132a1e11f8109649e69352cae144d'
         and digest(text)=='308612fa97a580bcb975b359fce16b6cdadef25cfb9838f7517e2f43f1603fd7',
         'unexpected dictionary declarations')
    include=b'#include "native_dictionary_resource_rom.h"'
    start=text.index(b'struct GuiBank_dictionary_images {')
    stop=text.index(b'_Static_assert(offsetof(struct GuiBank_dictionary_images',start)
    text=text[:start]+text[stop:]
    text=text.replace(include,include+b'\n#include "native_dictionary_backdrops.h"')
    names=('longman_contemporary search modern_chinese new_words english_chinese '
           'idiom phrase chinese_english longman_100k longman_bilingual classic external').split()
    for index, field in enumerate(names):
        tag=('image_%x' % (0x21e8fc4+9616*index)).encode('ascii')
        need(text.count(tag)==3,'dictionary initializer and offset')
        text=text.replace(tag,field.encode('ascii'))
    need(digest(text)=='396a09ab9f53e0c763ff3ff1e0444752542ced64fa0d2e70db275d34f14d5fc2',
         'dictionary declarations differ from new generator')
    return text


def compile_table(name,folder,src,cc,out,target,unit,generated=False,transition=None,*,includes=None):
    text=existing(folder,'data/'+name+'.c').read_bytes()
    if transition is not None:
        need(name=='native_app_rom_data','unexpected dictionary input')
        text=named_dictionary_sheets(text,unit,transition)
    if generated and name==NLS_UNIT:
        need(digest(text)==NLS_REMAINDER,'USB and volume declarations')
        text=generated_nls()+text
    opts=[cc,'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin',
          '-fno-stack-protector','-Wall','-Wextra','-Werror']
    if name in ('native_app_rom_data','native_gui_rom_data'):
        opts.append('-Wno-unterminated-string-initialization')
    proc=subprocess.run([*opts,*(includes or sources(src).includes),'-x','c','-','-c','-o',target],
                        input=text,cwd=out,stderr=subprocess.PIPE)
    need(proc.returncode==0,'typed resource compilation failed '+name+'\n'+proc.stderr.decode('utf8','replace'))
    need(pin(target)==unit['sha256'],'rebuilt data differs '+name)
    sizes=check_resource(target,name)
    need(unit['input_bytes']=={'data':sum(sizes.values())} and len(sizes)==unit['sections'],
         'rebuilt resource layout '+name)
    return target

def export(args):
    # Only the opt-in export of private declarations needs the pinned factory
    # file. The build subcommand never reads that image.
    factory=getattr(args,'factory_data',None)
    generated=getattr(args,'generate_nls',False)
    need(not generated or factory is not None,'--generate-nls requires --factory-data')
    if factory is not None:
        factory=factory.resolve(strict=True)
        need(pin(factory)==load(FW/'profiles/system-c-recovery-9288s.json')['source_sha256'],
             'factory data input mismatch')
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    saved={}
    def keep(k,data):
        if k in saved:
            need(saved[k]==digest(data),'layout-dependent common resource '+k)
            return
        p=out/k
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(data)
        saved[k]=digest(data)
    root=args.direct.resolve()
    summary=load(root/'summary.json')
    need(pin(root/'summary.json')==args.summary_sha256 and summary['result']=='PASS_DIRECT_LINK_COMPARISON','direct proof')
    tables={};source_order=None
    for k in LAYOUTS:
        d=root/k
        p=d/'direct.json'
        entry,=[v for v in summary['layouts'] if v['layout']==k]
        need(pin(p)==entry['proof'] and not entry['exit'],'direct receipt')
        proof=load(p)
        need(proof['result']=='PASS' and proof['entries']==2622 and proof['external_bytes']==3186,'unexpected direct proof')
        need(pin(d/'source-inventory.json')==proof['sources'] and pin(d/'direct.ld')==proof['linker'],'direct inputs')
        need(pin(d/'guest-only.knl')==entry['kernel']==proof['kernel'],'direct image')
        inventory=load(d/'source-inventory.json')
        need(inventory['counts']==dict(project_c=596,generated_c=4,generated_data=8),'input counts')
        units=inventory['inputs']
        ext=existing(args.trial.resolve(),k+'/external.o')
        need(pin(ext)==proof['external']==entry['external'],'external provider')
        keep(k+'/external.o',ext.read_bytes())
        keep(k+'/direct.ld',(d/'direct.ld').read_bytes())
        keep('tables/native_recovered_api_prototypes.h',(d/'native_recovered_api_prototypes.h').read_bytes())
        keep('template.hdr',header(d/'guest-only.knl'))
        # Carry only filenames and verified hashes, never command-line options from the reference.
        order=[]
        for item in (d/'direct.rsp').read_text('utf8').splitlines():
            if not item.endswith('.o"'):continue
            name=Path(item[1:-1]).stem
            if name=='external':continue
            need(re.fullmatch('[A-Za-z0-9_]+',name) and name in units,'unknown input name')
            unit=units[name]
            need(unit['object'] in (name+'.o','C/'+name+'.o'),'object outside build')
            obj=existing(d,unit['object'])
            need(pin(obj)==unit['sha256'],'stale reference '+name)
            if name in RESOURCES:
                sizes=check_resource(obj,name)
                need(unit['input_bytes']=={'data':sum(sizes.values())},'resource size')
                if factory is None:
                    keep('data/'+name+'.o',obj.read_bytes())
                elif name==RECORD:
                    labels,private=startup_fields(obj)
                    keep('fields/boot.labels',labels)
                    keep('fields/boot.media',private)
                else:
                    module=FW/'tools'/(DATA_GENERATORS[name]+'.py')
                    need(pin(module)==unit['source_sha256'],'declaration generator '+name)
                    data=table_source(name,factory,FW/'src')
                    if generated and name==NLS_UNIT:data=split_nls(data)
                    keep('data/'+name+'.c',data)
            if name in GENERATED_C:
                src=existing(d,name+'.c')
                need(pin(src)==unit['source_sha256'],'generated C source')
                keep('tables/'+src.name,src.read_bytes())
            order.append(name)
        need(len(order)==len(set(order))==608 and set(order)==set(units),'missing build input')
        if source_order is not None:
            need(order==source_order and refs==units,'two layouts disagree on C objects')
        refs=units;source_order=order
        tables[k]=dict(kernel=proof['kernel'],budget=proof['memory_budget'],reference=entry['proof'],
                       external=entry['external'],map=inventory['executable_map']['totals'])
    doc=dict(layouts=tables,order=source_order,objects=refs,files=saved,archive=summary['archive'],
             profile=proof['profile'],summary=args.summary_sha256)
    if factory is not None:
        doc.update(resource_format=SOURCE_MODE,factory_data_sha256=pin(factory))
        if generated:doc.update(resource_format=NLS_MODE,generated_nls=NLS_GATE)
    print('Private resource manifest',persist(out/'bundle.json',doc),flush=True)

def startup_fields(path):
    # Recompile the startup records from project C. The data object supplies only
    # the five fixed labels and the two private table fields needed by the C file.
    with path.open('rb') as f:
        elf=ELFFile(f)
        labels=elf.get_section_by_name('.boot_init.account').data()
        private=elf.get_section_by_name('.boot_init.private_media').data()
    need(len(labels)==0x2a4 and digest(private)==boot.MEDIA_HASH,'startup data')
    fields=[]
    for addr,length in boot.TEXT_FIELDS:
        offset=addr-0xf170
        field=labels[offset:offset+length]
        need(len(field)==length and field[-1]==0,'startup label')
        fields.append(field)
    return b''.join(fields),private

def startup_source(path,src,typed=False):
    if typed:
        labels=existing(path,'fields/boot.labels').read_bytes()
        private=existing(path,'fields/boot.media').read_bytes()
    else:
        labels,private=startup_fields(path)
    need(len(labels)==sum(length for _,length in boot.TEXT_FIELDS) and
         digest(private)==boot.MEDIA_HASH,'startup fields')
    need(pin(sources(src).file(boot.MEDIA_HEADER))==boot.MEDIA_HEADER_HASH,'private media layout')
    text=sources(src).file(boot.SOURCE).read_text('ascii')
    need(digest(text.encode())==boot.DIGEST,'changed startup C')
    fields=[boot.dictionary_lookup_prefix()]
    offset=0
    for _,length in boot.TEXT_FIELDS:
        field=labels[offset:offset+length]
        need(len(field)==length and field[-1]==0,'startup label')
        fields.append(field)
        offset+=length
    def array(b):return '{'+','.join(str(x)for x in b)+'}'
    body=['#define BOOT_TEXT_'+str(i)+' '+array(field) for i,field in enumerate(fields)]
    body.extend([text,'#include "'+boot.MEDIA_HEADER+'"',
                 '__attribute__((used,section(".boot_init.private_media"),aligned(4)))',
                 'const struct native_media_startup_tables '+boot.MEDIA_NAME+' = {',
                 ' .position_bytes='+array(private[:0x4000])+',',
                 ' .width_bytes='+array(private[0x4000:])+'\n};'])
    return '\n'.join(body).encode('ascii')
def check_bundle(folder,expected):
    manifest=existing(folder,'bundle.json')
    need(pin(manifest)==expected,'unexpected manifest')
    doc=load(manifest)
    typed=doc.get('resource_format') in (SOURCE_MODE,NLS_MODE)
    need(typed or 'resource_format' not in doc,'unknown resource format')
    if doc.get('resource_format')==NLS_MODE:
        need(doc.get('generated_nls')==NLS_GATE and doc['files'].get(NLS_ITEM)==NLS_REMAINDER,
             'compact NLS bundle fields')
    else:
        need('generated_nls' not in doc,'wrong NLS format')
    if typed:
        need(doc['factory_data_sha256']==load(FW/'profiles/system-c-recovery-9288s.json')['source_sha256'],
             'typed resource origin')
    approved=({'template.hdr','tables/native_recovered_api_prototypes.h'}|{'tables/'+name+'.c' for name in GENERATED_C}|
              (typed_files() if typed else {'data/'+name+'.o'for name in RESOURCES})|
              {key+'/'+p for key in LAYOUTS for p in ['direct.ld','external.o']})
    need(set(doc['files'])==approved,'wrong pack members')
    need(set(p.relative_to(folder).as_posix()for p in folder.rglob('*')if p.is_file())==approved|{'bundle.json'},'extraneous input')
    need(len(doc['order'])==608 and set(doc['order'])==set(doc['objects']) and len(set(doc['order']))==608,'bad object manifest')
    for name,h in doc['files'].items():
        p=existing(folder,name)
        need(pin(p)==h,'resource hash '+name)
        if name.startswith('data/') and not typed:check_resource(p,p.stem)
    for k in LAYOUTS:
        need(doc['layouts'][k]['external']==doc['files'][k+'/external.o'],'external layout mismatch')
    return doc
def compile_units(folder,out,tc,doc,jobs,*,editable=False,bda_table=None,includes=None):
    """Use the same C33 ABI and compiler flags for replay and development."""
    need(1<=jobs<=16,'jobs')
    typed=doc.get('resource_format') in (SOURCE_MODE,NLS_MODE)
    src=FW/'src'
    tree=sources(src)
    includes=includes or tree.includes
    out.mkdir(parents=True,exist_ok=False)
    (out/'C').mkdir()
    need(editable == (bda_table is not None), 'development table required only for editable links')
    if editable:
        need(GENERATED_C=={'abi_checks','native_registry','native_course_registry','native_api_tables'},
             'development generated units')
        table = out/'native_api_tables.c'
        with table.open('x', encoding='ascii', newline='\n') as target:
            target.write(bda_table)
    cc=existing(tc,'clang.exe')
    from iram_idle import compile_options as idle_options
    def compile_one(name):
        need(re.fullmatch('[A-Za-z0-9_]+',name),'input name')
        row=doc['objects'][name]
        target=out/row['object']
        need(row['object'] in ('C/'+name+'.o',name+'.o'),'output name')
        if name in DATA_GENERATORS:
            generator=pin(existing(FW,'tools/'+DATA_GENERATORS[name]+'.py'))
            if editable and typed and name=='native_app_rom_data' and generator!=row['source_sha256']:
                return compile_table(name,folder,src,cc,out,target,row,transition=generator,includes=includes)
            need(generator==row['source_sha256'],'generator '+name)
            if typed:
                return compile_table(name,folder,src,cc,out,target,row,doc.get('resource_format')==NLS_MODE,includes=includes)
            asset=folder/'data'/(name+'.o')
            need(pin(asset)==row['sha256'],'data identity '+name)
            return asset
        # Development consumes only source-owned declarations, including
        # the two launcher tables. Strict offline replay uses the earlier
        # generated objects and checks their original source identities.
        generated = name in GENERATED_C
        direct = editable and name=='native_api_tables'
        if generated:
            need(row['kind']=='generated_c', 'registry origin '+name)
        else:
            need(row['kind']=='project_c', 'project origin '+name)
        if direct:
            source = table
        elif generated and not editable:
            source = existing(folder,'tables/'+name+'.c')
        else:
            source = tree.file(name+'.c')
        if not editable:
            need(pin(source)==row['source_sha256'],'unverified source '+name)
        oz=row['object'].startswith('C/') or name in [RECORD,'ros_roots','native_callbacks','boot_callback_tables']
        options=[cc,'--target=s1c33-none-elf','-Oz' if oz else '-O0','-ffreestanding','-fno-builtin']
        if editable and name=='rtc_calendar':
            options.append('-DBBK_LINKED_CLOCK_COMPAT')
        if oz or name in ['prefix_storage','native_registry','native_api_tables','abi_checks']:
            options.append('-fno-stack-protector')
        options+=[*idle_options(source),*includes,'-Werror=incompatible-function-pointer-types']
        if direct:
            options += ['-I',FW/'abi','-Werror']
        data=None
        if name==RECORD:
            options+=['-Wall','-Wextra','-Werror','-x','c','-']
            data=startup_source(folder if typed else folder/'data'/target.name,src,typed)
        else:options.append(source)
        subprocess.run([*options,'-c','-o',target],input=data,cwd=out,check=True)
        # Two development tables use new relocation names. Recheck the
        # linked table bytes and exact destinations in both layouts.
        if not editable or name in {'abi_checks','native_course_registry'}:
            need(pin(target)==row['sha256'],'object differs '+name)
        return target
    with ThreadPoolExecutor(max_workers=jobs)as pool:
        objects=list(pool.map(compile_one,doc['order']))
    values={name:pin(p)for name,p in zip(doc['order'],objects)}
    reused=sum(p.parent==folder/'data' for p in objects)
    need(reused==(0 if typed else 8),'data input count')
    print('Compiled' if editable else 'Verified',len(objects)-reused,'fresh C objects and',reused,'precompiled tables',flush=True)
    return objects,values,reused,cc

def build(args):
    folder=args.resources.resolve()
    out=args.out.resolve()
    tc=args.bin.resolve()
    need(1<=args.jobs<=16,'jobs')
    spec_path=FW/'profiles/system-c-recovery-9288s.json'
    doc=check_bundle(folder,args.manifest_sha256)
    need(doc['profile']==pin(spec_path),'profile')
    spec=load(spec_path)
    objects,values,reused,cc=compile_units(folder,out,tc,doc,args.jobs)
    reports={}
    for key in LAYOUTS:
        ref=doc['layouts'][key]
        d=out/key
        d.mkdir()
        specdir=folder/key
        elf=d/'output.elf'
        run_linker(tc/'ld.lld.exe',['--emit-relocs','-T',specdir/'direct.ld','-Map='+str(d/'output.map'),
                   *objects,specdir/'external.o','-o',elf],d/'link.rsp')
        fixes=repair(elf)
        from iram_idle import check_counter
        check_counter(elf)
        raw=d/'image.raw'
        subprocess.run([tc/'llvm-objcopy.exe','-O','binary',elf,raw],check=True)
        body=raw.read_bytes()
        h=bytearray((folder/'template.hdr').read_bytes())
        need(len(h)==64 and h[20:32]==bytes(12),'header fields')
        struct.pack_into('<IQ',h,20,len(body),checksum(body))
        image=bytes(h)+body
        validate_knl(image)
        need(digest(image)==ref['kernel'],'output differs '+key)
        ram=fixed_ram.audit(spec,elf)
        budget=image_map.audit(elf.read_bytes(),body,spec,int(ref['budget']['code_base'],16))
        declared=spec['fixed_RAM_objects']
        declared_size=sum(item['bytes'] for item in declared.values())
        need(budget['ram_objects']==len(declared)==ref['budget']['ram_objects'] and
             ram['total_bytes']==budget['named_ram_bytes']==declared_size==ref['budget']['named_ram_bytes'],'static RAM')
        need(budget['payload_bytes']['external']==3186 and budget['image_to_heap_gap']>0,'payload')
        need(budget==ref['budget'] and pin(elf)==ref['budget']['elf'],'ELF or map discrepancy')
        table=offline_fs_usb.verify_object(objects[doc['order'].index('native_fs_usb_rom')].read_bytes())
        resolved=offline_fs_usb.verify_image(elf.read_bytes(),image)
        need(table['materialized_sha256']==resolved['materialized_sha256'],'NLS address or ROM content')
        with elf.open('rb') as f:
            linked=ELFFile(f)
            old=[s for s in linked.iter_sections() if s.name.startswith('.recovered_')]
            need(len(old)==1 and old[0].name=='.recovered_0346' and old[0].data_size==3186,'unexpected original section')
            symbols={s.name for s in linked.get_section_by_name('.symtab').iter_symbols()
                     if s['st_info']['type']=='STT_FUNC' and s['st_shndx']!='SHN_UNDEF'}
            names={item['name']for item in spec['functions']}
            need(len(names)==2622 and names<=symbols,'missing defined functions')
        (d/'guest-only.knl').write_bytes(image)
        reports[key]=dict(kernel=digest(image),elf=pin(elf),external=ref['external'],budget=budget,relocations=len(fixes))
        print('Matched',key,len(image),reports[key]['kernel'],flush=True)
    check_bundle(folder,args.manifest_sha256)
    report=dict(result='PASS_OFFLINE_C_REBUILD',driver=pin(Path(__file__)),source=doc['archive'],
                resources=args.manifest_sha256,objects=values,layouts=reports,compiler=pin(cc),
                data_inputs=sorted(DATA_GENERATORS),compiled_C=len(values)-reused,
                reused_table_objects=reused,resource_format=doc.get('resource_format','object-v1'),
                external_bytes=3186,hardware_verified=False,whole_system_C_complete=False)
    persist(out/'offline.json',report)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    modes=ap.add_subparsers(required=True)
    a=modes.add_parser('resources')
    a.add_argument('--direct',required=True,type=Path)
    a.add_argument('--trial',required=True,type=Path)
    a.add_argument('--summary-sha256',required=True)
    a.add_argument('--out',required=True,type=Path)
    a.add_argument('--factory-data',type=Path,help='Pinned local KNL for exporting private C data declarations')
    a.add_argument('--generate-nls',action='store_true',
                   help='With --factory-data, omit the FAT filename declarations and regenerate them offline')
    a.set_defaults(job=export)
    b=modes.add_parser('build')
    b.add_argument('--resources',type=Path,required=True)
    b.add_argument('--manifest-sha256',required=True)
    b.add_argument('--bin',type=Path,required=True,help='Directory containing clang, ld.lld and llvm-objcopy')
    b.add_argument('--out',type=Path,required=True)
    b.add_argument('--jobs',type=int,default=3)
    opts=ap.parse_args()
    if hasattr(opts,'job'):opts.job(opts)
    else:build(opts)
