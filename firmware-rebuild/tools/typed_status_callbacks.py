"""Actual C status/clock constructors must materialize real owned callbacks.

Both final whole and C-probe ELFs retain the exact object-relative ABS_H/M/L
sites and resolve them to section-backed FUNCs. No original function address,
ABS import, callback metadata replacement, or supplier fixture is accepted.
This gate complements the recovered-body/ABI/volatile-order evidence; it does
not execute GUI callbacks or prove whole-system runtime/stack correctness.
"""
from pathlib import Path
import hashlib,struct
from fixed_c_data_symbols import ELF32

ROWS = {'native_status_proc': {'name': 'native_status_proc', 'start': '0x2040aaa', 'end': '0x2041b90', 'source': 'status_window.c', 'return': 'int', 'code_size': 3566, 'original_sha256': 'adec6d53b86e17fc78917b91b7b34ab03d54f5dca64ff91c264d5ee265d6f864'}, 'native_launcher_shell_visible': {'name': 'native_launcher_shell_visible', 'start': '0x203f8b2', 'end': '0x203f8ba', 'source': 'status_window.c', 'return': 'unsigned', 'code_size': 10, 'original_sha256': 'e94d5eddc883db6e8e82f662afba8a49ecbabf2c1e3874644e440fc540d5d9be'}, 'native_status_clock_proc': {'name': 'native_status_clock_proc', 'start': '0x204298c', 'end': '0x2042bb6', 'source': 'status_clock.c', 'return': 'int', 'code_size': 604, 'original_sha256': 'cc77703f842456124443457a36710921d51113f27ed955046f8f21d46a96c307'}, 'native_status_clock_create': {'name': 'native_status_clock_create', 'start': '0x2042bb6', 'end': '0x2042c30', 'source': 'status_clock.c', 'return': 'void', 'code_size': 140, 'original_sha256': '971f85806357064c9491debdcfdc3820d8f8887b6cac6376d6886c93ef7c4037'}, 'native_status_backend_42C30': {'name': 'native_status_backend_42C30', 'start': '0x2042c30', 'end': '0x2042c88', 'source': 'status_clock.c', 'return': 'int', 'code_size': 94, 'original_sha256': 'bfb573b20a59c8779447da3610e45ff4708f01aee86adbd4b6fb2dc6dafbde0a'}, 'native_status_main_create': {'name': 'native_status_main_create', 'start': '0x2041b90', 'end': '0x2041bf8', 'source': 'status_constructor.c', 'return': 'void', 'code_size': 108, 'original_sha256': 'a1e8b147e4e2ac9122f938610c0cc494fb1554a066e3cae224fbfe8053fee9a4'}, 'native_status_create': {'name': 'native_status_create', 'start': '0x2041bf8', 'end': '0x2041c14', 'source': 'status_constructor.c', 'return': 'unsigned', 'code_size': 36, 'original_sha256': 'ca11b06152a42cc655ab7105b0b3d1bc7414befd46541b0917177becec2029eb'}, 'native_gui_power_SelectStatusGraphic': {'name': 'native_gui_power_SelectStatusGraphic', 'start': '0x20434fc', 'end': '0x204357e', 'source': 'gui_power_status.c', 'return': 'void', 'code_size': 70, 'original_sha256': '295528c1b0b4969152b14c9a7029422f913a6c5a4f15a5f984f9dc706ff4a816'}, 'native_gui_power_AlarmPending': {'name': 'native_gui_power_AlarmPending', 'start': '0x2067324', 'end': '0x206732c', 'source': 'gui_power_status.c', 'return': 'unsigned', 'code_size': 10, 'original_sha256': '699f6348bfa411ec778dd58d632b8a3a2e45b91e336a02eadbf23ad4d26eb6f0'}}
PAIRS = (('status_constructor.c','native_status_main_create','native_status_proc',42),
         ('status_clock.c','native_status_clock_create','native_status_clock_proc',44))
sha=lambda b:hashlib.sha256(b).hexdigest()
def require(ok,message):
    if not ok:raise ValueError('Status batch: '+message)

