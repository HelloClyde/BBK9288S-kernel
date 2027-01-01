"""Link and ABI constraints for the dictionary IRAM stack switch."""
import struct

GATE='native_dictionary_SpeechFrame'
CONT='dictionary_decode_on_iram'
DECODER='native_audio_SpeechReadFrame'
CALLER='native_dictionary_PlayCompressedWord'
FRAME='native_dictionary_speech'

def check(value,message):
    if not value:raise ValueError('dictionary PCM: '+message)

def verify_link(spec,elf):
    if not any(f['name']==GATE for f in spec.get('cpu_support',[])):return {}
    return inspect(elf.read_bytes())

def inspect(blob):
    check(blob[:6]==b'\x7fELF\x01\x01','requires little endian ELF32')
    table=struct.unpack_from('<I',blob,32)[0]
    stride,n,strings=struct.unpack_from('<HHH',blob,46)
    check(stride==40 and 0<strings<n,'section table')
    rows=[struct.unpack_from('<10I',blob,table+i*stride)for i in range(n)]
    def string(idx,offset):
        s=rows[idx][4]+offset
        return blob[s:blob.index(b'\0',s)].decode()
    def section(name):
        hits=[index for index,row in enumerate(rows)if string(strings,row[0])==name]
        check(len(hits)==1,'missing or duplicated '+name)
        return hits[0]
    idx=section('.cpu_'+GATE);source=section('.c_'+CALLER);target=section('.c_'+DECODER)
    _,typ,flags,entry,off,size,*_=rows[idx]
    check(typ==1 and flags&7==6 and size==48 and not entry%2,'section extent')
    symtab=section('.symtab');sym=rows[symtab]
    check(sym[1]==2 and sym[9]==16,'symbol table type')
    payload=memoryview(blob)
    symbols={};ram=[]
    for i,rec in enumerate(struct.iter_unpack('<IIIBBH',payload[sym[4]:sym[4]+sym[5]])):
        offset,pc,length,kind,other,owner=rec
        if kind==17 and string(sym[6],offset)==FRAME:
            check(pc==0x22f851c and length==52 and string(strings,rows[owner][0])=='.bss.'+FRAME,'speech RAM object')
            ram.append(i)
        if owner==idx and kind&15!=3:
            check(kind==18 and pc==entry and length==48,'noncanonical symbol inside the CPU transfer')
        if owner not in (idx,source,target) or kind&15!=2:continue
        name=string(sym[6],offset)
        check(name not in symbols,'duplicate '+name)
        symbols[name]=(i,pc,length,kind,other,owner)
    check({name for name,value in symbols.items()if value[-1]==idx}=={GATE},'bridge sharing')
    check(symbols[GATE][1:]==(entry,48,18,0,idx),'public boundary')
    check(CONT not in symbols,'unexpected split continuation')
    check(struct.unpack_from('<HHH',blob,off)==(0xa414,0xc0fc,0x6c05),'SP capture or IRAM stack address')
    check(struct.unpack_from('<H',blob,off+46)==(0x640,),'compiled RET')
    check(CALLER in symbols and symbols[CALLER][1:]==(rows[source][3],292,18,0,source),'public caller')
    check(DECODER in symbols and symbols[DECODER][1:]==(rows[target][3],rows[target][5],18,0,target),'decoder')
    delta=rows[target][3]-(entry+20)
    canonical=(0xc000|((delta>>19)&8191),0xc000|((delta>>9)&8191),0x1c00|((delta>>1)&255))
    check(struct.unpack_from('<3H',blob,off+16)==canonical,'canonical two-EXT CALL')
    outgoing=[];incoming=[]
    for row in rows:
        if row[1]!=4:continue
        check(row[6]==symtab and row[9]==12,'relocation table')
        for at,info,addend in struct.iter_unpack('<IIi',payload[row[4]:row[4]+row[5]]):
            reference=info>>8;kind=info&255
            if row[7]==idx:outgoing.append((at,reference,kind,addend))
            if reference==symbols[GATE][0]:incoming.append((row[7],at,kind,addend))
    check(len(ram)==1,'unique speech RAM object')
    check(outgoing==[(entry+16+i*2,symbols[DECODER][0],7+i,0) for i in range(3)]+
                    [(entry+22+i*2,ram[0],3+i,4) for i in range(3)],'decoder call and byte-count target')
    check(struct.unpack_from('<4H',blob,off+22)==(0xc045,0xde14,0x6e0a,0x3ca4),'compiled R10 address and R4 count')
    check(struct.unpack_from('<8H',blob,off+30)==(0x241,0xa003,0xa012,0x24f,0xa041,0xd17c,0xc54c,0x3cf4),'restore then publish caller SP')
    check(incoming==[(source,rows[source][3]+162+i*2,7+i,0) for i in range(3)],'sole caller')
    return dict(gate=hex(entry),decoder_call=hex(entry+16),public_bytes=48,local_bytes=0,
                caller=hex(rows[source][3]+162),decoder=hex(rows[target][3]),cpu_section_bytes=48)

