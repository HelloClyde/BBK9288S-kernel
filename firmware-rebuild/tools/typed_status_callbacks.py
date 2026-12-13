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

ROWS = {'native_status_proc': {'name': 'native_status_proc', 'start': '0x2040aaa', 'end': '0x2041b90', 'source': 'status_window.c', 'return': 'int', 'code_size': 3446, 'original_sha256': 'adec6d53b86e17fc78917b91b7b34ab03d54f5dca64ff91c264d5ee265d6f864'}, 'native_launcher_shell_visible': {'name': 'native_launcher_shell_visible', 'start': '0x203f8b2', 'end': '0x203f8ba', 'source': 'status_window.c', 'return': 'unsigned', 'code_size': 10, 'original_sha256': 'e94d5eddc883db6e8e82f662afba8a49ecbabf2c1e3874644e440fc540d5d9be'}, 'native_status_clock_proc': {'name': 'native_status_clock_proc', 'start': '0x204298c', 'end': '0x2042bb6', 'source': 'status_clock.c', 'return': 'int', 'code_size': 598, 'original_sha256': 'cc77703f842456124443457a36710921d51113f27ed955046f8f21d46a96c307'}, 'native_status_clock_create': {'name': 'native_status_clock_create', 'start': '0x2042bb6', 'end': '0x2042c30', 'source': 'status_clock.c', 'return': 'void', 'code_size': 144, 'original_sha256': '971f85806357064c9491debdcfdc3820d8f8887b6cac6376d6886c93ef7c4037'}, 'native_status_backend_42C30': {'name': 'native_status_backend_42C30', 'start': '0x2042c30', 'end': '0x2042c88', 'source': 'status_clock.c', 'return': 'int', 'code_size': 94, 'original_sha256': 'bfb573b20a59c8779447da3610e45ff4708f01aee86adbd4b6fb2dc6dafbde0a'}, 'native_status_main_create': {'name': 'native_status_main_create', 'start': '0x2041b90', 'end': '0x2041bf8', 'source': 'status_constructor.c', 'return': 'void', 'code_size': 108, 'original_sha256': 'a1e8b147e4e2ac9122f938610c0cc494fb1554a066e3cae224fbfe8053fee9a4'}, 'native_status_create': {'name': 'native_status_create', 'start': '0x2041bf8', 'end': '0x2041c14', 'source': 'status_constructor.c', 'return': 'unsigned', 'code_size': 36, 'original_sha256': 'ca11b06152a42cc655ab7105b0b3d1bc7414befd46541b0917177becec2029eb'}, 'native_gui_power_SelectStatusGraphic': {'name': 'native_gui_power_SelectStatusGraphic', 'start': '0x20434fc', 'end': '0x204357e', 'source': 'gui_power_status.c', 'return': 'void', 'code_size': 70, 'original_sha256': '295528c1b0b4969152b14c9a7029422f913a6c5a4f15a5f984f9dc706ff4a816'}, 'native_gui_power_AlarmPending': {'name': 'native_gui_power_AlarmPending', 'start': '0x2067324', 'end': '0x206732c', 'source': 'gui_power_status.c', 'return': 'unsigned', 'code_size': 10, 'original_sha256': '699f6348bfa411ec778dd58d632b8a3a2e45b91e336a02eadbf23ad4d26eb6f0'}}
PAIRS = (('status_constructor.c','native_status_main_create','native_status_proc',42),
         ('status_clock.c','native_status_clock_create','native_status_clock_proc',40))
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

def verify_status_objects(paths,spec):
    require(validate_status_profile(spec),'Status batch is not selected')
    parsed={n:ELF32(Path(p).read_bytes())for n,p in paths.items()};functions=[];undefined=set()
    for name,row in ROWS.items():
        e=parsed[row['source']];require(e.etype==1,'source object is not ET_REL')
        f,section,local=function(e,name)
        functions.append(dict(name=name,source=row['source'],bytes=f['size'],code_sha256=sha(e.payload(section)[local:local+f['size']])))
    allowed={f['name']for f in spec['functions']}|{f['name']for f in spec.get('C_support',[])}
    for e in parsed.values():undefined.update(s['name']for s in e.symbols if s['name']and s['shndx']==0)
    require(undefined<=allowed,'ordinary dependency not selected real C: '+str(sorted(undefined-allowed)))
    callbacks=[]
    for source,constructor,callback,site in PAIRS:
        rows,value=callback_rows(parsed[source],constructor,callback,site)
        require(value==0,'unlinked callback materialization must contain relocation placeholder, not old address')
        owner=ROWS[callback]['source'];function(parsed[owner],callback)
        callbacks.append(dict(constructor=constructor,callback=callback,site=site,rows=rows,real_C_owner=owner))
    return dict(result='PASS_FOUR_REAL_C_OBJECTS_NINE_PRIMARY_FUNCS_TWO_TYPED_CALLBACK_CONSTRUCTORS',functions=functions,callbacks=callbacks,ordinary_dependencies=sorted(undefined))

def verify_status_elf(path):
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
    return dict(elf=str(path),sha256=sha(Path(path).read_bytes()),owners=owners,callbacks=callbacks)

def verify_status_batch_link(out,spec,body,base):
    if not validate_status_profile(spec,body,base):return None
    out=Path(out)
    sources={r['source']for r in ROWS.values()}
    objects=verify_status_objects({n:out/'C'/(Path(n).stem+'.o')for n in sources},spec)
    linked=[verify_status_elf(out/'C/C-probe.elf'),verify_status_elf(out/'system-C.elf')]
    return dict(result='PASS_STATUS_C_BATCH_OBJECTS_AND_BOTH_ELFS_REAL_CALLBACK_OWNERS_EXACT_SITES',objects=objects,linked=linked)
