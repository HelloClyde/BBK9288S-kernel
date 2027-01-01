# SPDX-License-Identifier: Apache-2.0
"""Share typed FS and preference constants with the standalone probe.

Only the existing read-only objects are materialized. They are compiled from
the private source using the full image's field generators. Neither the test
pattern nor the four-byte scan anchor implies any proven extent beyond it.
"""
import re
import struct
import subprocess
from fixed_c_data_symbols import ELF32, require
import rom_app_data as app
import rom_media as rom

APP=(
    (0x221099c,0x22109d4,'.app_rom_settings_defaults','1692019e2573657275ad0d21640e9872a9518570200538e74fcaa26036b665ce'),
    (0x2215f80,0x2217ae0,'.app_rom_preferences_labels','a515346c10695a610cb71b8dc748bc8362d43391c50f7e79df2aea10d625108b'),
    (0x2217bb0,0x2217c30,'.app_rom_account_window','ec391d56e8306bb18986c4630b52bc50ed282ef45025f0e698aa20f481c9a235'))
REGIONS=APP+tuple((a,b,n,h) for (a,b,h),n in zip(
    rom.RANGES,('.probe_fs_fields','.rom_scan_anchor','.rom_after_nls')))
REMOVE=['--remove-section='+n for a,b,n,h in REGIONS]
APP_SYMBOLS={'native_'+n[1:]:(a,b-a,n) for a,b,n,h in APP}
DATA={**APP_SYMBOLS,**{n:(a,z,'.probe_fs_fields') for n,a,z,c in rom.FIELDS},
      **{n:(a,z,s) for n,a,z,s in rom.EXTRA}}
PREF={'native_settings_'+k:hex(v)for k,v in (
    ('DefaultRecord',0x221099c),('MaximumRecord',0x22109b8),('RecordPath',0x2217bb8),
    ('DirectoryPath',0x2217bd0),('WriteMode',0x2217bd8),('ReadMode',0x2217bdc),
    ('WriteFailureText',0x2217be0),('EmptyCaption',0x22178c0))}
EXTERNAL={**PREF,**{n:hex(a)for n,a,z,c in rom.FIELDS if c},
          'native_scan_anchor_bytes':'0x2234794'}
# A field symbol prevents C33 -Oz from combining the two path/mode pointers
# into a single base and changing the live registers at three fopen calls.
PATH='native_settings_RecordPath'
FIELD=PATH+' = native_app_rom_account_window + 8;\n'


def enabled(spec):
    import usb_probe
    if not usb_probe.enabled(spec):
        return False
    require(not (set(DATA)|set(PREF)) & (set(spec['bindings'])|set(spec.get('imports',{}))),
            'FS/setting constants cannot be bound externally')
    return True


def names(spec):
    require(enabled(spec),'missing C media tables')
    return set(DATA)


def retired(previous,current):
    require(enabled(current),'missing typed media profile')
    prior=previous['bindings']
    require(not (set(DATA)|set(PREF)) & set(previous.get('imports',{})),'old media import')
    found={k:prior[k] for k in set(DATA)|set(PREF) if k in prior}
    require(not found or found==EXTERNAL,'incomplete or redirected media bindings')
    return found


def portable_layout(text):
    # Base manifests already contain the ten real FS objects. Remove only the
    # eight known literal aliases of the old settings consumer.
    pattern=r'(?m)^\s*('+'|'.join(map(re.escape,set(DATA)|set(PREF)))+r')\s*='
    found=re.findall(pattern,text)
    if found==[PATH] and text.count('\n'+FIELD)==1:
        return text
    require(len(found)==len(PREF) and set(found)==set(PREF),'portable media definitions')
    for name,value in PREF.items():
        line=name+' = '+value+';\n'
        require(text.count('\n'+line)==1,'portable media alias '+name)
        text=text.replace('\n'+line,'\n'+(FIELD if name==PATH else ''))
    return text


def layout(index):
    a,b,n,h=REGIONS[index]
    chunks=(' '.join('KEEP(*(.field_'+k+'))'for k,_,_,_ in rom.FIELDS)
            if n=='.probe_fs_fields' else 'KEEP(*('+n+'))')
    return f' {n} {a:#x} : {{ {chunks} }}\n ASSERT(SIZEOF({n}) == {b-a}, "{n} size")\n'


def object_paths(out):
    return [out/'media'/k for k in ('native_settings_rom.o','native_media_rom.o')]