def verify_types(tree):
    check(not any(d['name']==CONT for d in tree['declarations']),'obsolete continuation')
    rows=[d for d in tree['declarations']if d['definition']and d['name']==GATE]
    check(len(rows)==1,'single C bridge definition')
    d=rows[0]
    check(d['storage']=='external'and d['attributes']==['NoInlineAttr','SectionAttr','UsedAttr']
          and d['raw_type']=='void (void *)'and d['contains_inline_assembly']and not d['noreturn'],'C bridge ABI')
    refs=tree['function_references']
    check([r['caller']for r in refs if r['callee']==GATE]==[CALLER],'single public caller')
    calls=[(r['callee'],r['visible_type'])for r in refs if r['caller']==GATE]
    check(calls==[('__builtin_stack_address','void *(void)'),(DECODER,'int (void *)')],
          'entry SP before the C decoder call')
    return dict(entry=GATE,signature=d['signature'],calls=calls,ordinary_return=True)

def speech_producer(code):
    marker='\n'+GATE+':'
    check(code.count(marker)==1,'compiler gate')
    inline=False;ops=[]
    for line in code.split(marker,1)[1].splitlines():
        op=' '.join(line.partition(';')[0].split())
        if line.strip()==';APP':inline=True
        elif line.strip()==';NO_APP':inline=False
        elif op.startswith('.size'):break
        elif op and not op.endswith(':'):ops.append((inline,op))
    check(not inline and ops==[
        (False,'ld.w %r4, %sp'),(False,'ext 252'),(False,'ld.w %r5, 0'),
        (True,'ld.w %sp, %r5'),(True,'pushn %r15'),(True,'ld.w %r0, %ahr'),(True,'ld.w %r1, %alr'),
        (True,'pushn %r1'),(False,'call '+DECODER),
        (False,'ext '+FRAME+'+4@h'),(False,'ext '+FRAME+'+4@m'),(False,'ld.w %r10, '+FRAME+'+4@l'),
        (False,'ld.w [%r10], %r4'),(True,'popn %r1'),(True,'ld.w %ahr, %r0'),
        (True,'ld.w %alr, %r1'),(True,'popn %r15'),(True,'ld.w %sp, %r4'),
        (True,'ext 4476'),(True,'ext 1356'),(True,'ld.w [%r15], %r4'),(False,'ret')],
        'count must be a C store before POPN, caller SP must be published afterwards')

def verify_producer(source,out,include_dirs=()):
    import subprocess
    from link_c_module import config
    output=out/'speech-transfer.s'
    args=[opt for d in include_dirs for opt in ('-I',d)]
    subprocess.run([config.TOOLCHAIN/'clang.exe','--target=s1c33-none-elf','-Oz','-ffreestanding',
                    '-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding',
                    '-I',source.parent,*args,'-S',source,'-o',output],check=True)
    speech_producer(output.read_text())
