"""The 0x74 compatibility copy of an existing C provider. No additional
profile entry. The same C source emits the unrolled high implementation.
"""
import struct,hashlib,json,re
from pathlib import Path
from native_flow import Image
MAIN='native_input_RotatePortraitScreen'
LOW='native_input_BootRotate'
SOURCE='input_iram_rotation.c'
PIN='d78557e19352d6340570d2eb93ba119692de388f4a9573d2fa69f06f2f023e5a'
LMA=0x2001bfc;VMA=0x74;SIZE=218
ORIGINAL='399c6cdc43c0863b7ad7ad26405828cd06280dfa7d24a6bf775da8864c79926d'
COMPILED='80388fb10f95ba0e4e1d2d8095c3ab4de6829e0ef14b8d5d4c8a0b4ae84a975e'
FRAME='3c76398af0ddba839c411e0ec3b9daeb9ffd86ab4335a8c8a50efb84d66b4dc5'
HIGH='17ab6fa6561e82b6fcee0a313d2cb70fadc7a9de9784fefefd92563a7fb291fd'
BODY='8b8182973c1023fe7bc0d080eb55d4dca9acdc657d3f0e9dbe9ab99a9603c8a8'
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,reason):
    if not ok:raise ValueError('rotation: '+reason)
def active(spec):
    q,=[x for x in spec['functions']if x['name']==MAIN]
    require(q.get('proven_runtime_entry_aliases')==['0x74'] and (q['source'],int(q['start'],0),int(q['end'],0))==(SOURCE,LMA,LMA+SIZE),
            'original screen owner')
    for k in (LOW,LOW+'_body'):
        require(not any(x['name']==k for x in spec['functions']) and k not in spec['imports'] and k not in spec['bindings'],'extra provider')
    return True
def trim(s):
    words=s.splitlines(keepends=True)
    require(len(words)>109 and all(re.match(r'^ [^\n]+ ; '+format(LMA+2*i,'08x')+r' ',w) for i,w in enumerate(words[:110])),'assembly extent')
    require(words[108].rstrip().endswith('02001cd4 ret') and words[109].rstrip().endswith('02001cd6 nop'),'slot boundary')
    return ''.join(words[109:])
def layout(t):
    anchor=' /DISCARD/ :'
    require(t.count(anchor)==1 and '.rotate_entry'not in t,'linker insertion')
    lines=''' .rotate_entry 0x74 : AT(0x2001bfc) { KEEP(*(.rotate_entry)) }
 ASSERT(LOADADDR(.rotate_entry)==0x2001bfc && SIZEOF(.rotate_entry)==24, "rotation frame")
 .rotate_body 0x8c : AT(0x2001c14) { KEEP(*(.rotate_body)) }
 ASSERT(LOADADDR(.rotate_body)==0x2001c14 && SIZEOF(.rotate_body)==158, "rotation C")
 ASSERT(native_input_BootRotate==0x74 && native_input_BootRotate_body==0x8c, "rotation labels")
 ASSERT(.==0x12a, "rotation code overlaps IRAM scratch")
'''
    return t.replace(anchor,lines+anchor)
