"""Recompile changed C functions and link two local emulator images.

The archive-replay command stays strict. This separate development target
accepts a changed translation unit and an explicit list of ordinary C
functions in the main code region. It moves those functions together,
retargets calls and declared launcher PFUNs via LLD and checks all other bytes against the
verified baseline. No entry stub or former implementation is retained.
"""
import source_tree
import argparse
from pathlib import Path
from io import BytesIO
import app_relocations as applications
import struct
import subprocess
from elftools.elf.elffile import ELFFile
from resource_build import (FW, LAYOUTS, DATA_GENERATORS, existing, pin, need, load, digest,
                            check_bundle, persist, run_linker, repair, checksum,
                            validate_knl, fixed_ram, image_map, offline_fs_usb)

BASE=0x2000000
SUPPORT=' .c_support : { *(.text*) *(.rodata*) . = ALIGN(4); }'
def parse_elf(path):
    return ELFFile(BytesIO(path.read_bytes()))
def defined(elf):
    return {s.name:(s['st_value'],s['st_size']) for s in elf.get_section_by_name('.symtab').iter_symbols()
            if s['st_info']['type']=='STT_FUNC' and s['st_shndx']!='SHN_UNDEF'}
def elf_sections(elf):
    return {s.name:(s['sh_addr'],s['sh_size'],s['sh_type'],s['sh_flags']) for s in elf.iter_sections()
            if s['sh_flags']&2 and s['sh_size']}
def branches(rows, registered=False):
    # Builtin slots have their own relocation proof. Direct callers, if any,
    # must still be complete C33 branch triples.
    if registered and not rows:
        return []
    need(rows and len(rows)%3==0,'no complete direct caller set')
    result=[]
    for i in range(0,len(rows),3):
        origin,addr,_,_=rows[i]
        need(origin.startswith(('.c_', '.cpu_')) and rows[i:i+3]==
             [(origin,addr+2*j,7+j,0) for j in range(3)],'indirect or malformed reference')
        result.append((origin,addr))
    return result

# This interval held code modules now linked elsewhere. Keep both the
# preceding region's assertion and the following fixed replacement intact.
FREE_START = 0x203a4a4
FREE_END = 0x205b998


def claim_space(script, elf, body, entry_lines):
    """Require a verified gap in both address spaces, never infer one from zeros."""
    import re
    left = ' . = 0x203a4a2;'
    right = ' . = 0x205b998;'
    lines = script.splitlines(keepends=True)
    need(lines.count(left+'\n') == lines.count(right+'\n') == 1, 'unknown module anchors')
    a,b = lines.index(left+'\n'),lines.index(right+'\n')
    need(a<b and 0<FREE_START-BASE<FREE_END-BASE<=len(body), 'invalid free interval')
    pos = 0x203a4a2
    for line in lines[a+1:b]:
        match = re.fullmatch(r' \. = (0x[0-9a-f]+);\n',line)
        if match:
            address = int(match.group(1),16)
            need(pos < address < FREE_END, 'module ordering')
            pos = address
        else:
            need(line in [f' ASSERT(. == {hex(pos)}, "module {kind} mismatch")\n'
                          for kind in ('size','address')], 'occupied module script')
    need(not any(body[FREE_START-BASE:FREE_END-BASE]), 'nonempty module payload')
    for name,_,_,vma,lma,size,_ in image_map.sections(elf.stream.getvalue()):
        for addr in (lma,vma):
            need(addr+size<=FREE_START or addr>=FREE_END, 'module occupied by '+name)
    insertion = [' . = '+hex(FREE_START)+';', *entry_lines,
                 ' ASSERT(. <= '+hex(FREE_END)+', "replacement code exceeds free interval")']
    return ''.join(lines[:a+1])+'\n'.join(insertion)+'\n'+''.join(lines[b:])

