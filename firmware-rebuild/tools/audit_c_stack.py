"""Audit compiled C own frames; never claim a transitive system stack bound.

The pinned C33 compiler's .su omits pushn saves. Inspect real instructions and
all local control-flow paths, including delay slots, to account for them.
Calls are assumed ABI-balanced. Their return PC, callees, interrupts, recursion
and assembly/native frames still require a separate whole-system analysis.
"""
from pathlib import Path
import argparse,gzip,json,re,subprocess
from link_c_module import ROOT,config,CPU_body_provider,CPU_ONLY_KINDS
from c33_assembly import sha
from native_flow import Image,encoded_branch

def cpu_boundary(memory,entry,end,kind,body,targets=None,*,call_encoding='linked_C'):
    """Exact CPU-only veneers. Reject extra logic, branches, calls or bytes.

    Opcodes below describe register/PSR ABI instructions for verification;
    they are not firmware payloads. Business algorithms have separate C bodies;
    three whitelisted architectural leaves have no business body.
    """
    templates={
        'usb_halt3':[(0x80,()),(0x80,()),(0x80,()),(0x640,())],
        'usb_ie_set':[(0x200,()),(0xa400,()),(0x7500,()),(0xa000,()),(0x240,()),(0x640,())],
        'usb_ie_clear':[(0x200,()),(0xa400,()),(0x72f0,()),(0xa000,()),(0x240,()),(0x640,())],
        'integer_divmod_signed_registers':[(0x20e,()),(0x8404,()),(0xa408,()),(0xa419,()),'body_call',
            (0x5004,()),(0xa042,()),(0x5014,()),(0xa043,()),(0x5024,()),(0x5cd4,()),(0xa040,()),
            (0x5034,()),(0x5c84,()),(0x6c04,()),(0x5cc4,()),(0x8004,()),(0x24e,()),(0x640,())],
        'integer_divmod_unsigned_registers':[(0x20e,()),(0x8404,()),(0xa408,()),(0xa419,()),'body_call',
            (0x5004,()),(0xa042,()),(0x5014,()),(0xa043,()),(0x5024,()),(0xa040,()),
            (0x5034,()),(0x5c84,()),(0x6c04,()),(0x5cc4,()),(0x8004,()),(0x24e,()),(0x640,())],
        'soft_register_frame':[(0x20e,()),(0x8403,()),(0xa406,()),(0x5c06,()),(0xa426,()),(0x5c16,()),
            (0xa436,()),(0x5c26,()),(0xa416,()),'body_call',(0x5004,()),(0xa040,()),
            (0x5014,()),(0xa042,()),(0x5024,()),(0xa043,()),(0x8003,()),(0x24e,()),(0x640,())],
        'queue_psr':[(0x30f4,(4492,7672)),(0xa405,()),(0x3c45,(68,)),(0x72f5,(1023,)),
            (0xa050,()),'body_call',(0x30f5,(4492,7672)),(0x3055,(68,)),(0xa050,()),(0x640,())],
        'service_reti':[(0xa404,()),(0x8401,()),(0x5c04,()),(0x73f4,(3,)),(0x7404,(28,)),
            (0xa040,()),'body_call',(0x4c0,())],
        'service_reti_arg5':[(0xa404,()),(0x8401,()),(0x5c04,()),(0x73f4,(3,)),(0x7404,(28,)),
            (0xa040,()),(0x5024,()),(0x8401,()),(0x5c04,()),'body_call',(0x8001,()),(0x4c0,())],
        'cpu_lock':['body_call',(0x6804,()),{'base':'jrne','local':6},(0xa405,()),(0x72f5,()),(0xa050,()),(0x640,())],
        'cpu_unlock':['body_call',(0x6804,()),{'base':'jrne','local':6},(0xa405,()),(0x7505,()),(0xa050,()),(0x640,())],
        'schedule_entry':[(0x8401,()),(0xa404,()),(0x5c04,()),'body_call',(0x6804,()),
            {'base':'jreq','local':7},(0x4c0,()),(0x203,()),(0x8401,()),
            {'base':'jp','symbol':'native_ros_schedule_save_context'}],
        'schedule_save':[(0xa416,()),'body_call',{'base':'jp','symbol':'native_ros_schedule_select'}],
        'system_start':[(0xa416,()),'body_call',{'base':'call','symbol':'native_ros_schedule_select'},(0x640,())],
        'schedule_restore':['body_call',(0x6804,()),{'base':'jrne','local':6},(0x6d00,()),(0xa000,()),
            {'base':'jp','local':5},(0x2e49,()),(0x73e9,()),(0x3098,(16,)),(0xa081,()),(0x7014,()),
            {'base':'jreq','local':17},(0x241,()),(0xa012,()),(0xa003,()),(0x24f,()),(0x4c0,()),
            (0x5004,()),(0x8001,()),(0x243,()),(0x4c0,())],
        'irq_entry':[(0x200,()),(0xa400,()),(0x73f0,(3,)),(0x7500,(28,)),(0xa000,()),(0x240,()),(0x8001,()),
            'body_call',{'base':'jp','symbol':'native_ros_irq_finish'}],
        'clock_psr':[(0x205,()),(0xa400,()),(0x200,()),(0x73f0,(3,)),(0x7500,(28,)),(0xa000,()),
            'body_call',(0x240,()),(0xa000,()),(0x245,()),(0x640,())],
        'irq_enter':[(0x201,()),(0xa411,()),(0x6cc0,(70,1656)),(0x3000,()),(0xa001,()),(0x20e,()),(0x2e12,()),
            (0x3020,()),(0x5c00,()),(0x3021,(4,)),(0x5c11,()),(0xa430,()),(0xa421,()),(0x201,()),
            (0x6cc0,(70,1656)),(0xa411,()),(0x3c01,()),(0xa403,()),(0x2e35,()),(0x72f5,()),(0xa050,()),
            'body_call',(0x2e35,()),(0x3013,(20,)),(0x3016,()),(0xa063,()),(0x3016,(4,)),(0xa062,()),
            (0x3016,(32,)),(0x3017,(36,)),(0x3018,(40,)),(0x3019,(44,)),(0x301a,(48,)),(0x301b,(52,)),
            (0x301c,(56,)),(0x301d,(60,)),(0x301e,(64,)),(0xa021,()),(0x8002,()),(0x7305,()),(0xa050,()),
            (0x3015,(28,)),(0x640,())],
        'irq_finish':[(0x6824,()),{'base':'jrugt','local':35},(0x8401,()),(0x5c04,()),(0xa41d,()),
            (0x6cc0,(70,1656)),(0x3001,()),(0xa011,()),(0x6041,(1,)),(0x3c01,()),
            (0x241,()),(0xa012,()),(0xa003,()),(0x24c,()),(0xa41e,()),(0xa0d1,()),(0x500d,()),(0x8001,()),
            (0x681d,()),{'base':'jreq','local':25},(0x682d,()),{'base':'jreq','local':32},
            (0x31ed,()),(0x30ee,()),(0x4c0,()),(0x31ed,()),(0x30ee,()),(0x20f,()),(0xa421,()),(0xa430,()),(0x201,()),
            {'base':'jp','symbol':'native_ros_schedule_save_context'},(0x31ed,()),(0x30ee,()),
            {'base':'jp','symbol':'native_ros_schedule_select'},(0x2e40,()),(0x6c02,(70,1656)),(0x2e53,()),(0x3001,(8,)),
            (0x8402,()),(0x5c11,()),(0xa401,()),(0x5c01,()),(0x4c0,())]}
    usb_IRQ=[(0x20f,()),(0xa420,()),(0xa431,()),(0x201,()),'body_call',
        (0x241,()),(0xa013,()),(0xa002,()),(0x24f,()),(0x4c0,())]
    templates['usb_irq_register_frame']=usb_IRQ
    templates['gpio_adc_irq_register_frame']=usb_IRQ
    templates['usb_task_register_frame']=[(0x200,()),(0xa400,()),(0x7500,()),(0xa000,()),(0x240,())]+usb_IRQ
    if kind not in templates:raise ValueError('unknown CPU boundary')
    if kind in CPU_ONLY_KINDS and body is not None:raise ValueError('CPU-only leaf cannot have a dummy C body')
    if kind in ('usb_irq_register_frame','usb_task_register_frame','gpio_adc_irq_register_frame')and end-entry!=(24 if kind!='usb_task_register_frame'else 34):
        raise ValueError('USB CPU frame must have its exact 24/34 byte extent')
    register_frames={'integer_divmod_signed_registers':(42,76,0x1c0f),
        'integer_divmod_unsigned_registers':(40,76,0x1c0e),'soft_register_frame':(42,72,0x1c0a)}
    frame=register_frames.get(kind)
    if frame and (end-entry!=frame[0]or body!=end):
        raise ValueError('register CPU shim must have exact size and adjacent declared C body')
    at=entry;rows=[];decoded=[]
    while at<end:
        ins=memory.decode(at);decoded.append(ins);at=ins.end
    if at!=end or len(decoded)!=len(templates[kind]):raise ValueError('extra/truncated instructions in CPU boundary')
    at=entry
    for expected in templates[kind]:
        if at>=end:raise ValueError('truncated CPU boundary')
        ins=memory.decode(at)
        if expected=='body_call':
            if ins.base!='call' or ins.delayed or not ins.relative or ins.target!=body:
                raise ValueError('CPU boundary must call its declared C body exactly once')
            if kind in ('usb_irq_register_frame','usb_task_register_frame','gpio_adc_irq_register_frame'):
                delta=body-ins.pc
                if call_encoding=='native':canonical=encoded_branch(ins.word,(0,0),ins.pc,body)
                elif call_encoding=='linked_C':canonical=[0xc000|((delta>>19)&8191),0xc000|((delta>>9)&8191),0x1c00|((delta>>1)&255)]
                else:raise ValueError('unknown USB CPU CALL encoding policy')
                if len(ins.ext)!=2 or [0xc000|e for e in ins.ext]+[ins.word]!=canonical:
                    raise ValueError('USB CPU CALL must have the exact canonical two-EXT encoding')
            if frame and (ins.word!=frame[2]or ins.ext!=(0,0)):
                raise ValueError('register frame C-body CALL opcode/EXT differs from pinned template')
        elif isinstance(expected,dict):
            target=decoded[expected['local']].address if 'local'in expected else(targets or{}).get(expected['symbol'])
            if not ins.relative or ins.base!=expected['base']or ins.delayed or ins.target!=target:
                raise ValueError('CPU frame transfer must target its declared local/shared entry')
        elif (ins.word,ins.ext)!=expected:raise ValueError('non-CPU instruction or ABI change in boundary: '+ins.text)
        rows.append({'address':hex(at),'instruction':ins.text,'EXT':list(ins.ext)})
        at=ins.end
    if at!=end:raise ValueError('extra bytes in CPU boundary')
    report={'kind':kind,'CPU_assembly_bytes':end-entry,'C_body':hex(body)if body is not None else None,'instructions':rows,
        'exact_CPU_instruction_template_verified':True,'business_logic_in_boundary':False,
        'machine_own_frame_max_bytes':frame[1]if frame else {'usb_ie_set':4,'usb_ie_clear':4,'usb_irq_register_frame':72,'gpio_adc_irq_register_frame':72,'usb_task_register_frame':72,'irq_finish':72,'irq_enter':68,'clock_psr':28,'schedule_entry':24,'service_reti':4,'service_reti_arg5':8,'irq_entry':4}.get(kind,0),
        'balanced_exit_paths':4 if kind=='irq_finish'else 1,'stack_operations':[],
        'RETI_restores_saved_PSR_and_caller_PC':kind in ('usb_irq_register_frame','usb_task_register_frame','gpio_adc_irq_register_frame','service_reti','service_reti_arg5','schedule_entry','schedule_restore','irq_finish')}
    if kind in CPU_ONLY_KINDS:
        report['CPU_assembly_only_no_C_body']=True
        report['context_frame_contract']={'normal_RET':True,'no_C_body_or_call':True,
            'all_other_architectural_registers_preserved':True,
            'R0_saved_and_restored':kind!='usb_halt3',
            'PSR_IE_after':1 if kind=='usb_ie_set'else 0 if kind=='usb_ie_clear'else'unchanged',
            'HALT_count':3 if kind=='usb_halt3'else 0,
            'HALT_completion_requires_three_actual_wake_events':kind=='usb_halt3'}
    if kind in ('usb_irq_register_frame','usb_task_register_frame','gpio_adc_irq_register_frame'):
        report['context_frame_contract']={'saved_R0_through_R15_ALR_AHR_bytes':72,'hardware_PSR_PC_frame_bytes':8,
            'C_call_return_PC_bytes':4,'ordinary_C_body_provider_not_duplicate_section':True,
            'all_architectural_registers_restored_by_IRQ_frame':True,
            'IE_set_before_save':kind=='usb_task_register_frame',
            'restore_tail_unreachable_when_task_body_never_returns':kind=='usb_task_register_frame'}
    if kind in ('integer_divmod_signed_registers','integer_divmod_unsigned_registers'):
        report['context_frame_contract']={'special_integer_register_ABI':True,'normal_R4_R5_return_pair':False,
            'normal_RET_with_factory_all_21_register_outputs':True,'saved_R0_through_R14_bytes':60,
            'result_state_bytes':16,'wrapper_own_frame_bytes':76,'C_call_return_PC_bytes':4,
            'C_body_arg4_output_pointer':'R9=wrapper_SP=body_entry_SP+4',
            'signed_R9_is_final_PSR':kind=='integer_divmod_signed_registers',
            'unsigned_R9_preserved':kind=='integer_divmod_unsigned_registers',
            'R5_preserved_R8_zero':True,'ALR_quotient_AHR_remainder':True,
            'PSR_policy_is_separate_C_body_output':True,'callee_inactive_scratch_not_API_memory_output':True}
    if kind=='soft_register_frame':
        report['context_frame_contract']={'normal_RET':True,'captured_PSR_ALR_AHR_R0_through_R14_bytes':72,
            'body_entry_SP':'S-76','C_body_R6':'S-72 = body_SP+4','CALL_return_PC_bytes':4,
            'R15_fixed_zero_C_ABI':True,'architectural_outputs_modified_by_C_body':True,
            'dead_callee_stack_is_private_C_scratch':True}
    if kind=='service_reti_arg5':
        report['context_frame_contract']={'fifth_argument_forwarded_from_original_caller_SP_plus_4':True,
            'PSR_and_argument_copy_bytes':8,'C_call_return_PC_bytes':4,'caller_stack_argument_not_popped':True}
    if kind in ('cpu_lock','cpu_unlock'):
        report['context_frame_contract']={'normal_RET':True,'IE_change_only_on_C_success':True,
            'C_body_controls_status_validation_and_pending_dispatch':True,'C_call_return_PC_bytes':4,
            'condition_codes_are_caller_saved':True,'changes_IE_to':0 if kind=='cpu_lock'else 1}
    if kind.startswith('schedule_'):
        report['context_frame_contract']={'normal_restore_consumes_bytes':28,'IRQ_restore_consumes_bytes':80,
            'normal_entry_creates_bytes_above_caller_PC':24,'scheduler_may_change_SP':kind=='schedule_restore',
            'includes_nonreturning_idle_loop':kind=='schedule_restore','C_body_call_scratch_not_a_native_context_frame':True}
    if kind in ('irq_entry','irq_finish'):
        report['context_frame_contract']={'saved_IRQ_stack_bytes':68,'PSR_PC_frame_bytes':8,
            'entry_discards_CALL_PC_bytes':4,'reschedule_frame_bytes':80,'private_action_scratch_bytes':4,
            'callback_entered_by_RETI':True,'callback_does_not_return_as_normal_C_call':True}
    if kind=='irq_enter':
        report['context_frame_contract']={'task_stack_scratch_bytes':8,'IRQ_bank_saved_context_bytes':68,
            'C_call_uses_IRQ_bank_with_IE_disabled':True,'restores_all_special_live_register_outputs':True,
            'clears_factory_C_Z_V_N':True,'IRQ_bank_call_return_PC_bytes':4}
    if kind=='clock_psr':
        report['context_frame_contract']={'R0_through_R5_and_PSR_restored':True,'native_frame_bytes':28,
            'C_call_return_PC_bytes':4,'C_callee_frame_audited_separately':True}
    if kind=='system_start':
        report['context_frame_contract']={'IRQ_stack_top_is_entry_SP_before_C_call':True,
            'C_call_return_PC_bytes':4,'shared_select_CALL_return_PC_bytes':4,
            'shared_select_CALL_stack_shape_preserved':True,'select_may_transfer_to_context_or_idle':True,
            'C_body_clears_status_low_two_bits':True}
    return report

