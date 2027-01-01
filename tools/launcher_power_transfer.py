"""Prove the two caller-stack domains of the power path across the three compiler calls."""
import struct
from collections import Counter

GATE='native_launcher_backend_audio'
PREP='launcher_prepare_power'
STAGE='launcher_stage_power'
BODY=GATE+'_body'
COPY='native_launcher_power_Stage'
LOW='native_launcher_iram_EnterPower'
CALLS=((6,BODY),(22,COPY),(30,LOW))

def check(result,why):
    if not result:raise ValueError('power transfer: '+why)

def canonical(entry,destination,*,isolated=False):
    d=destination-entry-4
    check(not d%2,'odd CALL target')
    # C33 consumes EXT(0)[12:3] and EXT(1)[12:0]. The pinned linker
    # retains bits 22..24 of the displacement in EXT(0)'s unused bits.
    # For ROM these are sign bits. Only the separately placed full probe
    # travels a different number of 4 MiB pages to the same IRAM entry.
    check(destination==0x1584 or abs(d)<0x80000,'reinspect high-to-high range')
    if isolated:
        check(0x2700000<=entry<0x27e0000,'probe address')
        check(destination==0x1584 or 0x2700000<=destination<0x27e0000,'probe destination')
        spare=(d>>22)&7
    else:
        spare=7 if d<0 else 0
    return (0xc000|(((d>>22)&1023)<<3)|spare,0xc000|((d>>9)&8191),0x1c00|((d>>1)&255))

def verify_sequence(entry,decoded,targets):
    calls=[ins for ins in decoded if ins.base=='call']
    check(len(calls)==3,'call count')
    for ins,(k,name)in zip(calls,CALLS):
        check(ins.address==entry+k and ins.target==targets[name] and
              tuple(0xc000|v for v in ins.ext)+(ins.word,)==canonical(entry+k,targets[name]),'canonical '+name)

def verify_types(tree):
    decls=tree['declarations']
    check(not any(r['name']in (PREP,STAGE) for r in decls),'obsolete continuation')
    gate=[r for r in decls if r['name']==GATE and r['definition']]
    check(len(gate)==1,'missing or duplicate gate')
    d=gate[0]
    check(d['storage']=='external'and d['attributes']==['NoInlineAttr','SectionAttr','UsedAttr']
          and d['raw_type']=='void (unsigned int)'and d['contains_inline_assembly']and not d['noreturn'],'gate ABI')
    calls=[(r['callee'],r['visible_type'])for r in tree['function_references']if r['caller']==GATE]
    check(calls==[(BODY,'void (void)'),(COPY,'void (void)'),(LOW,'void (unsigned int)')],'call order or types')
    return calls