def plan(script,elf,body,names,code_base,spec=None,reuse=False):
    start=BASE+len(body)
    sections=elf_sections(elf)
    support=sections['.c_support']
    need(support[0]+support[1]==start and script.count(SUPPORT)==1,'unrecognized end of main code')
    syms=defined(elf)
    refs,slots=applications.references(elf,names,spec,body)
    vacated={}
    allowed=set()
    entry_lines=[]
    for n in names:
        section='.c_'+n
        need(n in syms and section in sections,'missing function '+n)
        addr,size=syms[n]
        need(code_base<=addr<addr+size<=start and size%2==0 and addr%2==0 and
             sections[section]==(addr,size,'SHT_PROGBITS',6),'fixed or shared entry '+n)
        owners={n}
        if n in slots:
            word,alias=slots[n]
            if alias:owners.add(alias)
            owners.update(applications.EXTRA.get(n,()))
            allowed.update(range(word-BASE,word-BASE+4))
        else:
            need(struct.pack('<I',addr) not in body,'literal reference to old entry '+n)
        need({k for k,(p,_) in syms.items() if addr<=p<addr+size}==owners,'unexpected function alias')
        for origin,at in branches(refs[n],n in slots):
            origin_addr,origin_len,_,_=sections[origin]
            need(code_base<=origin_addr<=at and at+6<=origin_addr+origin_len<=start,
                 'caller outside ordinary code')
            allowed.update(range(at-BASE,at-BASE+6))
        line=f' {section} : {{ *({section}) }}'
        need(script.splitlines().count(line)==1,'fixed or repeated placement '+n)
        # Preserve the addresses in the rest of the image, including all
        # externally referenced functions. LLD leaves the vacated space empty.
        script=script.replace(line,' . = '+hex(addr+size)+';')
        entry_lines.append(line)
        vacated[n]=(addr-BASE,addr-BASE+size)
        allowed.update(range(addr-BASE,addr-BASE+size))
    if reuse:
        return claim_space(script,elf,body,entry_lines),vacated,allowed,refs,slots
    return script.replace(SUPPORT,SUPPORT+'\n'+'\n'.join(entry_lines)),vacated,allowed,refs,slots
def verify_change(reference,changed,oldbody,body,names,allowed,vacated,fixes,old_refs,slots,spec=None,reuse=False):
    if reuse:
        need(len(body)==len(oldbody),'image length changed')
    else:
        need(len(body)>len(oldbody),'replacement body missing')
    before=defined(reference);after=defined(changed)
    old=elf_sections(reference);new=elf_sections(changed)
    need(before.keys()==after.keys() and old.keys()==new.keys(),'unplanned symbol or section change')
    for key in old:
        if key not in {'.c_'+n for n in names}:need(old[key]==new[key],'other section changed '+key)
    new_refs,updated=applications.references(changed,names,spec,body)
    need(slots==updated,'app slot or alias changed')
    moving=set(names)|{alias for _,alias in slots.values() if alias}
    for n in slots:moving.update(applications.EXTRA.get(n,()))
    for key in before:
        if key not in moving:need(before[key]==after[key],'another entry moved '+key)
    moved={'.c_'+n for n in names}
    report={}
    tail=FREE_START if reuse else len(oldbody)+BASE
    branch_map={(int(r['address'],16),r['symbol']):int(r['corrected_target'],16) for r in fixes}
    for n in names:
        p,size=after[n]
        lo,hi=vacated[n]
        need(p==tail and size>0 and new['.c_'+n]==(p,size,'SHT_PROGBITS',6),'bad replacement extent')
        need(len(body)>=hi and not any(body[lo:hi]),'old implementation still present')
        need(struct.pack('<I',BASE+lo) not in body,'unexpected old entry address')
        targets=branches(new_refs[n],n in slots)
        pinned=[x for x in branches(old_refs[n],n in slots) if x[0] not in moved]
        need([x for x in targets if x[0] not in moved]==pinned,'caller set changed')
        for origin,at in targets:need(branch_map.get((at,n))==p,'bad direct call')
        report[n]=dict(old=hex(lo+BASE),old_bytes=hi-lo,new=hex(p),new_bytes=size,
                       calls=[dict(section=origin,address=hex(at))for origin,at in targets])
        if n in slots:
            addr,alias=slots[n]
            report[n]['AppEntry']=dict(address=hex(addr),symbol=alias or n,ABI='int(int)')
        tail+=size
    if reuse:
        need(FREE_START<tail<=FREE_END,'unexpected module extent')
    else:
        need(tail==BASE+len(body),'unexpected image tail')
    for i,(a,b) in enumerate(zip(oldbody,body)):
        if a!=b:
            need(i in allowed or (reuse and FREE_START<=i+BASE<tail),
                 'unexpected difference at '+hex(i+BASE))
    return report