def validate_status_profile(spec,body=None,base=0x2000000):
    selected={f['name']:f for f in spec['functions']}
    active=set(selected)&set(ROWS)
    if not active:return False
    require(active==set(ROWS),'all nine ordinary entries must be selected together')
    require(len(selected)==len(spec['functions']),'duplicate function names')
    spans=sorted((int(f['start'],16),int(f['end'],16),f['name'])for f in spec['functions'])
    require(all(a[1]<=b[0]for a,b in zip(spans,spans[1:])),'original ranges overlap')
    for name,want in ROWS.items():
        f=selected[name]
        require(all(f.get(k)==want[k]for k in ('name','start','end','source','return')),'profile ABI/range/source differs: '+name)
        require(not f.get('cpu_boundary'),'ordinary entry cannot be CPU glue')
        require(name not in spec.get('imports',{})and name not in spec.get('bindings',{}),'ordinary entry is numeric import/binding: '+name)
        if body is not None:
            first,last=int(f['start'],16)-base,int(f['end'],16)-base
            require(0<=first<last<=len(body)and sha(body[first:last])==want['original_sha256'],'original bytes differ: '+name)
    return True

def function(elf,name):
    found=[s for s in elf.symbols if s['name']==name]
    require(len(found)==1,'exactly one symbol required: '+name)
    f=found[0]
    require(f['type']==2 and f['bind']==1 and f['other']==0,'real GLOBAL DEFAULT FUNC required: '+name)
    require(0<f['shndx']<len(elf.sections),'section-backed function required: '+name)
    section=elf.sections[f['shndx']]
    require(section['name']=='.c_'+name and section['flags']&4 and section['type']==1,'actual primary C code section required: '+name)
    require(f['size']==ROWS[name]['code_size'],'actual C function size differs: '+name)
    local=f['value']-section['address']
    require(0<=local<=section['size']-f['size'],'function outside its code section: '+name)
    return f,section,local

def callback_rows(elf,constructor,callback,site):
    f,section,local=function(elf,constructor);rows=[]
    for r in elf.sections:
        if r['type']!=4 or r['info']!=section['index']:continue
        require(r['entsize']==12 and r['size']%12==0,'malformed constructor relocations')
        for off,info,addend in struct.iter_unpack('<IIi',elf.payload(r)):
            symbols=[s for s in elf.symbols if s['table']==r['link']and s['index']==info>>8]
            require(len(symbols)==1,'relocation symbol missing')
            s=symbols[0]
            if s['name']==callback:
                rows.append(dict(offset=off-f['value'],type=info&255,addend=addend,symbol=s['name'],symbol_value=s['value']))
    expected=[dict(offset=site+2*i,type=3+i,addend=0,symbol=callback)for i in range(3)]
    require([{k:v for k,v in r.items()if k!='symbol_value'}for r in rows]==expected,'exact zero-addend callback ABS_H/M/L sites differ: '+constructor)
    words=struct.unpack_from('<3H',elf.payload(section),local+site)
    require(words[0]&0xe000==0xc000 and words[1]&0xe000==0xc000 and words[2]&0xfc00==0x6c00,'callback actual LD.W materialization differs: '+constructor)
    value=((words[0]&8191)<<19)|((words[1]&8191)<<6)|((words[2]>>4)&63)
    return rows,value


ALARM='native_alarm_Dispatch'
def alarm_read(e,linked):
    # The only status dependency on this object is the pending word (offset 8).
    f,section,local=function(e,'native_gui_power_AlarmPending')
    matches=[s for s in e.symbols if s['name']==ALARM]
    require(len(matches)==1,'unique alarm object')
    s=matches[0]
    require(s['bind']==1 and s['other']==0,'alarm linkage')
    if linked:
        require(0<s['shndx']<len(e.sections) and (s['type'],s['value'],s['size'])==(1,0x22f8be4,12),'alarm data address')
        owner=e.sections[s['shndx']]
        require((owner['name'],owner['type'],owner['flags'],owner['address'],owner['size'],owner['align'])==
                ('.bss.'+ALARM,8,3,0x22f8be4,12,4),'alarm object must be a dedicated NOLOAD section')
    else:
        require((s['shndx'],s['type'],s['value'],s['size'])==(0,0,0,0),'expected unresolved alarm data')
    seen=[]
    for r in e.sections:
        if r['type']!=4 or r['link']!=s['table']:continue
        if linked and r['info']!=section['index']:continue
        for off,info,addend in struct.iter_unpack('<IIi',e.payload(r)):
            if info>>8==s['index']:
                require(r['info']==section['index'],'unrelated alarm consumer in status object')
                seen.append((off-f['value'],info&255,addend))
    require(seen==[(0,3,8),(2,4,8),(4,5,8)],'pending word relocations')
    code=e.payload(section)[local:local+f['size']]
    require(code.hex()==('45c02fdeca6ea4304006' if linked else '00c000c00a6ca4304006'),'alarm pending load and return')
    return dict(symbol=ALARM,offset=8,relocations=3,linked=linked)