def compile_objects(source,src,out,clang):
    data=source.read_bytes()
    require(rom.sha(data)==rom.SOURCE,'private source')
    body=data[64:]
    lines=['#include <'+h+'.h>'for h in
           ('native_settings_resources','native_settings_text','native_preferences_rom')]
    for a,b,n,pin in APP:
        raw=body[a-rom.BASE:b-rom.BASE]
        require(app.REGIONS.count((a,b,n))==1 and rom.sha(raw)==pin,'settings input '+n)
        r=app.Reader(raw)
        extra,kind,value=app.components(n.removeprefix('.app_rom_'),r,a)
        require(r.pos==b-a and kind=='GuiBank_'+n[9:],'record extent '+n)
        lines.append(extra[extra.index('_Static_assert('):])
        name='native_'+n[1:]
        lines.append(rom.line(n,'struct '+kind,name,'',value))
        lines.append(f'_Static_assert(sizeof({name})=={b-a},"{n} extent");')
    obj,media=object_paths(out)
    obj.parent.mkdir(exist_ok=True)
    subprocess.run([clang,'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin',
                    '-fno-stack-protector','-Wall','-Wextra','-Werror','-I',src,
                    '-x','c','-','-c','-o',obj],input=('\n'.join(lines)+'\n').encode('ascii'),check=True)
    require(rom.compile_data(source,src,obj.parent,clang)==media,'media object location')
    objects=[obj,media]
    for path,expected in ((obj,set(APP_SYMBOLS)),(media,set(DATA)-set(APP_SYMBOLS))):
        elf=ELF32(path.read_bytes())
        require(elf.etype==1 and elf.flags==0,'typed data object')
        rows=[r for r in elf.symbols if r['type']==1]
        require(len(rows)==len(expected) and {r['name']for r in rows}==expected,'initializer ownership')
        used=set()
        for row in rows:
            name=row['name']
            a,z,n=DATA[name]
            s=elf.sections[row['shndx']]
            if n=='.probe_fs_fields':n='.field_'+name
            require((row['value'],row['size'],row['bind'],row['other'])==(0,z,1,0) and
                    (s['name'],s['size'],s['type'],s['flags'],s['align'])==(n,z,1,2,4) and
                    elf.payload(s)==body[a-rom.BASE:a-rom.BASE+z],'initializer '+name)
            used.add(s['index'])
        for s in elf.sections:
            require(s['type'] not in (4,9) and
                    (not (s['flags']&2 and s['size']) or s['index'] in used),'unexpected data input')
    return objects


def _references(elf):
    # Exact field addends and call sites prevent accidentally retaining a
    # numeric setting address when the standalone link changes providers.
    settings,labels,paths=APP_SYMBOLS
    sites={'EnsureFile':[(4,PATH,0),(24,paths,32),(42,paths,32),(54,PATH,0),
                         (60,paths,40),(84,settings,0)],
           'ValidateRecord':[(o,settings,28+i)for o,i in (
               (0,20),(26,22),(50,21),(66,0),(80,2),(96,1),(136,17),(152,16),(176,23),(192,24))],
           'ReadRecord':[(18,PATH,0),(24,paths,44),(82,settings,0),(112,settings,0)],
           'WriteRecord':[(16,PATH,0),(22,paths,40),(84,paths,48),(90,labels,6464)],
           'WriteDefaultRecord':[(0,settings,0)]}
    required={('native_settings_'+name,o,key,a) for name,rows in sites.items()for o,key,a in rows}
    readers={n:c for n,a,z,c in rom.FIELDS if c}
    readers['native_scan_anchor_bytes']='native_fs_ScanPhysicalMap'
    all_calls={u[0] for u in required}|set(readers.values())
    origins=[x for x in elf.symbols if x['type']==2 and x['size'] and x['name'] in all_calls]
    by_id={(x['table'],x['index']):x for x in elf.symbols}
    result=[];seen=set()
    for s in elf.sections:
        if s['type']!=4:continue
        points=list(struct.iter_unpack('<IIi',elf.payload(s)))
        section=elf.sections[s['info']]
        for i,(pc,info,add) in enumerate(points):
            sym=by_id[s['link'],info>>8]
            name=sym['name']
            if name not in DATA and name!=PATH:continue
            typ=info&255
            require(typ in (3,4,5),'address materialization '+name)
            if typ!=3:
                j=i-(typ-3)
                require(j>=0 and points[j]==(pc-2*(typ-3),info-(typ-3),add),'stray extension '+name)
                continue
            require(points[i+1:i+3]==[(pc+2,info+1,add),(pc+4,info+2,add)],'incomplete triple '+name)
            match=[x for x in origins if x['shndx']==s['info'] and x['value']<=pc<pc+6<=x['value']+x['size']]
            require(len(match)==1,'missing C reader '+name)
            caller=match[0]['name']
            offset=pc-match[0]['value']
            address=sym['value']+add
            if name in readers:
                require(readers[name]==caller and name not in seen and add==0,'media field caller '+name)
                seen.add(name)
            else:
                key=(caller,offset,name,add)
                require(key in required,'settings field caller '+name)
                required.remove(key)
            a,b,w=struct.unpack_from('<HHH',elf.payload(section),pc-section['address'])
            require(a>>13==b>>13==6 and w&0xfc00==0x6c00 and
                    ((a&8191)<<19|(b&8191)<<6|(w>>4&63))==address,'EXT address '+name)
            result.append(dict(caller=caller,offset=offset,symbol=name,addend=add,target=hex(address)))
    require(not required and seen==set(readers) and len(result)==35,'missing media references')
    return sorted(result,key=lambda x:(x['caller'],x['offset']))


