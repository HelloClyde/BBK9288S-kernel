"""Typed ownership of filesystem constants and two small adjacent ROM objects."""
from pathlib import Path
import hashlib,struct,subprocess
from fixed_c_data_symbols import ELF32
SOURCE='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
HEADER='084d97f2ff075e5ab7e91206cbb32e08bd371eae65761fd25a959cdf98544a15'
BASE=0x2000000
APP='.app_rom_player_and_media'
FIRST=0x2234104
FIELDS=(
 ('native_fs_rename_read_mode',FIRST,4,'native_fs_rename_core'),
 ('native_fs_rename_write_mode',0x2234108,4,'native_fs_rename_core'),
 ('native_fs_count_wildcard',0x223410c,4,'native_fs_getfn'),
 ('native_fs_count_slash_wildcard',0x2234110,5,'native_fs_getfn'),
 ('native_fs_format_MBR',0x2234118,512,'native_fs_format'),
 ('native_fs_format_BPB',0x2234318,512,'native_fs_format'),
 ('native_fs_format_default_label',0x2234518,11,'native_fs_format'),
 ('native_fs_format_boot_label',0x2234524,11,'native_fs_format'),
 ('native_fs_month_days',0x2234530,12,'native_fs_packed_time'),
 ('native_fs_calendar_reserved',0x223453c,8,None))
EXTRA=(('native_scan_anchor_bytes',0x2234794,4,'.rom_scan_anchor'),
       ('native_usb_test_pattern',0x224d810,56,'.rom_after_nls'))
RANGES=((FIRST,0x2234544,'5546917279d355b15f73d3da06dbf7571fa62717d2b8428e89e6b825b6123463'),
        (0x2234794,0x2234798,'df3f619804a92fdb4057192dc43dd748ea778adc52bc498ce80524c014b81119'),
        (0x224d810,0x224d848,'eda5ccde0b05629816d28e1f773ff2b6591e06d766d6e61b2ce5e533b4938d9c'))
def sha(data):return hashlib.sha256(data).hexdigest()
def require(ok,what):
    if not ok:raise ValueError('Media ROM: '+what)
def names(spec):
    bound=set()
    for key,a,length,caller in FIELDS:
        if caller is None:continue
        require(spec['bindings'].get(key)==hex(a) and key not in spec['imports'],'expected binding '+key)
        bound.add(key)
    require(len(bound)==9,'filesystem field count')
    key,a,n,section=EXTRA[0]
    require((key,a,n,section)==('native_scan_anchor_bytes',0x2234794,4,'.rom_scan_anchor'),'scan pointer location')
    require(spec['bindings'].get(key)==hex(a) and key not in spec['imports'],'scan anchor binding')
    bound.add(key)
    return bound
def check(body):
    for a,b,pin in RANGES:require(sha(body[a-BASE:b-BASE])==pin,'data changed '+hex(a))
    for a in [0x234118,0x234318]:
        require(body[a+510:a+512]==b'\x55\xaa','template signature')
    require(not any(body[0x234115:0x234118])and body[0x234523]==body[0x23452f]==0,'alignment bytes')
    require(sum(body[0x234530:0x23453c])==365 and not any(body[0x23453c:0x234544]),'month table')
    require(not any(body[0x234794:0x234798])and not any(body[0x24d845:0x24d848]),'adjacent padding')
def line(section,ty,name,suffix,value):
    return f'__attribute__((used,aligned(4),section("{section}"))) const {ty} {name}{suffix}={value};'
def values(data):return '{'+','.join(map(str,data))+'}'
def declaration_source(source,src):
    raw=Path(source).read_bytes()
    require(sha(raw)==SOURCE,'factory digest')
    require(sha((src/'native_media_rom.h').read_bytes().replace(b'\r\n',b'\n'))==HEADER,'layout header')
    body=raw[64:];check(body)
    code=['#include "native_media_rom.h"']
    for key,a,length,caller in FIELDS:
        kind='volatile ft_u8'if caller else 'ft_u8'
        code.append(line('.field_'+key,kind,key,f'[{length}]',values(body[a-BASE:a-BASE+length])))
    key,a,n,section=EXTRA[0]
    code.append(line(section,'ft_u8',key,'[4]','{0}'))
    key,a,n,section=EXTRA[1]
    code.append(line(section,'struct NativeUsbPattern',key,'','{'+values(body[a-BASE:a-BASE+53])+',{0}}'))
    return ('\n'.join(code)+'\n').encode('ascii')

def compile_data(source,src,out,clang):
    declaration=declaration_source(source,src)
    out_obj=out/'native_media_rom.o'
    p=subprocess.run([str(clang),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector',
        '-Wall','-Wextra','-Werror','-I',str(src),'-x','c','-','-c','-o',str(out_obj)],
        input=declaration,stderr=subprocess.PIPE)
    if p.returncode:raise ValueError('media initializer rejected: '+'\n'.join(s[:180]for s in p.stderr.decode(errors='replace').splitlines()if 'error:'in s))
    return out_obj