STATUS_LAUNCHER_STATE = {
    'native_launcher_shell_flag': (0x238074c, 'native_launcher_shell_visible', (0,)),
    'native_launcher_image_source': (0x23807b0, 'native_status_proc', (186,1416,2238)),
    'native_launcher_program_active': (0x2380790, 'native_status_proc', (2468,2498,2828,3108)),
    'native_launcher_category': (0x22a6dd4, 'native_status_proc', (2674,)),
}

def verify_launcher_state(e,linked):
    """Require exact incoming references, dedicated NOLOAD owners and linked addresses."""
    records=[]
    for key,(address,name,sites) in STATUS_LAUNCHER_STATE.items():
        f,section,local=function(e,name)
        matches=[s for s in e.symbols if s['name']==key]
        require(len(matches)==1,'ambiguous launcher state '+key)
        s=matches[0]
        require(s['bind']==1 and not s['other'],'launcher state must be GLOBAL DEFAULT')
        if linked:
            require((s['value'],s['type'],s['size'])==(address,1,4) and
                    0<s['shndx']<len(e.sections),'bad launcher RAM symbol: '+key)
            owner=e.sections[s['shndx']]
            require((owner['name'],owner['address'],owner['size'],owner['align'],owner['type'],owner['flags'])==
                    ('.bss.'+key,address,4,4,8,3),'launcher state NOLOAD '+key)
        else:
            require((s['value'],s['type'],s['size'],s['shndx'])==(0,0,0,0),'expected unresolved launcher state '+key)
        refs=[]
        for rel in e.sections:
            if rel['type']!=4 or rel['link']!=s['table']:continue
            if linked and rel['info']!=section['index']:continue
            for at,info,addend in struct.iter_unpack('<IIi',e.payload(rel)):
                if info>>8!=s['index']:continue
                require(rel['info']==section['index'],'unexpected status consumer '+key)
                refs.append((at-f['value'],info&255,addend))
        require(refs==[(at+2*i,3+i,0) for at in sites for i in range(3)],'status launcher sites '+key)
        for site in sites:
            x,y,z=struct.unpack_from('<3H',e.payload(section),local+site)
            register=0x6c02 if key=='native_launcher_category' else 0x6c0a
            require(x&0xe000==y&0xe000==0xc000 and z&0xfc0f==register,'launcher LD.W materialization')
            value=((x&8191)<<19)|((y&8191)<<6)|((z>>4)&63)
            require(value==(address if linked else 0),'launcher encoded address '+key)
        if key=='native_launcher_image_source':
            # Clear the image owner even on successful timer creation.
            # R10 = &image_source, R11 = 0, R8 = R0, [R10] = R11.
            code=e.payload(section)
            require(code[local+192:local+198]==bytes.fromhex('0b6c082eab3c'),
                    'status must initialize launcher image source to zero')
        records.append(dict(symbol=key,linked=linked,sites=list(sites),relocations=len(refs)))
    return records