def inspect(path,full=False):
    elf=ELF32(path.read_bytes())
    require(elf.etype==2 and elf.flags==0,'media ELF type')
    owned=set()
    chunks={}
    for a,b,n,h in REGIONS:
        owner=rom.APP if full and n=='.probe_fs_fields' else n
        expected=0x2234070 if owner==rom.APP else a
        found=[s for s in elf.sections if s['name']==owner]
        require(len(found)==1,'media section '+owner)
        s=found[0]
        require((s['type'],s['flags'],s['align'],s['address'],s['size'])==
                (1,2,4,expected,b-expected),'read-only extent '+owner)
        data=elf.payload(s)[a-expected:]
        require(rom.sha(data)==h,'immutable data '+owner)
        chunks[n]=data
        owned.add(s['index'])
    for key,(at,size,n) in DATA.items():
        owner=rom.APP if full and n=='.probe_fs_fields' else n
        rows=[r for r in elf.symbols if r['name']==key]
        require(len(rows)==1,'single provider '+key)
        x=rows[0]
        require((x['value'],x['size'],x['type'],x['bind'],x['other'])==(at,size,1,1,0) and
                elf.sections[x['shndx']]['name']==owner,'typed provider '+key)
    prior=[x for x in elf.symbols if x['name'] in PREF]
    require(len(prior)==1 and prior[0]['name']==PATH and prior[0]['value']==int(PREF[PATH],16)
            and prior[0]['size']==0 and prior[0]['bind']==1 and prior[0]['shndx'] in owned and
            elf.sections[prior[0]['shndx']]['name']==APP[2][2],'derived record path')
    for s in elf.sections:
        if s['type'] in (4,9):
            require(s['info'] not in owned,'embedded pointer in media constants')
            width=12 if s['type']==4 else 8
            payload=elf.payload(s)
            require(len(payload)%width==0,'malformed relocation')
            for i in range(0,len(payload),width):
                pos,=struct.unpack_from('<I',payload,i)
                require(not any(a<=pos<b for a,b,n,h in REGIONS),'media payload relocation')
    return chunks,_references(elf)


def contract():
    return {n:dict(address=hex(a),bytes=b-a,file='C-'+n[1:]+'.bin',sha256=h)for a,b,n,h in REGIONS}


def split(elf):
    chunks,_=inspect(elf)
    for n,r in contract().items():
        elf.with_name(r['file']).write_bytes(chunks[n])
    return contract()


def compare(elf,metadata,body=None):
    require(metadata==contract(),'media fragment contract')
    data,refs=inspect(elf)
    for a,b,n,h in REGIONS:
        require(elf.with_name(metadata[n]['file']).read_bytes()==data[n],'media fragment '+n)
        if body is not None:
            require(data[n]==body[a-rom.BASE:b-rom.BASE],'linked data '+n)
    return data,refs


def verify(elf,original,body,probe):
    import json
    proof=rom.verify(elf,original,body)
    meta=json.loads(probe.with_suffix('.json').read_bytes())['media_fields']
    data,refs=compare(probe,meta,body)
    require(inspect(elf,full=True)==(data,refs),'media probe vs full')
    proof.update(probe_objects=len(DATA),media_fields=meta,typed_readers=refs,probe_bindings=0)
    return proof

