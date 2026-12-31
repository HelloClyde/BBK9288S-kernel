"""Typed hardware-only timer, RTC and keyboard IRQ entry contracts."""
from pathlib import Path
import hashlib,re,subprocess
from native_flow import Image,encoded_branch
from c_type_introspection import parse_one
from link_c_module import config

PIN='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
ENTER='native_ros_ent_int'
LEAVE='native_ros_ret_int'
FLAG='native_ros_iset_flg'
WAKE='native_timer_KeyWakeIRQ'
TONE='native_timer_KeyToneIRQ'
CLOCK='native_timer_ClockIRQ'
TICK='native_timer_TickIRQ'
SCAN='native_timer_KeyScanIRQ'
MINUTE='native_rtc_MinuteIRQ'
TOUCH='native_input_TouchTimerIRQ'
COMMAND='native_gui_boot_TouchCommand'
READ='native_gui_boot_TouchRead'
FILTER='native_input_FilterTouchAxis'
BUS_CODE={COMMAND:(190,'381c083c93015dcedf3fd4ede512c7570b74283924e9999206f6997059d1c39f'),
          READ:(168,'6276437f2df6b4447e2f92a014c556b20de3bcf937f9bb33c9b8d68cbce56994')}
VECTORS={20:WAKE,30:TONE,38:CLOCK,42:TOUCH,50:TICK,53:SCAN,65:MINUTE,68:WAKE,69:WAKE}
PROVIDERS={COMMAND:0x2009f00,READ:0x2009fc6,FILTER:0x2009378,'native_gui_power_RequestKeyTone':0x2008332,
    'native_gui_font_Abs':0x2097580,'native_gui_event_AcknowledgeTouch':0x2009028,ENTER:0x2092c98,LEAVE:0x2094f34,FLAG:0x2094b30,'native_ros_sys_clk':0x20950ec,
    'native_gui_power_StopKeyTone':0x2008316,'native_gui_power_PlayKeyToneIfEnabled':0x200839c,
    'native_rtc_RestoreCounters':0x20048e8,'native_rtc_ArmNextMinute':0x20050de}
PAIR='irq_pair'
ALL='irq_all'
ROS='irq_ros'
TIMER='timer_interrupts.c'
KEY='key_scan_interrupts.c'
# Native start, exclusive end, instruction count, source, frame, native hash,
# compiled body size/hash with relocation bytes normalized, call offsets, body stack.
CAT={
 TOUCH:(0x200947a,0x2009d00,842,'touch_timer_irq.c',ROS,'5cb76226b16e302a24b11130877e61de365a1c1cf8e393c4a9138e9fd2f43ed6',
       666,'1ee2d8e4732e96b0010d48f927e78213975692fa49a37de8e5136807970f3134',
       {148:COMMAND,154:READ,212:COMMAND,218:READ,254:FILTER,278:FILTER,438:'native_gui_power_RequestKeyTone',
        456:'native_gui_font_Abs',478:'native_gui_font_Abs',568:FLAG,634:FLAG,642:'native_gui_event_AcknowledgeTouch'},36),
 WAKE:(0x2007fa4,0x2007fdc,22,KEY,PAIR,'af27afc94a2b2374bdd3a7d8dfbd44d15fca510ece1c46a016b353e04960a2ff',
       68,'3fa48aa4cef0ad9d64d79661749898f1724bee2031680b94e4085d6417f22529',{},0),
 TONE:(0x2008366,0x200839c,18,TIMER,ALL,'cde9871dd7baf94c7de6891f101b71af47058fa78443e6df4d93b703e56d0294',
       42,'88a4b6f5f69f4a19d71eebac5d6151c0fc307e627e2363ed70d6cccffa5fb945',{24:'native_gui_power_StopKeyTone'},8),
 CLOCK:(0x203f780,0x203f7a8,9,TIMER,ROS,'7efcdd6af0263a4a16c957246a7e7220305a2a9c7a15949181ed09f03082db6a',
       28,'d49fca8f194b2aca552595a55300151f63109981c81812d8ab3448e7c3f4c43b',{14:FLAG,20:'native_ros_sys_clk'},0),
 TICK:(0x205e87e,0x205e89a,8,TIMER,PAIR,'c1e0705169cb2831e3cd0243dafdd120d80e453e20b231d96cabd16a7c12060d',
       22,'a4643deae9a45e6113d1bf6052bd53f32303d599254da88515540fde2c74ea03',{},0),
 SCAN:(0x2008000,0x200824a,160,KEY,ROS,'9e52559da4f9238cb6c096ab3bdea41befade145854617aee3172438855b1de9',
       524,'5706a2704be5657fda9c523e958094a5496cc0ffd4275b655b4e697eb7bb777f',
       {166:FLAG,342:'native_gui_power_PlayKeyToneIfEnabled',352:FLAG,450:FLAG},20),
 MINUTE:(0x2004998,0x2004bcc,152,TIMER,ALL,'c64d59b0044c83d10b3c544830224b03c2f2bb9280e62f50e8d90ff1f0a5e1bf',
       404,'83faba7b5b3e0fd3a71cbf3bad55dd6c9851e3397723c22eec323dd80640396b',
       {236:'native_rtc_RestoreCounters',256:'native_rtc_ArmNextMinute'},12)}
