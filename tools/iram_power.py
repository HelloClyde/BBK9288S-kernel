"""IRAM power service. Exactly one C entry with three internal helpers.
Four active IRQs, one unassigned IRQ and two delays are distinct CPU boundaries in iram_wake.
No linked addresses are allowed except the pre-shutdown audio call.
"""
from pathlib import Path
import iram_wake as wake
import iram_zero as initial
import hashlib,json,re,struct
from native_flow import Image,displacement
NAME='native_launcher_iram_EnterPower'
CALLER='native_launcher_backend_audio'
AUDIO='native_audio_ForceHardwareIdle'
SECTION='.c_'+NAME
VMA,LMA,SIZE=0x1584,0x2000fd8,2962
END=0x2001b98
PROFILE=dict(name=NAME,start=hex(LMA),end=hex(END),source='launcher_iram_power.c',
             fixed_power_entry=hex(VMA),C_entry_type='void (unsigned int)',C_entry_return_type='void')
PROFILE['return']='void'
ORIGINAL='bbbd80e80a153ccb147c503ea86c7b19caf058c6a39521836302e46707507e0e'
PREFIX='689b0c6458b3515bd8ebb91f967b3ffb2b7d98f4f1470b9319979f685a149eff'
NORMAL='5e0b637d78d2aebe623f340e836b530911be0856f7cfd1965b50e3e628fa2ea0'
REGIONS=[(NAME,0x1584,0x17e4,28),('shutdown_peripherals',0x17e4,0x1e62,76),
         ('await_wake',0x1e62,0x1ffa,68),('restart_peripherals',0x1ffa,0x2116,4)]
def sha(blob):return hashlib.sha256(blob).hexdigest()
def require(test,message):
    if not test:raise ValueError('IRAM power: '+message)

def active(spec):
    rows=[f for f in spec['functions'] if f['name']==NAME or 'fixed_power_entry'in f]
    if not rows:
        require(not wake.active(spec),'orphan wake code')
        return False
    require(wake.active(spec),'missing wake providers')
    require(rows==[PROFILE],'unexpected profile')
    import iram_idle
    require(iram_idle.active(spec),'missing neighboring IRAM idle')
    for table in ('imports','bindings'):
        require(NAME not in spec[table],'provider replaced by alias')
        for binding,value in spec[table].items():
            if value.startswith('0x'):
                a=int(value,16)
                require(not(VMA<=a<0x2144 or LMA<=a<END),'unqualified binding')
    require({CALLER,AUDIO}<={f['name']for f in spec['functions']},'missing outer caller/audio')
    return True

def cut_assembly(text):
    marker=lambda at:list(re.finditer(r'^ [^\n]+ ; '+format(at,'08x')+r' ',text,re.M))
    left,=marker(LMA);right,=marker(END)
    first,last=left.start(),right.start()
    gap=text[first:last]
    require('.section'not in gap and len(gap.splitlines())==1504,'expected 1504 original words')
    require(text[:first].splitlines()[-1].endswith('02000fd6 ret')and gap.splitlines()[-1].endswith('02001b96 ret'),'cut misalignment')
    return initial.cut(wake.trim(text[:first])+'.section .native_between_power_idle,"ax",@progbits\n'+text[last:])

def layout(text,whole):
    if whole:
        anchor=' .recovered_0000 : { *(.recovered_0000) }'
        require(text.count(anchor)==1,'unclassified boot owner')
        text=text.replace(anchor,anchor+'''
 ASSERT(. == 0x2000fd8, "IRAM power load start")
 . = 0x2001b98;
 .native_between_power_idle : { *(.native_between_power_idle) }
 ASSERT(. == 0x2001b9c, "IRAM idle counter changed")''')
    marker=' /DISCARD/ :'
    require(text.count(marker)==1 and SECTION not in text and NAME+' ='not in text,'duplicate linker symbol')
    rule=f''' OVERLAY 0x1584 : AT(0x2000fd8) {{ {SECTION} {{ KEEP(*({SECTION})) }} }}
 ASSERT(LOADADDR({SECTION}) == 0x2000fd8, "wrong IRAM power load address")
 ASSERT(SIZEOF({SECTION}) == 2962, "IRAM power extent")
 ASSERT({NAME} == 0x1584, "IRAM power entry")
'''
    return initial.layout(wake.layout(text.replace(marker,rule+marker),whole),whole)

def check_code(code,audio,*,isolated=False):
    require(len(code)==SIZE and sha(code[:14]+bytes(6)+code[20:])==NORMAL,'code changed outside the verified audio CALL')
    # The final three instructions derive R12, clear PSR from R0, and
    # enter the boot reader at R4, independent of the NAND ID decision.
    require(struct.unpack_from('<HHH',code,0x17d8-VMA)==(0x601c,0xa000,0x0604),
            'IRAM rail calculation, PSR restore or boot transfer changed')
    # A full profile may also be linked into emulator scratch RAM.
    # Normal image and stack checks must still reject this entire range.
    lower,upper=(0x2700000,0x27e0000) if isolated else (0x2000000,0x2400000)
    require(lower<=audio<upper and call(code,14,0x1592)==audio,'pre-shutdown audio target')