def cut(text):
    for key,a,n,section in EXTRA:
        fragment=f'.section {section},"a",@progbits\n.incbin "original-body.bin", {a-BASE}, {n}\n'
        require(text.count(fragment)==1,'missing input '+section)
        text=text.replace(fragment,'')
    return text
def layout(script):
    anchor=f' {APP} : {{ *({APP}) }}'
    require(script.count(anchor)==1,'app media section')
    chunks=' '.join('*(.field_'+key+')'for key,_,_,_ in FIELDS)
    return script.replace(anchor,f' {APP} : {{ *({APP}) {chunks} }}')
def app_symbols(idx):
    # The 148-byte caption block and ten distinct objects form one 1236-byte
    # interval. The three short filename/volume strings need 5 alignment bytes.
    result={'native_app_rom_player_and_media':(0x2234070,148,0x11,idx)}
    for k,a,n,_ in FIELDS:result[k]=(a,n,0x11,idx)
    return result
def verify(path,original,body,probe=None):
    check(original);check(body)
    elf=ELF32(path.read_bytes());obj={};indices=set();uses={}
    for name,at,n,owner in [(k,a,z,APP) for k,a,z,c in FIELDS]+list(EXTRA):
        rows=[x for x in elf.symbols if x['name']==name]
        require(len(rows)==1,'symbol '+name)
        x=rows[0]
        require((x['type'],x['bind'],x['other'],x['value'],x['size'])==(1,1,0,at,n),'ownership '+name)
        s=elf.sections[x['shndx']];indices.add(x['shndx'])
        require(s['name']==owner and (s['type'],s['flags'],s['align'])==(1,2,4),'read-only '+owner)
        begin,end=(0x2234070,0x2234544)if owner==APP else(at,at+n)
        require(s['address']==begin and s['size']==end-begin,'extent '+name)
        payload=elf.payload(s)
        require(payload==body[begin-BASE:end-BASE]==original[begin-BASE:end-BASE],'load bytes '+name)
        obj[name]=dict(address=hex(at),section=owner,bytes=n,sha256=sha(payload[at-begin:at+n-begin]))
    by_id={(x['table'],x['index']):x for x in elf.symbols}
    callers={k:(a,c)for k,a,n,c in FIELDS if c}
    key,a,n,owner=EXTRA[0]
    callers[key]=(a,'native_fs_ScanPhysicalMap')
    origins=[x for x in elf.symbols if x['type']==2 and x['size'] and x['name']in {c for _,c in callers.values()}]
    for s in elf.sections:
        if s['type']not in (4,9):continue
        require(s['info']not in indices,'unexpected embedded relocation')
        if s['type']!=4:continue
        points=list(struct.iter_unpack('<IIi',elf.payload(s)))
        for i,(pc,info,add)in enumerate(points):
            name=by_id[s['link'],info>>8]['name']
            if name not in obj:continue
            require(name in callers and add==0,'data reference outside contract '+name)
            typ=info&255
            require(typ in (3,4,5),'materialization '+name)
            if typ!=3:
                j=i-(typ-3)
                require(j>=0 and points[j]==(pc-2*(typ-3),info-(typ-3),0),'stray extension '+name)
                continue
            require(points[i+1:i+3]==[(pc+2,info+1,0),(pc+4,info+2,0)],'incomplete triple '+name)
            addr,caller=callers[name]
            match=[x for x in origins if x['name']==caller and x['shndx']==s['info'] and x['value']<=pc<pc+6<=x['value']+x['size']]
            require(len(match)==1 and name not in uses,'wrong C reader '+name)
            section=elf.sections[s['info']]
            a,b,w=struct.unpack_from('<HHH',elf.payload(section),pc-section['address'])
            require(a>>13==b>>13==6 and w&0xfc00==0x6c00 and ((a&8191)<<19|(b&8191)<<6|(w>>4&63))==addr,'EXT address '+name)
            uses[name]=dict(caller=caller,site=hex(pc),target=hex(addr))
    require(set(uses)==set(callers),'missing C reader')
    if probe:
        p=ELF32(probe.read_bytes())
        for k,(a,c)in callers.items():
            found=[x for x in p.symbols if x['name']==k]
            require(len(found)==1 and (found[0]['value'],found[0]['size'],found[0]['type'],found[0]['shndx'])==(a,0,0,0xfff1),'probe alias '+k)
    return dict(result='PASS',objects=obj,readers=uses,app_bytes_already_counted=1088,app_alignment=5,
        new_bytes=60,anchor_consumer_extent_known=False,packet_reader_known=False,source_sha256=SOURCE,header_sha256=HEADER)