def _closed_arithmetic_body_policy(memory,entry,end,kind):
    """C arithmetic cannot escape its section or fall back to native/DIV."""
    flow=memory.trace(entry)
    if flow['calls']or flow['unresolved']or flow['external_transfers']:
        raise ValueError(kind+' C body must have no outgoing calls/transfers')
    if any(not entry<=at<end for at in flow['instructions']):
        raise ValueError(kind+' C body CFG escaped its declared section')
    at=entry
    while at<end:
        ins=memory.decode(at)
        if ins.end>end or ins.base in ('call','div0s','div0u','div1','div2s','div3s'):
            raise ValueError(kind+' C body has call/hardware DIV or truncated code')
        at=ins.end
    if at!=end:raise ValueError(kind+' C body extent mismatch')
    return {'C_body_closed_no_outgoing_calls':True,'hardware_DIV_not_used':True}

def integer_body_policy(memory,entry,end):
    return _closed_arithmetic_body_policy(memory,entry,end,'integer')

def soft_body_policy(memory,entry,end):
    return _closed_arithmetic_body_policy(memory,entry,end,'soft')

def own_frame(memory,entry,end,*,noreturn_targets=(),allow_closed_loops=False):
    pending=[(entry,0)];seen=set();maximum=0;exits=0;operations={};terminals=[];revisits=set()
    def apply(ins,depth):
        before=depth
        if ins.base in ('pushn','popn'):
            depth+=(1 if ins.base=='pushn'else -1)*4*((ins.word&15)+1)
        elif re.match(r'(?:sub|add) %sp, ',ins.text):
            if ins.ext:raise ValueError('extended SP adjustment needs audit')
            depth+=(1 if ins.base=='sub'else -1)*4*(ins.word&1023)
        elif re.search(r'(?:%sp,|\[%sp\]\+)',ins.text)and ins.base not in ('cmp',):
            raise ValueError('unclassified SP write: '+ins.text)
        if depth<0:raise ValueError('frame popped below caller')
        if before!=depth:operations[ins.address]={'address':hex(ins.address),'instruction':ins.text,'delta_bytes':depth-before}
        return depth
    while pending:
        at,depth=pending.pop()
        if (at,depth)in seen:revisits.add((at,depth));continue
        if len(seen)>20000:raise ValueError('stack path budget exceeded')
        seen.add((at,depth))
        if not entry<=at<end:raise ValueError('fallthrough leaves function section')
        ins=memory.decode(at);depth=apply(ins,depth);maximum=max(maximum,depth);following=ins.end
        if ins.delayed:
            slot=memory.decode(following);depth=apply(slot,depth);maximum=max(maximum,depth);following=slot.end
            if slot.relative or slot.base in ('call','jp','ret'):raise ValueError('control transfer in delay slot')
        if ins.base in ('ret','rets'):
            if allow_closed_loops:raise ValueError('declared nonreturning C function has a reachable RET')
            if depth:raise ValueError('return with unbalanced frame')
            exits+=1;continue
        if ins.relative and ins.base=='call'and ins.target in noreturn_targets:
            terminals.append({'address':hex(at),'kind':'CALL verified nonreturning C provider','target':hex(ins.target),'own_depth':depth});continue
        if ins.relative and ins.base!='call':
            target=ins.target
            if entry<=target<end:pending.append((target,depth))
            else:
                if allow_closed_loops:raise ValueError('nonreturning C function has an unproved external tail transfer')
                if depth:raise ValueError('tail transfer with unbalanced frame')
                exits+=1
            if ins.base!='jp':pending.append((following,depth))
        elif ins.base=='jp':
            table=memory.switch_table(ins)
            if table:
                for target in table['targets']:
                    if not entry<=target<end:raise ValueError('switch outside own section')
                    pending.append((target,depth))
            else:
                if allow_closed_loops:raise ValueError('nonreturning C function has an unproved indirect tail transfer')
                if depth:raise ValueError('indirect tail transfer with unbalanced frame')
                exits+=1
        else:pending.append((following,depth))
    if not exits and not terminals and not(allow_closed_loops and revisits):raise ValueError('no balanced function exit')
    result={'machine_own_frame_max_bytes':maximum,'balanced_exit_paths':exits,
        'stack_operations':sorted(operations.values(),key=lambda r:r['address'])}
    if terminals or allow_closed_loops:result.update(explicit_nonreturning_terminals=terminals,
        closed_nonreturning_loop_states=[{'address':hex(at),'own_depth':depth}for at,depth in sorted(revisits)]if allow_closed_loops else[],
        returning_ABI_for_nonreturning_paths_claimed=False)
    return result