def call(code,slot,pc):
    a,b,w=struct.unpack_from('<HHH',code,slot)
    require(a&0xe000==b&0xe000==0xc000 and w&0xff00==0x1c00,'non-CALL transfer')
    return (pc+4+displacement(w,(a&8191,b&8191)))&0xffffffff
def inspect(elf,relocations=None,*,isolated=False):
    path=Path(elf);data=path.read_bytes()
    require(data[:6]==b'\x7fELF\x01\x01','ELF32 little-endian required')
    po,so=struct.unpack_from('<II',data,28)
    ps,pn,ss,sn,st=struct.unpack_from('<5H',data,42)
    secs=[struct.unpack_from('<10I',data,so+i*ss)for i in range(sn)]
    segs=[struct.unpack_from('<8I',data,po+i*ps)for i in range(pn)]
    def readname(table,at):
        start=secs[table][4]+at
        return data[start:data.index(0,start)].decode()
    (index,sec),=[(i,s)for i,s in enumerate(secs)if readname(st,s[0])==SECTION]
    require(sec[1:4]==(1,6,VMA)and sec[5]==SIZE,'section type, flags, VMA or size')
    slot=sec[4]
    load,=[r for r in segs if r[0]==1 and r[1]<=slot and slot+SIZE<=r[1]+r[4]]
    require(load[2]+slot-load[1]==VMA and load[3]+slot-load[1]==LMA and load[6]==5,'load mapping')
    code=data[slot:slot+SIZE]
    funcs={};low=[]
    for tab in secs:
        if tab[1]in (4,9) and tab[7]==index:
            require(tab[1]==4 and tab[5]==36,'only one external relative triple permitted in IRAM')
        if tab[1]!=2:continue
        for p in range(tab[4],tab[4]+tab[5],tab[9]):
            k,at,length,info,other,idx=struct.unpack_from('<IIIBBH',data,p)
            n=readname(tab[6],k)
            if n==NAME:require(info==18 and idx==index,'expected STT_FUNC, never an ABS assignment')
            if info&15!=2 or idx>=sn or idx==0:continue
            if idx==index:low.append((n,at,at+length,info))
            elif VMA<=at<0x2144:
                # Only the audited, section-defined speech overlay functions
                # reuse this VMA. The speech linker audit independently checks
                # every load address, byte and call into these exact sections.
                import iram_speech as speech
                require(n in speech.REGIONS and at in speech.RESET_ADDRESSES|speech.FILTER_ADDRESSES|speech.LPC_ADDRESSES|speech.SPECTRAL_ADDRESSES and at==speech.REGIONS[n][0]
                        and info==18 and length==speech.REGIONS[n][2] and readname(st,secs[idx][0])=='.c_'+n,
                        'unqualified alias into the power VMA')
            else:require(not(LMA<=at<END),'alias into the power load address')
            if info==18:
                sy=secs[idx];funcs[n]=(at,length,sy[4]+at-sy[3])
    require(sorted(low)==sorted((n,a,z,18 if n==NAME else 2) for n,a,z,_ in REGIONS),'function locations or sizes')
    check_code(code,funcs[AUDIO][0],isolated=isolated)
    if relocations is None:relocations=json.loads(path.with_suffix('.relocations.json').read_bytes())['records']
    site,=[r for r in relocations if r['symbol']==NAME]
    import iram_speech as speech
    domain=[r for r in relocations if VMA<=int(r['address'],16)<0x2144]
    speech_edges={a:speech.EXTERNAL[z]for a,z in speech.OUTGOING.items()if VMA<=a<0x2144}
    require(len(domain)==69 and len(speech_edges)==68 and
            {int(r['address'],16):r['symbol']for r in domain if r['symbol']!=AUDIO}==speech_edges,
            'unexpected call crossing the power/speech overlay')
    outgoing,=[r for r in domain if r['symbol']==AUDIO]
    pc=int(site['address'],16);a,n,o=funcs[CALLER]
    import launcher_power_transfer as transfer
    bridge=transfer.inspect(data,isolated=isolated)
    require(a==int(bridge['gate'],16)and n==bridge['public_bytes']==42 and pc==a+30 and
            int(bridge['stage_call'],16)+8==pc and int(site['corrected_target'],16)==call(data,o+pc-a,pc)==VMA,
            'launcher caller target')
    require(outgoing['symbol']==AUDIO and int(outgoing['address'],16)==0x1592 and
            int(outgoing['corrected_target'],16)==funcs[AUDIO][0],'IRAM external dependency')
    return code,dict(initial_data=initial.inspect(elf),symbol=NAME,section=SECTION,LMA=hex(LMA),VMA=hex(VMA),bytes=SIZE,sha256=sha(code),
                  normalized_sha256=NORMAL,caller=hex(pc),pre_shutdown_audio=hex(funcs[AUDIO][0]),
                  original_iram_prefix_sha256=PREFIX,compiled_iram_prefix_sha256=wake.COMPILED,
                  wake_entries=wake.inspect(elf)[1],real_SLP='0x1f32',boot_call='0x17dc',
                  boot_destination=['0x200','0x1600'],provider_count=1)