AUDIO_TIMER='native_audio_PlaybackTimerIRQ'
AUDIO_DEVICE='native_audio_DeviceIRQ'
AUDIO_SHUTDOWN='native_audio_ShutdownStep'
PROVIDERS[AUDIO_SHUTDOWN]=0x208aa30
VECTORS=dict(sorted({**VECTORS,19:AUDIO_DEVICE,46:AUDIO_TIMER}.items()))
CAT.update({
 AUDIO_TIMER:(0x2089dd2,0x2089e2c,25,'audio_interrupts.c',ROS,'aacf526c2bebfbdcee7691d858e8ea91c5f0bb5940348412aa1a255714808ab4',
       78,'d4dd4feefc9379ae924e73e94dbc6dffadc0e3f177dff6d61f9695deb526b635',{24:AUDIO_SHUTDOWN,70:FLAG},4),
 AUDIO_DEVICE:(0x2089e2c,0x2089e4e,9,'audio_interrupts.c',ROS,'01bfce0faec3f535344cfbd046eb1a7e61896cc7df25ff4a2411103c730e5c38',
       22,'03c5e43fce65361ee2e54f8c8e8cad17d3fa1f71d5f61e534d3be0790693d339',{14:FLAG},0)})
KINDS={name:'timer_'+name.rsplit('_',1)[1] for name in CAT}
TEMPLATES={
 PAIR:[0x8402,0x5c0a,0x5c1b,'body',0x501b,0x500a,0x8002,0x04c0],
 ALL:[0x020e,0xa420,0xa431,0x0201,'body',0x0241,0xa002,0xa013,0x024e,0x04c0],
 ROS:[ENTER,'body',LEAVE,0x0640]}
def check(ok,why):
    if not ok:raise ValueError('timer IRQ '+why)
def sha(b):return hashlib.sha256(b).hexdigest()
def provider(n):
    a,b,_,src=CAT[n][:4]
    return dict(name=n,start=hex(a),end=hex(b),source=src,**{'return':'context_transfer'},
        cpu_boundary=dict(kind=KINDS[n],body=n+'_body',body_section='.c_body_'+n))
def selector(v):
    n=VECTORS[v]
    return dict(address=hex(0x2000000+4*v),provider=n,original_target=hex(CAT[n][0]),kind=KINDS[n])
def validate_slots(body,base,spec,memory):
    check(spec['source_sha256']==PIN and base==0x2000000,'factory identity')
    functions=spec['functions'];selected_names=set()
    for n,row in CAT.items():
        a,b,count,src,mode,digest,size,pin,calls,stack=row
        matches=[f for f in functions if f['name']==n or int(f['start'],0)<b and int(f['end'],0)>a]
        if not matches:continue
        check(matches==[provider(n)] and n not in spec['imports'],'provider '+n)
        check(memory is not None and memory.body==body and memory.base==base and sha(body[a-base:b-base])==digest,'factory bytes')
        t=memory.trace(a);ins=t['instructions']
        check(not t['unresolved'] and not t['external_transfers'] and len(ins)==count and
            min(ins)==a and max(i.end for i in ins.values())==b and sum(i.end-i.address for i in ins.values())==b-a,'native extent')
        dependencies=set(calls.values())|({ENTER,LEAVE} if mode==ROS else set())
        # The original touch IRQ inlines four bus sequences (44 groups
        # of ten NOPs). Reuse both C bus routines, pinned in validate_body.
        native_calls=dependencies-set(BUS_CODE) if n==TOUCH else dependencies
        check(set(t['calls'])=={PROVIDERS[k]for k in native_calls},'original call inventory')
        for k in dependencies:
            check([int(f['start'],0)for f in functions if f['name']==k]==[PROVIDERS[k]] and k not in spec['imports'],'missing C callee '+k)
        selected_names.add(n)
    expected=[selector(v)for v,n in VECTORS.items()if n in selected_names]
    check(sorted(spec.get('ROM_timer_interrupt_vector_slots',[]),key=lambda r:r['address'])==expected,'incorrect selectors or aliases')
    slots={}
    for r in expected:
        at=int(r['address'],16);n=r['provider']
        check(memory.read32(at)==CAT[n][0],'vector cell '+hex(at))
        slots[at]=dict(original_target=r['original_target'],table_kind=KINDS[n],interrupt_provider=n,
            body_provider=n+'_body',vector_number=(at-base)//4,hardware_role=n,native_entry_sha256=CAT[n][5],
            evidence='typed_timer_vectors.py CAT',catalog_sha256=sha(Path(__file__).read_bytes()),ordinary_CALL_ABI=False,timer_irq=True)
    return slots
