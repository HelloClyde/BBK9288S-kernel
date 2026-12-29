"""Read-only reserved prefix words and SDK roots. Full ELF only."""
from pathlib import Path
import struct,hashlib,subprocess
SOURCE='prefix_storage.c'
BASE=0x2000000
HEAD='.native_prefix'
AUDIO='.native_prefix_runtime_tail'
DICT='.native_prefix_tail'
RESERVED=(
    ('reserved01',4,12),('reserved05',20,4),('reserved09',36,12),
    ('reserved27',108,12),('reserved36',144,8),('reserved40',160,8),
    ('reserved48',192,8),('reserved115',460,52),
    ('audio_root',524,4),('dictionary_root',532,8),('dictionary_reserved',3024,44))
TABLES=(('audio',AUDIO,0x20c,0x234,30),('dictionary',DICT,0x214,0xb60,28))
def require(ok,msg):
    if not ok:raise ValueError('prefix data: '+msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def sources(spec):
    return [SOURCE]if any('fixed_prefix_entry'in f for f in spec.get('functions',()))else[]
def unique(t,old,new):
    require(t.count(old)==1,old)
    return t.replace(old,new)
def tag(t,kind,sec,count):
    anchor=f'.section {sec},"a",@progbits\n'
    sym='native_prefix_'+kind+'_words'
    need=f'.globl {sym}\n.type {sym},@object\n{sym}:\n'
    t=unique(t,anchor,anchor+need)
    require(len(t.split(need)[1].splitlines())==count and all(line.startswith('.long ')for line in t.split(need)[1].splitlines()),'word count '+kind)
    return t+f'.size {sym}, .-{sym}\n'
def split(head,tail):
    for i,(n,a,size) in enumerate(RESERVED):
        marker=f'.incbin "original-body.bin", {a}, {size}\n'
        if i==10:tail=unique(tail,marker,'')
        else:head=unique(head,marker,f'.section .prefix_live_{i+1},"a",@progbits\n' if i<9 else '')
    require('.incbin'not in head+tail,'unexpected remaining prefix input')
    return tag(head,'audio',AUDIO,30),tag(tail,'dictionary',DICT,28)
def rewrite(out):
    left=out/'prefix.s';right=out/'prefix_tail.s'
    h,t=split(left.read_text(),right.read_text())
    left.write_bytes(h.encode());right.write_bytes(t.encode())
def layout(text):
    sequence=[]
    for i,(n,a,length)in enumerate(RESERVED[:-1]):
        live=HEAD if not i else '.prefix_live_'+str(i)
        sequence.extend((f'KEEP(*({live}))',f'KEEP(*(.fixed_{n}))'))
    text=unique(text,' .native_prefix : { *(.native_prefix) }',' .native_prefix : { '+' '.join(sequence)+' }')
    text=unique(text,' .native_prefix_tail : { *(.native_prefix_tail) }',' .native_prefix_tail : { KEEP(*(.native_prefix_tail)) KEEP(*(.fixed_dictionary_reserved)) }')
    anchor=' /DISCARD/ :'
    checks=''.join(f' ASSERT(native_prefix_{n}=={BASE+a:#x}, "reserved address")\n'for n,a,size in RESERVED)
    checks+=''.join(f' ASSERT(native_prefix_{n}_words=={BASE+a:#x}, "SDK array start")\n'for n,sec,root,a,count in TABLES)
    return unique(text,anchor,checks+anchor)
def compile_data(root,out,clang):
    src=root/SOURCE
    require(sha(src.read_text('ascii').encode())=='a48ff4f5924699aa982d36ea9e2104a00baa693fcf68c23b8bca8cd71c66ccfa','prefix initializer source')
    require(sha((root/'native_runtime_table.c').read_text('ascii').encode())=='6c8dd89ef254ff5ff864e6ed30712561691edf1f657326e037da5aeb603114d7','runtime table source')
    obj=out/'prefix_storage.o'
    subprocess.run([str(clang),'--target=s1c33-none-elf','-O0','-ffreestanding','-fno-builtin','-fno-stack-protector',
        '-Wall','-Wextra','-Werror','-Werror=incompatible-pointer-types','-c',str(src),'-o',str(obj)],check=True)
    return obj
def validate(elf,body,stock,spec):
    require(sources(spec)==[SOURCE],'inactive')
    raw=Path(elf).read_bytes()
    require(raw[:6]==b'\x7fELF\x01\x01','ELF32 required')
    po,so=struct.unpack_from('<II',raw,28)
    ps,pn,ss,sn,st=struct.unpack_from('<5H',raw,42)
    sections=[struct.unpack_from('<10I',raw,so+i*ss)for i in range(sn)]
    segments=[struct.unpack_from('<8I',raw,po+i*ps)for i in range(pn)]
    def name(table,at):
        first=sections[table][4]+at
        return raw[first:raw.index(0,first)].decode()
    owners={}
    for sec,at,size in ((HEAD,0,540),(AUDIO,564,120),(DICT,0xb60,156)):
        (i,row),=[(j,s)for j,s in enumerate(sections)if name(st,s[0])==sec]
        offset=row[4]
        require(row[1:4]==(1,2,BASE+at)and row[5]==size,'read-only section '+sec)
        seg,=[r for r in segments if r[0]==1 and r[1]<=offset and offset+size<=r[1]+r[4]]
        require(seg[2]==seg[3] and seg[3]+offset-seg[1]==BASE+at and seg[6]==4,'mapping '+sec)
        require(raw[offset:offset+size]==body[at:at+size],'payload '+sec)
        owners[sec]=i
    expected={'native_prefix_'+n:(BASE+a,size,17,owners[HEAD if a<540 else DICT])for n,a,size in RESERVED}
    expected.update({'native_prefix_'+n+'_words':(BASE+a,4*count,17,owners[sec])for n,sec,root,a,count in TABLES})
    expected.update({n:(BASE+a,4*cnt,17,owners[HEAD])for n,a,cnt in LIVE})
    found={};relocs={};symbols={};attributes={}
    for row in sections:
        if row[1]==2:
            for ptr in range(row[4],row[4]+row[5],row[9]):
                k,at,length,info,other,idx=struct.unpack_from('<IIIBBH',raw,ptr)
                n=name(row[6],k)
                if n in expected:
                    require(n not in found and expected[n]==(at,length,info,idx),'real STT_OBJECT '+n)
                    found[n]=at
                elif idx in owners.values():require(info&15 in (0,3),'alias '+n)
                if info>>4==1 and n:
                    symbols[n]=at
                    attributes[n]=(info&15,length,idx)
        if row[1]not in (4,9)or row[7]not in owners.values():continue
        require(row[1]==4 and row[9]==12,'ELF32 RELA')
        tab=sections[row[6]]
        for ptr in range(row[4],row[4]+row[5],12):
            addr,info,add=struct.unpack_from('<IIi',raw,ptr)
            k,at=struct.unpack_from('<II',raw,tab[4]+(info>>8)*tab[9])
            n=name(tab[6],k)
            require(info&255==2 and not add and addr not in relocs,'single R_S1C33_32')
            require(at==struct.unpack_from('<I',body,addr-BASE)[0],'pointer '+n)
            relocs[addr]=(n,at)
    require(found.keys()==expected.keys(),'incomplete objects')
    rows=[]
    for n,a,size in RESERVED:
        entry=next((BASE+start for kind,sec,root,start,cnt in TABLES if a==root),None)
        if entry is None:
            data=bytes([255 if n=='reserved115' else 0])*size
            require(not any(BASE+a<=i<BASE+a+size for i in relocs),'relocation in padding')
        else:
            data=struct.pack('<I',entry).ljust(size,b'\0')
            require([i for i in relocs if BASE+a<=i<BASE+a+size]==[BASE+a],'root relocation')
        require(stock[a:a+size]==body[a:a+size]==data,'template '+n)
        rows.append(dict(symbol='native_prefix_'+n,address=hex(a+BASE),size=size,sha256=sha(data)))
    tables=[]
    for kind,sec,root,a,count in TABLES:
        sym='native_prefix_'+kind+'_words'
        require(relocs[BASE+root]==(sym,BASE+a),'root symbol '+sym)
        records=[r for r in spec['ROM_'+kind+'_API_slots']if int(r['table'],0)==BASE+a]
        require(len(records)==count and {r['index']for r in records}==set(range(count)),'SDK indexes '+kind)
        for r in records:
            at=int(r['address'],0);n=r['provider']
            require(at==BASE+a+4*r['index']and struct.unpack_from('<I',stock,at-BASE)[0]==int(r['original_target'],0),'stock '+n)
            require(relocs[at]==(n,symbols[n]),'linked SDK provider '+n)
        tables.append(dict(symbol=sym,address=hex(BASE+a),root=hex(BASE+root),relocation='R_S1C33_32',verified_slots=count))
    live=[]
    words=vector_rows(spec)
    require(len(relocs)==103+2+58,'unexpected prefix relocation count')
    for a,(n,original)in sorted(words.items()):
        require(struct.unpack_from('<I',stock,a)[0]==original,'stock vector '+n)
        require(n in symbols and relocs.get(BASE+a)==(n,symbols[n]),'linked vector '+n)
        kind,size,idx=attributes[n]
        require(0<idx<len(sections),'unbacked provider '+n)
        if a in ROOTS and a!=0:
            require(kind==1 and size=={512:228,516:1880,520:120,528:24}[a],
                    'SDK directory target '+n)
            require(symbols[n]==original,'SDK base '+n)
        else:
            require(kind==2 and sections[idx][2]&4,'CPU entry '+n)
            if not a:require(symbols.get('native_system_ResetEntry')==symbols[n],'reset alias')
            else:require(size>0,'empty IRQ provider '+n)
        live.append(dict(offset=a,provider=n,address=hex(symbols[n]),original=hex(original)))
    return dict(objects=rows,api_tables=tables,typed_bytes=172,zero_bytes=112,ff_bytes=52,pointers=2,
                api_slots=58,functions_added=0,live_words=live,live_bytes=412,live_objects=len(LIVE),
                hardware_irqs=98,assembly_payload_bytes=0)

# Every live word in the first 540 bytes is a C initializer. The ordinary
# dispatcher roots and reset alias are not ordinary hardware IRQ slots.
LIVE=(('native_vector_reset',0,1),('native_vector_block_1',16,1),
      ('native_vector_block_2',24,3),('native_vector_block_3',48,15),
      ('native_vector_block_4',120,6),('native_vector_block_5',152,2),
      ('native_vector_block_6',168,6),('native_vector_block_7',200,65),
      ('native_vector_api_roots',512,3),('native_vector_runtime_root',528,1))
ROOTS={0:('native_reset',0x200468a),512:('native_api_ros',0x2000a7c),
       516:('native_api_gui',0x2000324),520:('native_api_fs',0x20002ac),
       528:('native_runtime_table',0x200021c)}
def vector_rows(spec):
    words=dict(ROOTS)
    for k,rows in spec.items():
        if not k.startswith('ROM_')or not k.endswith('_vector_slots'):continue
        for r in rows:
            a=int(r['address'],0)-BASE
            require(a not in words and a%4==0,'duplicate or misaligned vector')
            words[a]=(r['provider'],int(r['original_target'],0))
    locations={a+4*i for _,a,n in LIVE for i in range(n)}
    require(len(words)==103 and locations==words.keys(),'live slots')
    return words

def consume_live(out,spec,assembly):
    words=vector_rows(spec)
    require(len(assembly)==98 and all(r['assembly_source']=='prefix.s' and
            r['ordinary_CALL_ABI'] is False for r in assembly),'IRQ inventory')
    require({int(r['address'],16)-BASE:r['provider']for r in assembly}==
            {a:name for a,(name,_)in words.items()if a not in ROOTS},'IRQ providers')
    head=out/'prefix.s'
    expected=[]
    for i,(symbol,at,count)in enumerate(LIVE):
        label=HEAD if i==0 else '.prefix_live_'+str(i)
        expected.append(f'.section {label},"a",@progbits\n')
        expected.extend('.long '+words[at+4*j][0]+'\n'for j in range(count))
    require(head.read_text('ascii')==''.join(expected),'unexpected prefix metadata')
    require(not(out/'prefix_tail.s').read_bytes(),'unexpected dictionary words')
    head.write_bytes(b'')
    assembly.clear()
    return [dict(address=hex(BASE+a),provider=name,C_source=SOURCE,ordinary_CALL_ABI=False)
            for a,(name,_)in sorted(words.items())if a not in ROOTS]