def check_payload(payload,audio):
    require(sha(payload[0xe54:0xfd8])==wake.COMPILED,'IRQ and delay prefix changed')
    check_code(payload[0xfd8:0xfd8+SIZE],audio)
    require(payload[0xfd8+SIZE:0x1b98]==bytes(46),'nonzero IRAM tail')
def verify_image(elf,probe,stock,rebuilt,expected,opcodes,relocations):
    code,proof=inspect(elf,relocations)
    require(code==inspect(probe)[0],'prelink vs image mismatch')
    require(sha(stock[0xe54:0x1b98])==ORIGINAL and expected[0xe54:0x1b98]==stock[0xe54:0x1b98],'stock staging bytes or unclassified edits')
    require(all(stock.find(struct.pack('<I',a))<0 for a in (LMA,VMA)),'unclassified low pointer')
    require(sha(stock[0xe54:0xfd8])==PREFIX,'wrong original power prefix')
    wake.verify_image(elf,probe,stock,rebuilt,expected)
    proof['initial_data']=initial.verify(elf,probe,stock,rebuilt)
    expected[0xfd8:0x1b98]=code.ljust(3008,b'\0')
    require(rebuilt[0xe54:0x1b98]==expected[0xe54:0x1b98],'staging copy mismatch')
    check_payload(rebuilt,int(proof['pre_shutdown_audio'],16))
    main=Image(rebuilt,0x2000000,0x2000000,0x2000000+len(rebuilt),opcodes)
    require(stock[0x8746:0x874e]==rebuilt[0x8746:0x874e],'stock handoff CALL changed')
    for at in (0x2008746,int(proof['caller'],16)):
        x=main.decode(at)
        require(x.relative and x.base=='call'and x.target==VMA and x.delayed==(at==0x2008746),'handoff target')
    proof['staged_sha256']=sha(rebuilt[0xe54:0x1b98])
    return proof
def split_probe(binary,code):
    full=initial.split(binary.read_bytes(),binary.with_suffix('.elf'))
    prefix,_=wake.inspect(binary.with_suffix('.elf'))
    require(full.startswith(prefix),'wake ELF vs probe bytes')
    full=full[len(prefix):]
    split=0x2001b9c-LMA
    require(len(full)>split>SIZE and full[:SIZE]==code and not any(full[SIZE:split]),'unexpected prelink gap')
    binary.write_bytes(full[split:])
def audit_stack(spec,root,folder,built,body,opcodes,targets):
    from c_type_introspection import parse_one
    from audit_c_stack import own_frame
    require(active(spec) and targets[NAME]==VMA,'stack entry')
    folder.mkdir(parents=True,exist_ok=True)
    decl=parse_one(root/PROFILE['source'],folder,False)
    row,=[r for r in decl['declarations']if r['name']==NAME and r['definition']]
    require(row['signature']=={'return':'void','parameters':['unsigned int'],'variadic':False,'unspecified_parameters':False}
          and 'NakedAttr'not in row['attributes'] and not row['noreturn'],'ABI')
    check_payload(body,targets[AUDIO])
    code,proof=inspect(built/'system-C.elf')
    require(code==inspect(built/'C/C-probe.elf')[0]==body[0xfd8:0xfd8+SIZE],'stack ELF/image mismatch')
    mem=Image(code,VMA,VMA,VMA+SIZE,opcodes)
    rows={}
    for n,a,z,frame in REGIONS:
        info=own_frame(mem,a,z)
        require(info['machine_own_frame_max_bytes']==frame and info['balanced_exit_paths']==1,'unexpected frame for '+n)
        rows[n]=info
    require(mem.decode(0x1f32).base=='slp' and mem.decode(0x17dc).word==0x604,'suspend/return transfer')
    result=rows.pop(NAME)
    result.update(fixed_IRAM=proof,private_C_helpers=rows,root_frame_bytes=28,SLP_SP='0x3f1c',
                  maximum_wake_IRQ_frame=72,lowest_SP_with_wake_IRQ='0x3ed4',staged_boot_entry_SP='0x3f5c',
                  boot_media_code_audited=False,stage_end='0x2144',typed_initial_state_bytes=20,unassigned_IRQ_bytes_from_C=14,wake_CPU_entries=7)
    return result