def validate_types(slots,src,out,include_dirs=()):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);seen={};proof=[]
    for row in slots.values():
        n=row['interrupt_provider'];source=CAT[n][3]
        if source not in seen:seen[source]=parse_one((Path(src)/source).resolve(),out,False,include_dirs=include_dirs)
        ast=seen[source]
        sig=dict(parameters=[],unspecified_parameters=False,variadic=False,**{'return':'void'})
        ros=CAT[n][4]==ROS
        for symbol,frame in [(n,not ros),(n+'_body',False)]:
            ds=[d for d in ast['declarations']if d['name']==symbol and d['definition']]
            check(len(ds)==1 and ds[0]['signature']==sig and not ds[0]['noreturn'],'wrong type '+symbol)
            check('NakedAttr'not in ds[0]['attributes'] and ds[0]['contains_inline_assembly']==frame,'CPU boundary '+symbol)
            if frame:
                check(ds[0]['attributes']==['NoInlineAttr','SectionAttr','UsedAttr'],'IRQ transfer attributes '+symbol)
                edges=[(x['callee'],x['visible_type'])for x in ast['function_references']if x['caller']==symbol]
                check(edges==[(n+'_body','void (void)'),('__builtin_unreachable','void (void) __attribute__((noreturn))')],
                      'IRQ transfer must call only its own body before RETI')
            if ros and symbol==n:
                check(ds[0]['attributes']==['DisableTailCallsAttr','NoInlineAttr','SectionAttr','UsedAttr'],'IRQ C entry attributes '+n)
                chain=[(x['callee'],x['visible_type'])for x in ast['function_references']if x['caller']==n]
                check(chain==[(name,'void (void)')for name in (ENTER,n+'_body',LEAVE)],'IRQ C entry calls '+n)
        owners={n+'_body'}
        if n==TOUCH:owners.add('update_position')
        refs=[x['callee']for x in ast['function_references']if x['caller'] in owners]
        permitted={'physical_atomic_set','physical_atomic_clear','read_keys','start_timer','resume_wake'}
        if n==TOUCH:
            check(refs.count('update_position')==1,'missing touch position logic')
            permitted.add('update_position')
        if n in (TOUCH,SCAN,MINUTE):
            helper='countdown' if n==MINUTE else 'native_board_ResetInactivity'
            owner='update_position' if n==TOUCH else n+'_body'
            expected=3 if n==MINUTE else 2
            calls=[x['caller']for x in ast['function_references']if x['callee']==helper]
            check(calls==[owner]*expected,'timer helper call sites '+n)
            check(not any(x['caller']==helper for x in ast['function_references']),'timer helper calls '+n)
            permitted.add(helper)
        check(sorted(k for k in refs if k not in permitted)==sorted(CAT[n][8].values()),'unexpected body dependencies')
        proof.append(dict(interrupt_provider=n,body_provider=n+'_body',signature=sig,naked=False,C_ROS_entry=ros,C_IRQ_call=not ros,ordinary_CALL_ABI=False,
            vector_number=row['vector_number'],source_sha256=ast['source_sha256']))
    return proof
def call(i,target):
    # For a full-width CALL the CPU reads only bits 12..3 of EXT0.
    # Pinned LLD emits sign fill in bits 2..0. Check those bits too,
    # independently of the supplied instruction and decoded target.
    fill=7 if target<i.pc else 0
    high,mid,low=encoded_branch(0x1c00,(fill,0),i.pc,target)
    check(i.base=='call' and not i.delayed and i.target==target and
          i.word==low and i.ext==(high&8191,mid&8191),'bad CALL')