def verified_noreturn_providers(spec,source_root,out):
    """Trust an explicit profile flag only with the actual C NoReturn attribute."""
    from c_type_introspection import parse_one
    folder=Path(out);folder.mkdir(parents=True,exist_ok=True);cache={};verified={}
    for f in spec['functions']:
        if not f.get('noreturn'):continue
        path=(Path(source_root)/f['source']).resolve()
        if path not in cache:cache[path]=parse_one(path,folder,False)
        definitions=[d for d in cache[path]['declarations']if d['name']==f['name']and d['definition']]
        if len(definitions)!=1 or not definitions[0]['noreturn']:
            raise ValueError('profile noreturn lacks the actual C definition attribute: '+f['name'])
        verified[f['name']]={'source_sha256':cache[path]['source_sha256'],'actual_C_NoReturn_attribute':True}
    return verified

def verified_USB_CPU_C_types(spec,source_root,out):
    from c_type_introspection import parse_one
    folder=Path(out);folder.mkdir(parents=True,exist_ok=True);cache={};providers={f['name']:f for f in spec['functions']};proof=[]
    expected={'return':'void','parameters':[],'variadic':False,'unspecified_parameters':False}
    def definition(name):
        path=(Path(source_root)/providers[name]['source']).resolve()
        if path not in cache:cache[path]=parse_one(path,folder,False)
        rows=[d for d in cache[path]['declarations']if d['name']==name and d['definition']]
        if len(rows)!=1 or rows[0]['signature']!=expected:raise ValueError('USB CPU bridge/body must have actual void(void) type: '+name)
        return rows[0]
    for f in spec['functions']:
        boundary=f.get('cpu_boundary',{})
        if 'body_provider'not in boundary:continue
        body=CPU_body_provider(f,spec['functions']);frame=definition(f['name']);definition(body)
        if 'NakedAttr'not in frame['attributes']:raise ValueError('USB CPU bridge must be an explicitly naked CPU frame')
        proof.append({'entry':f['name'],'ordinary_C_body_provider':body,'actual_C_signature':expected,'actual_frame_Naked_attribute':True})
    return proof