def build(cli):
    tc=cli.bin.resolve()
    res=cli.resources.resolve()
    bundle=check_bundle(res,cli.manifest_sha256)
    original=cli.baseline.resolve()
    ref=load(existing(original,'offline.json'))
    need(ref['result']=='PASS_OFFLINE_C_REBUILD' and ref['resources']==cli.manifest_sha256 and
         ref['source']==bundle['archive'] and pin(tc/'clang.exe')==ref['compiler'],'baseline identity')
    spec_path=FW/'profiles/system-c-recovery-9288s.json'
    need(pin(spec_path)==bundle['profile'],'wrong firmware profile')
    spec=load(spec_path)
    ordinary=cli.function or []
    builtins=cli.builtin or []
    names=list(dict.fromkeys(ordinary+builtins))
    app_spec=spec if builtins else None
    need(not set(ordinary).intersection(applications.registry(spec)), 'use --builtin for an AppEntry')
    sources={r['name']:r['source'] for r in spec['functions'] if 'cpu_boundary' not in r}
    need(names and all(k in sources for k in names),'unknown function or CPU boundary')
    # A variant relocates ordinary main-image functions. A boot-copy
    # leaf must stay in IRAM and be requalified with the complete image.
    fixed={r['name'] for r in spec['functions'] if 'fixed_iram_entry' in r}
    need(not fixed.intersection(names),'cannot relocate the fixed IRAM leaf')
    units={Path(sources[k]).stem for k in names}
    src=FW/'src'
    need(len(names)==len(ordinary)+len(builtins),'repeated function')
    out=cli.out.resolve()
    out.mkdir(parents=True,exist_ok=False)
    header=[]
    if builtins:
        contract=out/'app_contract.h'
        contract.write_bytes(applications.contract(spec,builtins))
        header=['-include',contract]
    objects=[];inputs={}
    for name in bundle['order']:
        row=bundle['objects'][name]
        if name in DATA_GENERATORS and ref.get('reused_table_objects',8):obj=existing(res,'data/'+name+'.o')
        else:obj=existing(original,row['object'])
        need(pin(obj)==row['sha256'],'unverified baseline object '+name)
        if name in units:
            source=source_tree.sources(src).file(name+'.c')
            need(row['object']=='C/'+name+'.o' and row['source']=='src/'+name+'.c','invalid unit')
            need(pin(source)!=row['source_sha256'],'source unchanged '+name)
            new=out/(name+'.o')
            subprocess.run([tc/'clang.exe','--target=s1c33-none-elf','-Oz','-ffreestanding',
                            '-fno-builtin','-fno-stack-protector','-Werror',*source_tree.sources(src).includes,*header,
                            '-c',source,'-o',new],check=True)
            prev,now=parse_elf(obj),parse_elf(new)
            a,b=elf_sections(prev),elf_sections(now)
            need(a.keys()==b.keys(),'unexpected additional storage')
            for section in a:
                old_bytes=prev.get_section_by_name(section).data()
                current_bytes=now.get_section_by_name(section).data()
                if section in {'.c_'+n for n in names}:
                    need(old_bytes!=current_bytes,'function has no compiled change')
                else:need(a[section]==b[section] and old_bytes==current_bytes,'undeclared change '+section)
            obj=new
            inputs[name]=dict(source=pin(source),object=pin(new))
        elif row['kind']=='project_c':
            need(pin(existing(FW,row['source']))==row['source_sha256'],'undeclared source '+name)
        objects.append(obj)
    need(set(inputs)==units,'missing translation unit')
    results={}
    for layout in LAYOUTS:
        old=original/layout
        assets=res/layout
        ref=bundle['layouts'][layout]
        old_elf=existing(old,'output.elf')
        old_knl=existing(old,'guest-only.knl')
        need(pin(old_elf)==ref['budget']['elf'] and pin(old_knl)==ref['kernel'],'reference link')
        elf=parse_elf(old_elf)
        base=old_knl.read_bytes()[64:]
        code=int(ref['budget']['code_base'],16)
        script,holes,permitted,refs,slots=plan((assets/'direct.ld').read_text('utf8'),elf,base,names,code,app_spec,cli.reuse_code_space)
        folder=out/layout
        folder.mkdir()
        ld=folder/'variant.ld'
        ld.write_text(script,encoding='utf8',newline='\n')
        target=folder/'variant.elf'
        run_linker(tc/'ld.lld.exe',['--emit-relocs','-T',ld,'-Map='+str(folder/'variant.map'),
                  *objects,assets/'external.o','-o',target],folder/'link.rsp')
        fixes=repair(target)
        from iram_idle import check_counter
        check_counter(target)
        raw=folder/'body.raw'
        subprocess.run([tc/'llvm-objcopy.exe','-O','binary',target,raw],check=True)
        body=raw.read_bytes()
        edits=verify_change(elf,parse_elf(target),base,body,names,permitted,holes,fixes,refs,slots,app_spec,cli.reuse_code_space)
        h=bytearray((res/'template.hdr').read_bytes())
        struct.pack_into('<IQ',h,20,len(body),checksum(body))
        image=bytes(h)+body
        validate_knl(image)
        ram=fixed_ram.audit(spec,target)
        budget=image_map.audit(target.read_bytes(),body,spec,code)
        if cli.reuse_code_space:
            before=ref['budget']
            total=sum(e['new_bytes'] for e in edits.values())
            need(budget['image_to_heap_gap']==before['image_to_heap_gap'] and
                 budget['unassigned_zero_bytes']==before['unassigned_zero_bytes']-total+
                 sum(e['old_bytes'] for e in edits.values()), 'reused code budget')
        declared=spec['fixed_RAM_objects']
        declared_size=sum(item['bytes'] for item in declared.values())
        need(budget['ram_objects']==len(declared)==ref['budget']['ram_objects'] and
             ram['total_bytes']==budget['named_ram_bytes']==declared_size==ref['budget']['named_ram_bytes'] and
             budget['image_to_heap_gap']>0,'RAM or code budget')
        need(offline_fs_usb.verify_image(target.read_bytes(),image)['materialized_sha256']==
             offline_fs_usb.verify_object(objects[bundle['order'].index('native_fs_usb_rom')].read_bytes())['materialized_sha256'],
             'ROM changed')
        results[layout]=dict(baseline=ref['kernel'],image=digest(image),elf=pin(target),
                             changed=edits,budget=budget)
        if cli.reuse_code_space:
            results[layout]['reused_space']=dict(start=hex(FREE_START),limit=hex(FREE_END),
                    used=total,remaining=FREE_END-FREE_START-total)
        (folder/'test-only.knl').write_bytes(image)
        print(layout,edits,flush=True)
    check_bundle(res,cli.manifest_sha256)
    for name,row in inputs.items():
        need(pin(source_tree.sources(src).file(name+'.c'))==row['source'],'source changed during link')
        need(pin(out/(name+'.o'))==row['object'],'object changed during link')
    persist(out/'variant.json',dict(result='LINKED_TEST_ONLY',driver=pin(Path(__file__)),
            app_relocations=pin(Path(applications.__file__)),builtins=builtins,
            inputs=inputs,layouts=results,resources=cli.manifest_sha256,archive=bundle['archive'],
            hardware_verified=False,whole_system_C_complete=False))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for field in ('bin','resources','baseline','out'):parser.add_argument('--'+field,required=True,type=Path)
    parser.add_argument('--manifest-sha256',required=True)
    parser.add_argument('--function',action='append',help='ordinary C function with direct callers')
    parser.add_argument('--builtin',action='append',help='registered native PFUN provider from ROM_builtin_app_slots')
    parser.add_argument('--reuse-code-space',action='store_true',
                        help='link changed code into the previously vacated module interval')
    build(parser.parse_args())