def frame(memory,entry,end,kind,body,targets):
    n=next(k for k in KINDS if KINDS[k]==kind)
    check(targets[n]==entry and end==body,'entry address '+n)
    mode=CAT[n][4];at=entry;items=[]
    for word in TEMPLATES[mode]:
        i=memory.decode(at)
        if isinstance(word,str):call(i,body if word=='body'else targets[word])
        else:check(i.word==word and not i.ext,'wrong frame word '+hex(at))
        items.append({'address':hex(at),'instruction':i.text,'EXT':list(i.ext)})
        at=i.end
    check(at==end,'frame end')
    extent={'C_ROS_entry_bytes':end-entry} if mode==ROS else {'CPU_assembly_bytes':end-entry-6,'C_IRQ_call_bytes':6}
    if mode==PAIR:
        check(end-entry==20 and len(items)==8 and n in (WAKE,TICK),'IRQ pair entry')
        extent.update(CPU_assembly_bytes=4,C_IRQ_pair_bytes=10)
    return dict(kind=kind,**extent,C_body=hex(body),instructions=items,
        machine_own_frame_max_bytes={PAIR:8,ALL:68,ROS:0}[mode],balanced_exit_paths=1,stack_operations=[],
        exact_CPU_instruction_template_verified=True,business_logic_in_boundary=False,
        RETI_restores_saved_PSR_and_caller_PC=mode!=ROS,ordinary_CALL_ABI=False,
        context_frame_contract=dict(hardware_PSR_PC_bytes=8,C_body_return_PC_bytes=4,
            saved_registers={PAIR:'R10 R11, byte-pinned leaf',ALL:'R0..R14 ALR AHR',ROS:'ent_int manages IRQ bank'}[mode],
            terminal_edge='CALL ret_int, RET unreachable' if mode==ROS else 'RETI'))
def validate_body(memory,body,size,kind,targets):
    n=next(k for k in KINDS if KINDS[k]==kind)
    expected,digest,calls,stack=CAT[n][6:]
    check(size==expected,'compiled body extent '+n)
    data=bytearray(memory.body[body-memory.base:body-memory.base+size])
    code_hash=sha(data)
    if n==TOUCH:
        for symbol,(length,expected_hash) in BUS_CODE.items():
            at=targets[symbol]-memory.base
            check(at>=0 and sha(memory.body[at:at+length])==expected_hash,'touch command/read NOP and IO windows')
    for offset,symbol in calls.items():
        call(memory.decode(body+offset),targets[symbol])
        data[offset:offset+6]=bytes.fromhex('00c000c0001c')
    check(sha(data)==digest,'compiled body pin '+n)
    return dict(actual_code_sha256=code_hash,expected_C_body_stack_bytes=stack,relocated_calls_checked=len(calls))
def validate_module(slots,directory,module,opcodes):
    directory=Path(directory);data=(directory/'C-probe.bin').read_bytes();base=int(module['address'],16)
    check(sha(data)==module['sha256'],'module hash')
    image=Image(data,base,base,base+len(data),opcodes)
    syms={n:int(v,16)for n,v in module['symbols'].items()}
    headers=subprocess.check_output([config.TOOLCHAIN/'llvm-readelf.exe','--sections','--wide',directory/'C-probe.elf'],text=True)
    sections={}
    for line in headers.splitlines():
        match=re.match(r'\s*\[\s*\d+\]\s+(\S+)\s+PROGBITS\s+([0-9a-fA-F]+)\s+\S+\s+([0-9a-fA-F]+)',line)
        if match:sections[match[1]]=(int(match[2],16),int(match[3],16))
    result=[]
    for row in slots.values():
        n=row['interrupt_provider'];kind=KINDS[n];entry=syms[n];body=int(module['C_bodies'][n+'_body'],16)
        check(image.inside(entry) and image.inside(body) and sections['.c_'+n]==(entry,body-entry)
            and sections['.c_body_'+n][0]==body,'wrong C module sections')
        result.append(dict(interrupt_provider=n,body_provider=n+'_body',vector_number=row['vector_number'],
            module_sha256=module['sha256'],**frame(image,entry,body,kind,body,syms),
            **validate_body(image,body,sections['.c_body_'+n][1],kind,syms)))
    return result