def verified_CPU_only_C_types(spec,source_root,out):
    from c_type_introspection import parse_one
    folder=Path(out);folder.mkdir(parents=True,exist_ok=True);cache={};proof=[]
    for f in spec['functions']:
        kind=f.get('cpu_boundary',{}).get('kind')
        if kind not in CPU_ONLY_KINDS:continue
        assert CPU_body_provider(f,spec['functions'])is None
        source=(Path(source_root)/f['source']).resolve()
        if source not in cache:cache[source]=parse_one(source,folder,False)
        rows=[d for d in cache[source]['declarations']if d['name']==f['name']and d['definition']]
        expected={'return':'void','parameters':['unsigned int']if kind=='usb_halt3'else[],
            'variadic':False,'unspecified_parameters':False}
        if len(rows)!=1 or rows[0]['signature']!=expected or 'NakedAttr'not in rows[0]['attributes']or rows[0]['noreturn']:
            raise ValueError('CPU-only leaf requires its exact potentially-returning Naked C type: '+f['name'])
        proof.append({'entry':f['name'],'kind':kind,'actual_C_signature':expected,'actual_C_Naked_attribute':True,
            'actual_C_noreturn':False,'no_C_body':True,'source_sha256':cache[source]['source_sha256']})
    return proof


def build(out):
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
    built=ROOT/'firmware-rebuild/build/system-linked';receipt=json.loads((built/'system-C-build-validation.json').read_text())
    profile=ROOT/'firmware-rebuild/profiles/system-c-recovery-9288s.json';spec=json.loads(profile.read_text())
    assert sha(built/'kernel-system-C.bin')==receipt['output_sha256']and sha(profile)==receipt['C_profile_sha256']
    for name,digest in receipt['C_headers_sha256'].items():assert sha(ROOT/'firmware-rebuild/src'/name)==digest
    for name,digest in receipt.get('C_data_sources_sha256',{}).items():assert sha(ROOT/'firmware-rebuild/src'/name)==digest
    usage={};object_proofs={}
    for filename in sorted({f['source']for f in spec['functions']}):
        source=ROOT/'firmware-rebuild/src'/filename;assert sha(source)==receipt['C_sources_sha256'][filename]
        obj=out/(source.stem+'.o')
        subprocess.run([str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin',
            '-fno-stack-protector','-fstack-usage','-I',str(source.parent),'-c',str(source),'-o',str(obj)],check=True)
        assert obj.read_bytes()==(built/'C'/obj.name).read_bytes(),'stack-report compilation changed object: '+filename
        object_proofs[filename]=sha(obj)
        for line in obj.with_suffix('.su').read_text().splitlines():
            location,count,kind=line.split('\t');name=location.rsplit(':',1)[1]
            usage[name]={'compiler_reported_local_bytes':int(count),'compiler_kind':kind}
    text=subprocess.check_output([str(config.TOOLCHAIN/'llvm-readelf.exe'),'--sections','--wide',str(built/'C/C-probe.elf')],text=True)
    sections={}
    for line in text.splitlines():
        match=re.match(r'\s*\[\s*\d+\]\s+(\S+)\s+PROGBITS\s+([0-9a-fA-F]+)\s+\S+\s+([0-9a-fA-F]+)',line)
        if match:sections[match[1]]=(int(match[2],16),int(match[3],16))
    with gzip.open(built/'native/opcode-map.json.gz','rt')as stream:op=json.load(stream)['entries']
    targets={n:int(a,16)for n,a in json.loads((built/'kernel-system-C.json').read_text())['symbols'].items()}
    noreturn=verified_noreturn_providers(spec,ROOT/'firmware-rebuild/src',out/'noreturn-C-types')
    USB_types=verified_USB_CPU_C_types(spec,ROOT/'firmware-rebuild/src',out/'USB-CPU-C-types')
    CPU_only_types=verified_CPU_only_C_types(spec,ROOT/'firmware-rebuild/src',out/'CPU-only-C-types')
    noreturn_targets={targets[name]for name in noreturn}
    body=(built/'kernel-system-C.bin').read_bytes()[64:]
    memory=Image(body,0x2000000,0x2396000,0x2000000+len(body),op);rows=[]
    for f in spec['functions']:
        name=f['name'];entry,size=sections['.c_'+name]
        row={'name':name,'source':f['source'],'address':hex(entry),'code_section_bytes':size,**usage[name]}
        if f.get('cpu_boundary'):
            boundary=f['cpu_boundary'];body_name=CPU_body_provider(f,spec['functions'])
            if body_name is None:row.update(cpu_boundary(memory,entry,entry+size,boundary['kind'],None,targets))
            else:
                body,body_size=sections['.c_'+body_name if 'body_provider'in boundary else boundary['body_section']]
                if boundary['kind']=='usb_task_register_frame'and body_name not in noreturn:raise ValueError('USB task CPU frame body must be verified nonreturning C')
                row.update(cpu_boundary(memory,entry,entry+size,boundary['kind'],body,targets))
                row['compiled_C_body']={'name':body_name,'address':hex(body),'code_section_bytes':body_size,
                    **usage[body_name],**own_frame(memory,body,body+body_size,noreturn_targets=noreturn_targets,allow_closed_loops=body_name in noreturn)}
                if boundary['kind']in ('integer_divmod_signed_registers','integer_divmod_unsigned_registers','soft_register_frame'):
                    policy=soft_body_policy if boundary['kind']=='soft_register_frame'else integer_body_policy
                    row['compiled_C_body'].update(policy(memory,body,body+body_size))
                    chain='soft'if boundary['kind']=='soft_register_frame'else'integer'
                    row['closed_'+chain+'_chain_max_additional_stack_bytes']=row['machine_own_frame_max_bytes']+4+row['compiled_C_body']['machine_own_frame_max_bytes']
                assert row['compiled_C_body']['compiler_kind']=='static' and body_size>2
                row['C_body_call_return_PC_bytes']=4
        else:row.update(own_frame(memory,entry,entry+size,noreturn_targets=noreturn_targets,allow_closed_loops=name in noreturn))
        assert row['compiler_kind']=='static'
        row['machine_frame_above_compiler_report_bytes']=row['machine_own_frame_max_bytes']-row['compiler_reported_local_bytes']
        rows.append(row)
    support=[]
    for f in spec.get('cpu_support',[]):
        entry,size=sections[f['section']]
        support.append({'name':f['name'],'source':f['source'],'address':hex(entry),'code_section_bytes':size,
            **usage[f['name']],**cpu_boundary(memory,entry,entry+size,f['kind'],None,targets)})
    report={'result':'PASS','kernel_sha256':receipt['output_sha256'],'profile_sha256':sha(profile),
        'clang_sha256':sha(config.TOOLCHAIN/'clang.exe'),'C_functions_audited':len(rows),
        'stack_report_objects_identical_to_linked_objects':True,'object_sha256':object_proofs,
        'entries_with_CPU_assembly_boundary':sum('CPU_assembly_bytes'in r for r in rows),
        'entries_with_necessary_CPU_assembly_only':sum(r.get('CPU_assembly_only_no_C_body',False)for r in rows),
        'CPU_support_audited':support,
        'explicit_C_noreturn_contracts':noreturn,
        'USB_CPU_frame_actual_C_type_contracts':USB_types,
        'necessary_CPU_only_actual_C_type_contracts':CPU_only_types,
        'CPU_assembly_boundary_bytes':sum(r.get('CPU_assembly_bytes',0)for r in rows+support),
        'functions':rows,'other_compiler_entries':{n:u for n,u in usage.items()if n not in {r['name']for r in rows}},
        'complete_system_stack_bound_proven':False,'scope':__doc__}
    (out/'C-own-stack-audit.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    return report
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,default=ROOT/'firmware-rebuild/build/c-stack-audit');a=p.parse_args()
    r=build(a.out);print(json.dumps({k:v for k,v in r.items()if k not in ['functions','object_sha256','other_compiler_entries','CPU_support_audited','scope']},indent=2))
if __name__=='__main__':main()