def inspect(blob,*,isolated=False):
    check(blob[:6]==b'\x7fELF\x01\x01','requires little endian ELF32')
    table=struct.unpack_from('<I',blob,32)[0]
    stride,n,strings=struct.unpack_from('<HHH',blob,46)
    check(stride==40 and 0<strings<n,'section table')
    sections=[struct.unpack_from('<10I',blob,table+i*stride)for i in range(n)]
    def string(idx,offset):
        s=sections[idx][4]+offset
        return blob[s:blob.index(b'\0',s)].decode()
    names=[string(strings,row[0])for row in sections]
    def section(name):
        check(names.count(name)==1,'missing or duplicate '+name)
        return names.index(name)
    idx=section('.c_'+GATE)
    _,typ,flags,entry,off,size,*_=sections[idx]
    check(typ==1 and flags&7==6 and size==42 and not entry%2,'section extent')
    body=section('.c_body_'+GATE);copy=section('.c_support');low=section('.c_'+LOW)
    symtab=section('.symtab');sym=sections[symtab]
    check(sym[1]==2 and sym[9]==16,'symbol table type')
    view=memoryview(blob)
    symbols={}
    for i,rec in enumerate(struct.iter_unpack('<IIIBBH',view[sym[4]:sym[4]+sym[5]])):
        offset,pc,length,kind,other,owner=rec
        if owner not in (idx,body,copy,low) or kind&15!=2:continue
        name=string(sym[6],offset)
        if owner!=idx and name not in (BODY,COPY,LOW):continue
        check(name not in symbols,'duplicate '+name)
        symbols[name]=(i,pc,length,kind,other,owner)
    # The final image exposes an additional zero-length reference name
    # for the stock address. It must coincide with the complete C entry.
    alias=symbols.pop('REF_native_loc_0200867c',None)
    if '.recovered_0000' in names:
        check(alias is not None and alias[1:]==(entry,0,18,0,idx),'stock reference alias')
    else:check(alias is None,'stock reference in probe')
    check(set(symbols)=={GATE,BODY,COPY,LOW},'unexpected or missing symbols')
    check(symbols[GATE][1:]==(entry,42,18,0,idx),'public gate')
    check(struct.unpack_from('<3H',blob,off)==(0x201,0x8402,0xa561),'R1 save and reason')
    check(struct.unpack_from('<5H',blob,off+12)==(0x6c04,0xa040,0xc0fe,0x6c04,0xa041),'PSR and SP')
    check(struct.unpack_from('<H',blob,off+28)==(0x2e16,),'reason handoff')
    check(struct.unpack_from('<3H',blob,off+36)==(0x8002,0x241,0x640),'IRAM epilogue')
    check(symbols[BODY][1:]==(sections[body][3],sections[body][5],18,0,body),'old stack body')
    check(symbols[LOW][1:]==(0x1584,608,18,0,low),'IRAM entry')
    s=symbols[COPY][1]
    check(symbols[COPY][2:]==(22,18,0,copy)and sections[copy][3]<=s<=sections[copy][3]+sections[copy][5]-22,'copy loop')
    for at,name in CALLS:
        check(struct.unpack_from('<3H',blob,off+at)==canonical(entry+at,symbols[name][1],isolated=isolated),'two-EXT CALL '+name)
    outgoing=[];incoming=[]
    private={i for i,(_,pc,z,info,other,owner) in enumerate(struct.iter_unpack('<IIIBBH',view[sym[4]:sym[4]+sym[5]])) if owner==idx and i!=symbols[GATE][0]}
    external={symbols[k][0]for k in (BODY,COPY,LOW)}
    for row in sections:
        if row[1]!=4:continue
        check(row[6]==symtab and row[9]==12,'relocation table')
        for at,info,addend in struct.iter_unpack('<IIi',view[row[4]:row[4]+row[5]]):
            reference=info>>8;kind=info&255
            check(reference not in private,'branch into the gate interior')
            if row[7]==idx:outgoing.append((at,reference,kind,addend))
            elif reference in external:raise ValueError('power transfer: external edge to power helper')
            if reference==symbols[GATE][0]:incoming.append((row[7],at,kind,addend))
    check(outgoing==[(entry+k+i*2,symbols[name][0],7+i,0)for k,name in CALLS for i in range(3)],'helper calls')
    callers=[(owner,at)for owner,at,kind,_ in incoming if kind==7]
    check(incoming==[(owner,at+2*i,7+i,0)for owner,at in callers for i in range(3)],'public caller triples')
    check(Counter(names[o]for o,_ in callers)==Counter({'.c_native_format_WindowProc':1,'.c_native_gui_event_WaitRawEvent':1,
            '.c_native_gui_event_backend_680B8':1,'.c_native_gui_ial_WaitEvent':2,
            '.c_native_gui_task':3,'.c_native_home_proc':1,
            '.c_native_input_ServiceCalibrationEvents':2,'.c_native_start_proc':1}),'public caller ownership')
    for owner,at in callers:
        sec=sections[owner]
        check(sec[3]<=at<=sec[3]+sec[5]-6 and struct.unpack_from('<3H',blob,sec[4]+at-sec[3])==canonical(at,entry,isolated=isolated),'public CALL')
    return dict(gate=hex(entry),prepare_call=hex(entry+6),stage_call=hex(entry+22),public_bytes=42,
                local_bytes=[],caller_count=len(callers),cpu_section_bytes=42,
                targets={k:hex(symbols[k][1]) for _,k in CALLS})