def verify_status_objects(paths,spec):
    require(validate_status_profile(spec),'Status batch is not selected')
    parsed={n:ELF32(Path(p).read_bytes())for n,p in paths.items()};functions=[];undefined=set()
    for name,row in ROWS.items():
        e=parsed[row['source']];require(e.etype==1,'source object is not ET_REL')
        f,section,local=function(e,name)
        functions.append(dict(name=name,source=row['source'],bytes=f['size'],code_sha256=sha(e.payload(section)[local:local+f['size']])))
    allowed={f['name']for f in spec['functions']}|{f['name']for f in spec.get('C_support',[])}
    # Three explicit label records are data providers only. The whole ELF
    # must materialize every use via the typed, read-only C object.
    import launcher_probe
    providers=launcher_probe.names(spec)
    expected={'status_clock.c':'native_app_rom_start_labels',
              'status_constructor.c':'native_app_rom_status_labels',
              'status_window.c':'native_app_rom_launcher_files'}
    for file,e in parsed.items():
        uses={s['name']for s in e.symbols if not s['shndx']and s['name']in providers}
        want={expected[file]} if file in expected else set()
        require(uses==want,'unexpected status label record: '+file)

    data=[]
    for source,e in parsed.items():
        deps={s['name']for s in e.symbols if s['name']and s['shndx']==0}
        if source in expected:deps.remove(expected[source])
        if source=='status_window.c':
            from fixed_ram import active
            require(active(spec),'status requires active fixed RAM')
            for key,(address,_,_) in STATUS_LAUNCHER_STATE.items():
                require(key in deps and spec['fixed_RAM_objects'].get(key)==dict(address=hex(address),bytes=4),
                        'launcher state contract '+key)
                deps.remove(key)
            data.extend(verify_launcher_state(e,False))
        if source=='gui_power_status.c' and (ALARM in deps or ALARM in spec.get('fixed_RAM_objects',{})):
            from fixed_ram import active
            require(ALARM in deps and spec.get('fixed_RAM_objects',{}).get(ALARM)==dict(address='0x22f8be4',bytes=12)
                    and active(spec),'alarm RAM contract')
            data.append(alarm_read(e,False))
            deps.remove(ALARM)
        undefined.update(deps)
    require(undefined<=allowed,'ordinary dependency not selected real C: '+str(sorted(undefined-allowed)))
    callbacks=[]
    for source,constructor,callback,site in PAIRS:
        rows,value=callback_rows(parsed[source],constructor,callback,site)
        require(value==0,'unlinked callback materialization must contain relocation placeholder, not old address')
        owner=ROWS[callback]['source'];function(parsed[owner],callback)
        callbacks.append(dict(constructor=constructor,callback=callback,site=site,rows=rows,real_C_owner=owner))
    return dict(result='PASS_FOUR_REAL_C_OBJECTS_NINE_PRIMARY_FUNCS_TWO_TYPED_CALLBACK_CONSTRUCTORS',functions=functions,callbacks=callbacks,ordinary_dependencies=sorted(undefined),data_dependencies=data)

def verify_status_elf(path,with_alarm=False):
    e=ELF32(Path(path).read_bytes());require(e.etype==2,'final image/probe must be ET_EXEC')
    owners=[]
    for name,row in ROWS.items():
        f,section,local=function(e,name)
        require(f['value']!=int(row['start'],16),'original body address used for '+name)
        require(0x2396000<=f['value']<0x2400000,'actual C function outside whole/probe C memory budget: '+name)
        owners.append(dict(name=name,value=hex(f['value']),size=f['size'],section=section['name']))
    callbacks=[]
    for source,constructor,callback,site in PAIRS:
        rows,value=callback_rows(e,constructor,callback,site);target=function(e,callback)[0]
        require(all(r['symbol_value']==target['value']for r in rows),'callback relocation resolves to wrong target symbol')
        require(value==target['value'],'actual constructor materialized bytes differ from real C callback address')
        callbacks.append(dict(constructor=constructor,callback=callback,target=hex(value),object_relative_site=site,rows=rows))
    return dict(elf=str(path),sha256=sha(Path(path).read_bytes()),owners=owners,callbacks=callbacks,data_dependencies=([alarm_read(e,True)] if with_alarm else [])+verify_launcher_state(e,True))

def verify_status_batch_link(out,spec,body,base):
    if not validate_status_profile(spec,body,base):return None
    out=Path(out)
    sources={r['source']for r in ROWS.values()}
    objects=verify_status_objects({n:out/'C'/(Path(n).stem+'.o')for n in sources},spec)
    linked=[verify_status_elf(out/k,any(r['symbol']==ALARM for r in objects['data_dependencies']))for k in ('C/C-probe.elf','system-C.elf')]
    return dict(result='PASS_STATUS_C_BATCH_OBJECTS_AND_BOTH_ELFS_REAL_CALLBACK_OWNERS_EXACT_SITES',objects=objects,linked=linked)
