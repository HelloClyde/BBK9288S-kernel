"""Exact initialized-data source and typed per-VM callback pointer identities."""
from pathlib import Path
import gzip,json,struct
from test_c_recovery import ROOT,config
from native_flow import Image
from build_system_c import validated_ROM_pointer_slots
from typed_api_adapters import validated_API_adapter_slots
ROM=0x225270c;RAM=0x2380000;END=0x2395978;SIZE=END-RAM


def typed_fields(spec):
    raw=config.SOURCE.read_bytes()[64:]
    op=json.loads(gzip.decompress((ROOT/'firmware-rebuild/build/system-linked/native/opcode-map.json.gz').read_bytes()))['entries']
    memory=Image(raw,0x2000000,0x2000e54,0x2099016,op)
    api=json.loads((ROOT/'firmware-rebuild/profiles/subsystems-9288s.json').read_text(encoding='utf8'))
    slots=validated_ROM_pointer_slots(raw,0x2000000,spec,api,memory)
    adapters=validated_API_adapter_slots(raw,0x2000000,spec,api)
    names={int(f['start'],16):f['name']for f in spec['functions']}
    result=[]
    for at,row in sorted(slots.items()):
        original=int(row['original_target'],16)
        if not ROM<=at<ROM+SIZE or original not in names:continue
        provider=adapters[at]['provider']if at in adapters else names[original]
        result.append({'ROM':at,'RAM':RAM+at-ROM,'original':original,'provider':provider,
                       'provenance':row})
    # No unclassified address-like word is silently converted into a callback.
    qualified={r['ROM']for r in result}
    unclassified=[ROM+off for off in range(0,SIZE,4)
        if struct.unpack_from('<I',raw,ROM-0x2000000+off)[0]in names and ROM+off not in qualified]
    if unclassified:raise ValueError('unclassified C address in copied initializer data: '+repr(unclassified))
    return result


def source_image(spec,table,fields):
    original=config.SOURCE.read_bytes()[64:]
    data=bytearray(original[ROM-0x2000000:ROM-0x2000000+SIZE])
    for field in fields:
        struct.pack_into('<I',data,field['ROM']-ROM,table[field['provider']])
    return bytes(data)


def canonicalize(data,table,fields):
    if len(data)!=SIZE:raise ValueError('wrong initialized-data byte extent')
    result=bytearray(data)
    for field in fields:
        off=field['RAM']-RAM
        actual=struct.unpack_from('<I',result,off)[0]
        if actual!=table[field['provider']]:raise ValueError('copied callback belongs to another implementation: '+hex(field['RAM']))
        struct.pack_into('<I',result,off,field['original'])
    return bytes(result)


def run_initialized_data(guest,table,spec,module,implementation):
    """Run the per-VM producer; only moved original-ROM source needs a fixture."""
    name='native_runtime_initialize_data'
    fn=next((f for f in spec['functions']if f['name']==name),None)
    if fn is None or (fn['start'],fn['end'],fn['source'],fn['return'])!=('0x02004772','0x02004794','runtime_initialized_data.c','void'):
        raise ValueError('exact initialized-data C producer required')
    if type(implementation)is not int or implementation not in(0,1,2):raise ValueError('explicit original/linked/moved role required')
    if implementation==0:
        if module is not None or table[name]!=0x2004772:raise ValueError('factory data producer namespace differs')
    elif module is None or table[name]!=int(module['symbols'][name],16)or table[name]==0x2004772:
        raise ValueError('actual per-module C data producer required')
    if implementation:
        try:base=int(module['address'],16);end=base+module['bytes']
        except (KeyError,TypeError,ValueError):raise ValueError('actual C module extent required')from None
        if not 0x2396000<=base<=table[name]<end<0x2400000:
            raise ValueError('data producer outside original per-module code window')
    fields=typed_fields(spec);expected=source_image(spec,table,fields)
    if implementation:
        symbols={**module['symbols'],**module.get('C_support',{}),**module.get('CPU_labels',{})}
        for field in fields:
            actual=table[field['provider']]
            if actual!=int(symbols[field['provider']],16)or not base<=actual<end:
                raise ValueError('typed source callback belongs to another C module')
    original=config.SOURCE.read_bytes()[64:][ROM-0x2000000:ROM-0x2000000+SIZE]
    remote=guest.remote;before=remote.read(ROM,SIZE);saved=[]
    if before!=(original if implementation==2 else expected):raise ValueError('foreign initialized-data ROM source')
    try:
        if implementation==2:
            for field in fields:
                saved.append((field['ROM'],remote.read(field['ROM'],4)))
                remote.write(field['ROM'],struct.pack('<I',table[field['provider']]))
        if remote.read(ROM,SIZE)!=expected:raise ValueError('exact typed source relocation differs')
        _,events=guest.run(table[name],[])
        if events:raise ValueError('unexpected observer on initialized-data producer')
        if remote.read(RAM,SIZE)!=expected:raise ValueError('actual producer destination differs from complete source')
        canonicalize(remote.read(RAM,SIZE),table,fields)
        if remote.read(ROM,SIZE)!=expected:raise ValueError('producer changed its ROM source')
    finally:
        for at,data in reversed(saved):remote.write(at,data)
        if remote.read(ROM,SIZE)!=before:raise ValueError('borrowed ROM source was not restored')
    return {'actual_entry':hex(table[name]),'copied_bytes':SIZE,'typed_source_fields':len(fields),
            'implementation':implementation,'source_fixture_only':implementation==2,'output_RAM_patched':False}