def inspect(elf,relocations=None):
    path=Path(elf);data=path.read_bytes()
    require(data[:6]==b'\x7fELF\x01\x01','ELF type')
    po,so=struct.unpack_from('<II',data,28)
    ps,pn,ss,sn,st=struct.unpack_from('<5H',data,42)
    secs=[struct.unpack_from('<10I',data,so+i*ss)for i in range(sn)]
    segs=[struct.unpack_from('<8I',data,po+i*ps)for i in range(pn)]
    def name(table,at):
        start=secs[table][4]+at
        return data[start:data.index(0,start)].decode()
    indices={};code={};addr={};seen=set()
    for n,snme,where,length,digest in (
          (LOW,'.rotate_entry',VMA,24,FRAME),(LOW+'_body','.rotate_body',0x8c,158,BODY),
          (MAIN,'.c_'+MAIN,None,24,FRAME),(MAIN+'_body','.c_body_'+MAIN,None,544,HIGH)):
        (idx,sec),=[(i,s)for i,s in enumerate(secs)if name(st,s[0])==snme]
        a=sec[3]
        require(sec[1:3]==(1,6) and sec[5]==length and (a==where if where else a>=0x2000000),'section '+n)
        off=sec[4];piece=data[off:off+length]
        load,=[r for r in segs if r[0]==1 and r[1]<=off and off+length<=r[1]+r[4]]
        require(load[2]+off-load[1]==a and load[3]+off-load[1]==(LMA+a-VMA if where else a)and load[6]==5,'mapping '+n)
        require(sha(piece)==digest,'machine pin '+n)
        indices[n]=idx;code[n]=piece;addr[n]=a
    require(addr[MAIN+'_body']==addr[MAIN]+24,'high body not adjacent')
    for tab in secs:
        if tab[1]in (4,9)and tab[7]in indices.values():
            require(tab[7]in (indices[MAIN],indices[LOW])and tab[1]==4 and tab[5]==36,'additional relocation')
        if tab[1]!=2:continue
        for p in range(tab[4],tab[4]+tab[5],tab[9]):
            k,at,size,info,other,idx=struct.unpack_from('<IIIBBH',data,p)
            n=name(tab[6],k)
            if n in indices:
                require(n not in seen and (at,size,info,idx)==(addr[n],len(code[n]),18,indices[n]),'function '+n)
                seen.add(n)
            elif n=='native_gui_boot_DisplayTransfer':
                raise ValueError('obsolete display transfer alias')
            elif info&15==2:
                require(idx not in indices.values() and not(VMA<=at<VMA+SIZE or LMA<=at<LMA+SIZE),'additional alias '+repr((n,at,size,idx)))
    require(seen==indices.keys(),'missing entry')
    if relocations is None:relocations=json.loads(path.with_suffix('.relocations.json').read_bytes())['records']
    for n in (MAIN,LOW):
        a=addr[n]
        records=[r for r in relocations if a<=int(r['address'],0)<a+len(code[n])+len(code[n+'_body'])]
        edge,=records
        require(int(edge['address'],0)==a+10 and edge['symbol']==n+'_body'and int(edge['corrected_target'],0)==a+24,'CALL target')
    require(not any(r['symbol']==LOW for r in relocations),'unapproved low caller')
    block=(code[LOW]+code[LOW+'_body']).ljust(SIZE,b'\0')
    require(sha(block)==COMPILED,'padding')
    return block,dict(symbol=LOW,owner=MAIN,source=SOURCE,VMA=hex(VMA),LMA=hex(LMA),slot_bytes=SIZE,
                      frame_bytes=24,body_bytes=158,private_zeroed_scratch=['0x12c','0x14c'],sha256=COMPILED,
                      high_entry=hex(addr[MAIN]),high_body_sha256=HIGH,new_profile_entries=0)
def verify_image(elf,probe,stock,expected,rebuilt):
    code,proof=inspect(elf)
    require(code==inspect(probe)[0] and sha(stock[0x1bfc:0x1cd6])==ORIGINAL,'probe or original')
    expected[0x1bfc:0x1cd6]=code
    require(rebuilt[0x1bfc:0x1cd6]==code,'whole slot differs')
    return proof
def types(decl,src):
    require(sha(Path(src).read_bytes().replace(b'\r\n',b'\n'))==PIN,'shared source')
    calls=[(r['caller'],r['callee'])for r in decl['function_references']]
    require(calls==[(MAIN,MAIN+'_body'),(LOW,LOW+'_body'),(MAIN+'_body','rotate_pixels'),(LOW+'_body','rotate_pixels')],'shared rotation logic')
    for n in (MAIN,MAIN+'_body',LOW,LOW+'_body','rotate_pixels'):
        x,=[r for r in decl['declarations']if r['definition']and r['name']==n]
        require(x['signature']=={'return':'void','parameters':['unsigned int']if n=='rotate_pixels'else [],
                'variadic':False,'unspecified_parameters':False}and not x['noreturn']and
                x['contains_inline_assembly']==(n in (MAIN,LOW)),'ABI '+n)
        attrs=['AlwaysInlineAttr']if n=='rotate_pixels'else['NoInlineAttr','SectionAttr','UsedAttr']
        require(x['attributes']==attrs,'rotation attributes '+n)
def audit(built,body,op):
    from audit_c_stack import own_frame,cpu_boundary,display_body_policy
    block,proof=inspect(built/'system-C.elf')
    require(block==inspect(built/'C/C-probe.elf')[0]==body[0x1bfc:0x1cd6],'image mismatch')
    mem=Image(block,VMA,VMA,0x12a,op)
    f=cpu_boundary(mem,VMA,0x8c,'display_full_register_frame',0x8c)
    require(f['CPU_assembly_bytes']==16 and f['C_display_entry_bytes']==8,'IRAM rotation entry split')
    q=display_body_policy(mem,0x8c,0x12a)
    r=own_frame(mem,0x8c,0x12a)
    require(f['machine_own_frame_max_bytes']==64 and r['machine_own_frame_max_bytes']==0 and r['balanced_exit_paths']==1,
            'original 68-byte total frame required')
    proof.update(frame=f,body={**q,**r},including_inner_CALL_max_depth=68)
    return proof
