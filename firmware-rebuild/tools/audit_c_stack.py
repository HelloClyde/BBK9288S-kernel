"""Audit compiled C own frames; never claim a transitive system stack bound.

The pinned C33 compiler's .su omits pushn saves. Inspect real instructions and
all local control-flow paths, including delay slots, to account for them.
Calls are assumed ABI-balanced. Their return PC, callees, interrupts, recursion
and assembly/native frames still require a separate whole-system analysis.
"""
from legacy_sources import flat_sources
from pathlib import Path
import argparse,gzip,json,re,subprocess
from link_c_module import ROOT,config,CPU_body_provider,CPU_ONLY_KINDS
from c33_assembly import sha
from native_flow import Image,encoded_branch

def cpu_boundary(memory,entry,end,kind,body,targets=None,*,call_encoding='linked_C'):
    """Exact CPU-only veneers. Reject extra logic, branches, calls or bytes.

    Opcodes below describe register/PSR ABI instructions for verification;
    they are not firmware payloads. Business algorithms have separate C bodies;
    five checked hardware leaves have no separately linked body.
    """
    if kind.startswith('fault_'):
        from typed_fault_vectors import frame as fault_frame
        return fault_frame(memory,entry,end,kind,body,targets)
    if kind=='uart_write_irq_handoff':
        from uart_write_audit import validate_frame
        return validate_frame(memory,entry,end,body,targets)
    templates={
        'usb_halt3':[(0x80,()),(0x80,()),(0x80,()),(0x640,())],
        'cold_reset':[(0x200,()),(0xa400,()),(0x72f0,()),(0xa000,()),(0x240,()),
                      (0x6c0f,(254,)),(0xa0f1,()),(0x6c0f,()),(0xa0f0,()),(0x6c0f,(0,0))],
        'usb_ie_set':[(0x200,()),(0xa400,()),(0x7500,()),(0xa000,()),(0x240,()),(0x640,())],
        'usb_ie_clear':[(0x200,()),(0xa400,()),(0x72f0,()),(0xa000,()),(0x240,()),(0x640,())],
        'integer_divmod_signed_registers':[(0x20e,()),(0x8404,()),(0xa408,()),(0xa419,()),'body_call',
            (0x5004,()),(0xa042,()),(0x5014,()),(0xa043,()),(0x5024,()),(0x5cd4,()),(0xa040,()),
            (0x5034,()),(0x5c84,()),(0x6c04,()),(0x5cc4,()),(0x8004,()),(0x24e,()),(0x640,())],
        'integer_divmod_unsigned_registers':[(0x20e,()),(0x8404,()),(0xa408,()),(0xa419,()),'body_call',
            (0x5004,()),(0xa042,()),(0x5014,()),(0xa043,()),(0x5024,()),(0xa040,()),
            (0x5034,()),(0x5c84,()),(0x6c04,()),(0x5cc4,()),(0x8004,()),(0x24e,()),(0x640,())],
        'display_full_register_frame':[(0x20e,()),(0xa400,()),(0x200,()),(0x6c00,()),(0xa000,()),'body_call',(0x240,()),(0xa000,()),(0x24e,()),(0x640,())],
        'text_layout_prior_output':[
            (0x8401,()),(0x8447,()),(0x5004,()),(0x8047,()),(0x5c04,()),'body_call',(0x8001,()),(0x640,())],
        'dict_layout_prior_output':[
            (0x8401,()),(0x8444,()),(0x5004,()),(0x8044,()),(0x5c04,()),'body_call',(0x8001,()),(0x640,())],
        'skin_image_implicit_arguments':[
            (0x8402,()),(0x8404,()),(0x5004,()),(0x4d05,()),(0x8004,()),
            (0x2e09,()),(0x5c15,()),(0x5c04,()),'body_call',(0x8002,()),(0x640,())],
        'dict_selection_saved_kind':[(0x2e19,())],
        'dict_related_saved_line':[(0x2e29,())],
        'dict_text_saved_kind':[(0x2e28,())],
        'glyph_implicit_gpr_arguments':[(0x2e08,()),(0x2e29,())],
        'soft_register_frame':[(0x20e,()),(0x8403,()),(0xa406,()),(0x5c06,()),(0xa426,()),(0x5c16,()),
            (0xa436,()),(0x5c26,()),(0xa416,()),'body_call',(0x5004,()),(0xa040,()),
            (0x5014,()),(0xa042,()),(0x5024,()),(0xa043,()),(0x8003,()),(0x24e,()),(0x640,())],
        'queue_psr':[(0x6f84,(70,1655)),(0x3044,()),(0xa405,()),(0x3c45,(68,)),
            (0x3255,(7,8175)),(0xa050,()),'body_call',(0x6f85,(70,1655)),(0x3055,()),
            (0x3055,(68,)),(0xa050,()),(0x640,())],
        'service_reti':[(0x8401,()),(0xa404,()),(0x5c04,()),(0x3244,(255,)),(0x3644,(1792,)),
            (0xa040,()),'body_call',(0x4c0,()),(0x8001,()),(0x640,())],
        'service_reti_arg5':[(0x8402,()),(0xa404,()),(0x5c14,()),(0x3244,(255,)),(0x3644,(1792,)),
            (0xa040,()),(0x5034,()),(0x5c04,()),'body_call',(0x8001,()),(0x4c0,()),(0x8002,()),(0x640,())],
        'cpu_lock':['body_call',(0x6804,()),{'base':'jrne','local':6},(0xa405,()),(0x72f5,()),(0xa050,()),(0x640,())],
        'cpu_unlock':['body_call',(0x6804,()),{'base':'jrne','local':6},(0xa405,()),(0x7505,()),(0xa050,()),(0x640,())],
        'schedule_entry':[(0x8401,()),(0xa404,()),(0x5c04,()),'body_call',(0x6804,()),
            {'base':'jreq','local':7},(0x4c0,()),(0x203,()),(0x8401,()),
            {'base':'jp','symbol':'native_ros_schedule_save_context'}],
        'schedule_save':[(0xa416,()),'body_call',{'base':'jp','symbol':'native_ros_schedule_select'}],
        'launcher_power_handoff':[
            (0x201,()),(0x8402,()),(0xa561,()),'body_call',
            (0x6c04,()),(0xa040,()),(0x6c04,(254,)),(0xa041,()),
            {'base':'call','symbol':'native_launcher_power_Stage'},(0x2e16,()),
            {'base':'call','symbol':'native_launcher_iram_EnterPower'},
            (0x8002,()),(0x241,()),(0x640,())],
        'dictionary_speech_frame':[
            (0xa414,()),(0x6c05,(252,)),(0xa051,()),(0x20f,()),
            (0xa430,()),(0xa421,()),(0x201,()),
            {'base':'call','symbol':'native_audio_SpeechReadFrame'},
            (0x6e0a,(69,7700)),(0x3ca4,()),(0x241,()),(0xa003,()),(0xa012,()),(0x24f,()),
            (0xa041,()),(0x3cf4,(4476,1356)),(0x640,())],
        'system_start':[(0xa416,()),'body_call',{'base':'call','symbol':'native_ros_schedule_select'},(0x640,())],
        'schedule_restore':['body_call',(0x6804,()),{'base':'jrne','local':6},(0x6d00,()),(0xa000,()),
            {'base':'jp','local':5},(0x2e49,()),(0x7014,()),(0x73e9,()),(0x3098,(16,)),(0x6804,()),
            {'base':'jrne','local':17},
            (0xa081,()),(0x5004,()),(0x8001,()),(0x243,()),(0x4c0,()),
            (0xa081,()),(0x241,()),(0xa012,()),(0xa003,()),(0x24f,()),(0x4c0,())],
        'irq_entry':[(0x200,()),(0xa400,()),(0x3200,(255,)),(0x3600,(1808,)),(0xa000,()),(0x240,()),(0x8001,()),
            'body_call',{'base':'jp','symbol':'native_ros_irq_finish'}],
        'clock_psr':[(0x205,()),(0xa400,()),(0x200,()),(0x3200,(255,)),(0x3600,(1808,)),(0xa000,()),
            'body_call',(0x240,()),(0xa000,()),(0x245,()),(0x640,())],
        'irq_enter':[(0x201,()),(0xa411,()),(0x6cc0,(70,1656)),(0x3000,()),(0xa001,()),(0x20e,()),(0x2e12,()),
            (0x3010,()),(0x5c00,()),(0x3011,(4,)),(0x5c11,()),(0xa430,()),(0xa421,()),(0x201,()),
            (0x6cc0,(70,1656)),(0xa411,()),(0x3c01,()),(0xa403,()),(0x2e35,()),(0x72f5,()),(0xa050,()),
            'body_call',(0x2e35,()),(0x3013,(20,)),(0x3016,()),(0xa063,()),(0x3016,(4,)),(0xa062,()),
            (0x3016,(32,)),(0x3017,(36,)),(0x3018,(40,)),(0x3019,(44,)),(0x301a,(48,)),(0x301b,(52,)),
            (0x301c,(56,)),(0x301d,(60,)),(0x301e,(64,)),(0xa021,()),(0x8002,()),(0x7305,()),(0xa050,()),
            (0x3015,(28,)),(0x640,())],
        'irq_finish':[(0x6824,()),{'base':'jrugt','local':25},(0x8401,()),(0x5c04,()),(0xa41d,()),
            (0x6cc6,(70,1656)),(0x3067,()),(0xa071,()),(0x2277,(68,)),(0x3c67,()),
            (0x241,()),(0xa012,()),(0xa003,()),(0x24c,()),(0xa41e,()),(0xa0d1,()),(0x500d,()),(0x8001,()),
            (0x681d,()),{'base':'jreq','local':34},(0x682d,()),{'base':'jrne','local':41},
            (0x30ed,()),(0x30ee,(4,)),{'base':'jp','symbol':'native_ros_schedule_select'},
            (0x2e40,()),(0x6c02,(70,1656)),(0x2e53,()),(0x3001,(8,)),
            (0x8402,()),(0x5c11,()),(0xa401,()),(0x5c01,()),(0x4c0,()),
            (0x30ed,()),(0x30ee,(4,)),(0x20f,()),(0xa421,()),(0xa430,()),(0x201,()),
            {'base':'jp','symbol':'native_ros_schedule_save_context'},(0x30ed,()),(0x30ee,(4,)),(0x4c0,())]}
    usb_IRQ=[(0x20f,()),(0xa420,()),(0xa431,()),(0x201,()),'body_call',
        (0x241,()),(0xa013,()),(0xa002,()),(0x24f,()),(0x4c0,())]
    templates['usb_irq_register_frame']=usb_IRQ
    templates['gpio_adc_irq_register_frame']=usb_IRQ
    templates['usb_task_register_frame']=[(0x200,()),(0xa400,()),(0x7500,()),(0xa000,()),(0x240,())]+usb_IRQ
    if kind in ('uart_error_reti','uart_receive_ros','uart_transmit_ros'):
        from typed_uart_vectors import frame as uart_frame
        return uart_frame(memory,entry,end,kind,body,targets)
    import typed_timer_vectors as timer
    if kind in timer.KINDS.values():
        return timer.frame(memory,entry,end,kind,body,targets)
    if kind=='service_reti':
        # The compiler materializes the zero result of these two C calls.
        constant_zero=entry in ((targets or {}).get('native_ros_get_tid'),(targets or {}).get('native_ros_get_tim'))
        if constant_zero:templates[kind].insert(7,(0x6c04,()))
        if body!=end or end-entry!=(30 if constant_zero else 28):
            raise ValueError('ROS C service body must immediately follow its exact wrapper')
    if kind not in templates:raise ValueError('unknown CPU boundary')
    if kind in CPU_ONLY_KINDS and body is not None:raise ValueError('CPU-only leaf cannot have a dummy C body')
    if kind in ('usb_irq_register_frame','usb_task_register_frame','gpio_adc_irq_register_frame')and end-entry!=(24 if kind!='usb_task_register_frame'else 34):
        raise ValueError('USB CPU frame must have its exact 24/34 byte extent')
    register_frames={'integer_divmod_signed_registers':(42,76,0x1c0f),
        'text_layout_prior_output':(20,288,0x1c03),
        'dict_layout_prior_output':(20,276,0x1c03),
        'skin_image_implicit_arguments':(26,24,0x1c03),
        'launcher_power_handoff':(42,16,0x1c10),
        'integer_divmod_unsigned_registers':(40,76,0x1c0e),'soft_register_frame':(42,72,0x1c0a)}
    frame=register_frames.get(kind)
    if frame and (end-entry!=frame[0]or body!=end):
        raise ValueError('register CPU shim must have exact size and adjacent declared C body')
    if kind=='display_full_register_frame'and(end-entry!=24 or body!=end):
        raise ValueError('display CPU context must be exact24B with adjacent full C leaf')
    if kind in ('dict_selection_saved_kind','dict_related_saved_line','dict_text_saved_kind')and(end-entry!=2 or body!=end):
        raise ValueError('selection GPR prefix must be two bytes with adjacent ordinary C body')
    if kind=='glyph_implicit_gpr_arguments'and(end-entry!=4 or body!=end):
        raise ValueError('glyph GPR prefix must be four bytes with adjacent ordinary C body')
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
                raise ValueError('CPU boundary must transfer to its declared C body exactly once')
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
        'machine_own_frame_max_bytes':frame[1]if frame else {'cold_reset':4,'display_full_register_frame':64,'usb_ie_set':4,'usb_ie_clear':4,'usb_irq_register_frame':72,'gpio_adc_irq_register_frame':72,'usb_task_register_frame':72,'irq_finish':72,'irq_enter':68,'clock_psr':28,'schedule_entry':24,'service_reti':4,'service_reti_arg5':8,'irq_entry':4}.get(kind,0),
        'balanced_exit_paths':4 if kind=='irq_finish'else 1,'stack_operations':[],
        'RETI_restores_saved_PSR_and_caller_PC':kind in ('usb_irq_register_frame','usb_task_register_frame','gpio_adc_irq_register_frame','service_reti','service_reti_arg5','schedule_entry','schedule_restore','irq_finish')}
    if kind=='cold_reset':
        if body!=end or end-entry!=26:raise ValueError('reset body must immediately follow exact CPU handoff')
        # Count the stack address with its EXT and the new status constant.
        mask,setup=(sum(decoded[i].end-decoded[i].address for i in indices)
                    for indices in ((0,2),(5,7)))
        if (mask,setup)!=(4,6) or [x.address-entry for x in decoded]!=[0,2,4,6,8,10,14,16,18,20]:
            raise ValueError('reset mask or stack handoff layout changed')
        report['CPU_assembly_bytes']=end-entry-mask-setup
        report['C_reset_mask_bytes']=mask
        report['C_reset_setup_bytes']=setup
        report['context_frame_contract']={'old_stack_R0_saved_by_compiler':True,
            'IE_clear_before_stack_replacement':True,'terminal_CPU_block_releases_R0':True,
            'adjacent_body_fallthrough_no_extra_return_PC':True}
        report.update(balanced_exit_paths=0,initial_sp=0x3f80,initial_psr=0,no_return_to_old_stack=True)
    if kind in CPU_ONLY_KINDS:
        halt=kind=='usb_halt3'
        report['CPU_assembly_only_no_C_body']=halt
        if halt:
            if end-entry!=8 or len(decoded)!=4:raise ValueError('triple HALT extent')
            report['CPU_assembly_bytes']=6
            report['C_halt_return_bytes']=2
        else:
            if end-entry!=12 or len(decoded)!=6:raise ValueError('IE leaf extent')
            # Exactly two PSR accesses are asm. The C compiler emits PUSHN R0,
            # the mask instruction, POPN R0 and RET. Keep the 4-byte own frame.
            report['CPU_assembly_bytes']=4
            report['C_IE_entry_bytes']=8
        report['context_frame_contract']={'normal_RET':True,'no_C_body_or_call':halt,
            'no_separate_C_body_or_call':True,'C_IE_update':not halt,
            'all_other_architectural_registers_preserved':True,
            'R0_saved_and_restored':kind!='usb_halt3',
            'PSR_IE_after':1 if kind=='usb_ie_set'else 0 if kind=='usb_ie_clear'else'unchanged',
            'HALT_count':3 if kind=='usb_halt3'else 0,
            'HALT_completion_requires_three_actual_wake_events':kind=='usb_halt3'}
    if kind in ('usb_irq_register_frame','usb_task_register_frame','gpio_adc_irq_register_frame'):
        if kind=='usb_task_register_frame':
            # PUSHN R0 and the IE bit operation are compiler instructions.
            # Both PSR transfers, explicit POPN and the task frame are CPU code.
            report.update(C_USB_task_mask_bytes=4,C_USB_task_call_bytes=6,CPU_assembly_bytes=24)
        if kind=='usb_irq_register_frame':
            report.update(C_USB_IRQ_call_bytes=6,CPU_assembly_bytes=18)
        report['context_frame_contract']={'saved_R0_through_R15_ALR_AHR_bytes':72,'hardware_PSR_PC_frame_bytes':8,
            'C_call_return_PC_bytes':4,'ordinary_C_body_provider_not_duplicate_section':True,
            'all_architectural_registers_restored_by_IRQ_frame':True,
            'IE_set_before_save':kind=='usb_task_register_frame',
            'restore_tail_unreachable_when_task_body_never_returns':kind=='usb_task_register_frame'}
    if kind=='display_full_register_frame':
        from typed_timer_vectors import call as exact_call
        if decoded[5].address!=entry+10 or decoded[5].pc!=entry+14:raise ValueError('display CALL placement')
        exact_call(decoded[5],body)
        # Count only the primary entry. The low compatibility alias is
        # checked independently, without adding a second profile row.
        report.update(C_display_entry_bytes=8,CPU_assembly_bytes=16)
    if kind=='gpio_adc_irq_register_frame':
        from typed_timer_vectors import call as exact_call
        if body!=end:raise ValueError('pen handler is no longer adjacent')
        exact_call(decoded[4],body)
        report.update(C_IRQ_call_bytes=6,CPU_assembly_bytes=18)
    if kind in ('integer_divmod_signed_registers','integer_divmod_unsigned_registers'):
        # The typed R9 pointer, CALL, result loads, saved-slot writes,
        # R8 zero and RET are compiler generated. Keep both symbols
        # inside the full-register CPU boundary.
        report['CPU_assembly_bytes']=16
        report['C_integer_entry_bytes']=end-entry-16
        report['context_frame_contract']={'special_integer_register_ABI':True,'normal_R4_R5_return_pair':False,
            'normal_RET_with_factory_all_21_register_outputs':True,'saved_R0_through_R14_bytes':60,
            'result_state_bytes':16,'wrapper_own_frame_bytes':76,'C_call_return_PC_bytes':4,
            'C_body_arg4_output_pointer':'R9=wrapper_SP=body_entry_SP+4',
            'signed_R9_is_final_PSR':kind=='integer_divmod_signed_registers',
            'unsigned_R9_preserved':kind=='integer_divmod_unsigned_registers',
            'R5_preserved_R8_zero':True,'ALR_quotient_AHR_remainder':True,
            'PSR_policy_is_separate_C_body_output':True,'callee_inactive_scratch_not_API_memory_output':True}
    if kind=='soft_register_frame':
        # Three stores, the R6 frame argument, a six-byte CALL, three
        # reloads and RET originate in C. soft_entry_audit also checks
        # the producer for each instruction, including the offset 16 copy.
        report['CPU_assembly_bytes']=20
        report['C_soft_entry_bytes']=22
        report['context_frame_contract']={'normal_RET':True,'captured_PSR_ALR_AHR_R0_through_R14_bytes':72,
            'body_entry_SP':'S-76','C_body_R6':'S-72 = body_SP+4','CALL_return_PC_bytes':4,
            'R15_fixed_zero_C_ABI':True,'architectural_outputs_modified_by_C_body':True,
            'dead_callee_stack_is_private_C_scratch':True}
    if kind=='display_full_register_frame':
        report['context_frame_contract']={'normal_RET':True,'R0_through_R14_and_entire_PSR_restored':True,'frame_saved_bytes':64,'C_body_call_PC_bytes':4,'R14_saved_because_compiled_C_leaf_uses_it':True,'R15_fixed_zero_normal_C_ABI':True,'ALR_AHR_preserved_by_verified_complete_leaf_non_use':True}
    if kind in ('text_layout_prior_output','dict_layout_prior_output'):
        from typed_timer_vectors import call as exact_call
        if decoded[5].address!=entry+10 or decoded[5].pc!=entry+14:raise ValueError('unexpected layout CALL address')
        exact_call(decoded[5],body)
        report.update(C_layout_entry_bytes=14,CPU_assembly_bytes=6)
    if kind=='text_layout_prior_output':
        report['context_frame_contract']={'normal_RET':True,'caller_argument_area_unchanged':True,
            'initial_SP_minus288_word_to_arg5':'untouched prior secondary count',
            'C_call_return_PC_bytes':4,'wrapper_live_bytes_at_call':4}
    if kind=='dict_layout_prior_output':
        report['context_frame_contract']={'normal_RET':True,'caller_argument_area_unchanged':True,
            'initial_SP_minus276_word_to_arg5':'untouched prior secondary count',
            'C_call_return_PC_bytes':4,'wrapper_live_bytes_at_call':4}
    if kind=='skin_image_implicit_arguments':
        from typed_timer_vectors import call as exact_call
        if decoded[8].address!=entry+16 or decoded[8].pc!=entry+20:
            raise ValueError('unexpected PutImage CALL address')
        exact_call(decoded[8],body)
        report.update(C_skin_entry_bytes=16,CPU_assembly_bytes=10)
        report['context_frame_contract']={'normal_RET':True,'caller_argument_area_unchanged':True,
            'incoming_R0_to_R9':'fallback image address',
            'initial_SP_minus24_word_to_arg5':'width low16, height high16',
            'initial_SP_plus8_low16_to_arg6':'image id',
            'C_call_return_PC_bytes':4,'wrapper_live_bytes_at_call':8}
    if kind in ('dict_related_saved_line','dict_text_saved_kind'):
        related=kind=='dict_related_saved_line'
        report['context_frame_contract']={'normal_RET_from_C_body':True,'adjacent_body_fallthrough_no_extra_return_PC':True,
            'legacy_formals':['rows','raw_index','raw_count'] if related else ['query','raw_index'],
            'incoming_R2_to_R9' if related else 'incoming_R2_to_R8':'saved_line' if related else 'initial_saved_kind',
            'entry_SP_unchanged':True,'R0_through_R3_preserved_by_ordinary_C_body_ABI':True}
    if kind=='dict_selection_saved_kind':
        report['context_frame_contract']={'normal_RET_from_C_body':True,'adjacent_body_fallthrough_no_extra_return_PC':True,
            'legacy_R6_R7_R8_formals':['parent','text','family'],'incoming_R1_to_R9':'initial_saved_kind',
            'entry_SP_unchanged':True,'R0_through_R3_preserved_by_ordinary_C_body_ABI':True}
    if kind=='glyph_implicit_gpr_arguments':
        report['context_frame_contract']={'normal_RET_from_C_body':True,'adjacent_body_fallthrough_no_extra_return_PC':True,
            'legacy_R6_R7_formals':['code','size'],'legacy_R0_R2_implicit_inputs':['initial_index','initial_bytes'],
            'ordinary_C_body_R6_R7_R8_R9':['code','size','initial_index','initial_bytes'],
            'entry_SP_unchanged':True,'R0_through_R3_preserved_by_ordinary_C_body_ABI':True}
    if kind=='queue_psr':
        if (end-entry!=44 or body!=end or len(decoded)!=12 or
            (targets or {}).get('native_ros_current_task')!=0x2319df8):
            raise ValueError('expected frame-free C queue with two reads of the active task slot')
        from typed_timer_vectors import call as exact_call
        exact_call(decoded[6],body)
        report['CPU_assembly_bytes']=6
        report['C_queue_entry_bytes']=end-entry-6
        report['context_frame_contract']={'task_slot':'native_ros_current_task',
            'volatile_task_pointer_reads':2,'saved_psr_offset':68,'C_IE_mask':0xffef,
            'load_before_PSR_snapshot_preserves_flags':True,'reload_after_body':True}
    if kind=='service_reti':
        from typed_timer_vectors import call as exact_call
        exact_call(decoded[6],body)
        report['CPU_assembly_bytes']=6
        report['C_service_entry_bytes']=end-entry-10
        report['C_service_unused_epilogue_bytes']=4
        report['context_frame_contract']={'captured_PSR_before_mask':True,
            'register_arguments_preserved':True,'masked_IPL':7,'C_call_return_PC_bytes':4,
            'C_local_PSR_bytes':4,'interrupt_return_restores_PSR_and_PC':True,
            'zero_result_rematerialized':constant_zero,'compiler_ADD_RET_unreachable':True}
    if kind=='service_reti_arg5':
        from typed_timer_vectors import call as exact_call
        if end-entry!=34 or body!=end or (targets or {}).get('native_ros_twai_flg')!=entry:
            raise ValueError('five-word ROS service target and size')
        exact_call(decoded[8],body)
        report['CPU_assembly_bytes']=8
        report['C_service_entry_bytes']=22
        report['C_service_unused_epilogue_bytes']=4
        report['context_frame_contract']={'fifth_argument_forwarded_from_original_caller_SP_plus_4':True,
            'PSR_and_argument_copy_bytes':8,'C_call_return_PC_bytes':4,'caller_stack_argument_not_popped':True,
            'compiler_ADD_RET_unreachable':True,'C_local_PSR_bytes':4,'R4_forwards_timeout':True}
    if kind in ('cpu_lock','cpu_unlock'):
        if end-entry!=18 or body!=end or len(decoded)!=7:
            raise ValueError('expected C lock call, status test, three PSR words and shared RET')
        from typed_timer_vectors import call as exact_call
        exact_call(decoded[0],body)
        report['CPU_assembly_bytes']=4
        report['C_lock_entry_bytes']=end-entry-4
        report['context_frame_contract']={'normal_RET':True,'IE_change_only_on_C_success':True,
            'C_body_controls_status_validation_and_pending_dispatch':True,'C_call_return_PC_bytes':4,
            'condition_codes_are_caller_saved':True,'changes_IE_to':0 if kind=='cpu_lock'else 1}
    if kind=='schedule_entry':
        if end-entry!=26 or body!=end or len(decoded)!=10 or targets.get('native_ros_schedule_gate_body')!=end:
            raise ValueError('C scheduler requires a 26-byte entry and adjacent C gate')
        from typed_timer_vectors import call as exact_call
        exact_call(decoded[3],body)
        if decoded[5].word!=0x1802 or decoded[5].ext or decoded[9].ext!=(0,) or decoded[9].word!=0x1e0f:
            raise ValueError('scheduler transfer encoding')
        report['CPU_assembly_bytes']=12
        report['C_schedule_entry_bytes']=14
        report['balanced_exit_paths']=2
    if kind=='schedule_restore':
        if (end-entry!=52 or body!=end or len(decoded)!=23 or
                targets.get('native_ros_schedule_select_body')!=end or
                targets.get('native_ros_schedule_idle')!=entry+14):
            raise ValueError('C selector entry, idle loop and typed body must be adjacent')
        from typed_timer_vectors import call as exact_call
        exact_call(decoded[0],body)
        if (decoded[2].ext or decoded[2].word!=0x1a04 or
                decoded[5].ext or decoded[5].word!=0x1e00 or
                decoded[11].ext or decoded[11].word!=0x1a06):
            raise ValueError('C selector terminal encodings')
        if decoded[13].word!=0x5004 or decoded[13].ext or decoded[13].address!=entry+32:
            raise ValueError('C task result requires first word of selected normal stack')
        report['CPU_assembly_bytes']=24
        report['C_restore_entry_bytes']=28
        report['balanced_exit_paths']=2
    if kind=='schedule_save':
        if end-entry!=12 or body!=end or len(decoded)!=3 or len(decoded[2].ext)!=1:
            raise ValueError('expected SP read, direct CALL and tail JP')
        from typed_timer_vectors import call as exact_call
        exact_call(decoded[1],body)
        report['CPU_assembly_bytes']=4
        report['C_save_entry_bytes']=end-entry-4
    if kind.startswith('schedule_'):
        report['context_frame_contract']={'normal_restore_consumes_bytes':28,'IRQ_restore_consumes_bytes':80,
            'normal_entry_creates_bytes_above_caller_PC':24,'scheduler_may_change_SP':kind=='schedule_restore',
            'includes_nonreturning_idle_loop':kind=='schedule_restore','C_body_call_scratch_not_a_native_context_frame':True}
    if kind=='schedule_entry':
        report['context_frame_contract'].update(C_local_PSR_bytes=4,C_call_return_PC_bytes=4,
            deferred_exit_consumes_PSR_and_caller_PC=True,normal_switch_pushes_R0_through_R3=True,
            reserves_one_task_result_word=True)
    if kind=='schedule_restore':
        report['context_frame_contract'].update(C_TCB_saved_SP_offset=16,task_pointer_tag=1,
            C_call_return_PC_bytes=4,selected_registers={'R4':'tagged','R8':'saved SP','R9':'task'},
            caller_stack_unused_after_switch=True,C_tag_branch_before_SP_write=True)
    if kind=='irq_entry':
        if end-entry!=28 or body!=end or len(decoded)!=9 or len(decoded[8].ext)!=1:
            raise ValueError('ROS IRQ entry, policy or final transfer length')
        from typed_timer_vectors import call as exact_call
        exact_call(decoded[7],body)
        if decoded[7].address!=entry+18 or decoded[8].address!=entry+24:
            raise ValueError('IRQ exit CALL must reuse the released PC slot')
        report['CPU_assembly_bytes']=12
        report['C_irq_mask_entry_bytes']=10
        report['C_irq_policy_call_bytes']=6
    if kind in ('irq_entry','irq_finish'):
        report['context_frame_contract']={'saved_IRQ_stack_bytes':68,'PSR_PC_frame_bytes':8,
            'entry_discards_CALL_PC_bytes':4,'reschedule_frame_bytes':80,'private_action_scratch_bytes':4,
            'callback_entered_by_RETI':True,'callback_does_not_return_as_normal_C_call':True}
    if kind=='irq_finish':
        if (end-entry!=110 or body is not None or len(decoded)!=44 or
                decoded[0].word!=0x6824 or decoded[1].word!=0x101d or
                decoded[0].ext or decoded[1].ext or decoded[1].target!=decoded[25].address):
            raise ValueError('IRQ policy comparison or callback target')
        if ([decoded[i].address-entry for i in (2,3,4,15,16,17)]!=[4,6,8,36,38,40] or
                [decoded[i].word for i in (3,4,15,16)]!=[0x5c04,0xa41d,0xa0d1,0x500d]):
            raise ValueError('IRQ action must use one slot across the IRQ bank')
        if ([decoded[i].address-entry for i in (18,19,20,21,24,33,40,43)]!=[42,44,46,48,56,82,98,108] or
                [decoded[i].word for i in (18,19,20,21)]!=[0x681d,0x1814,0x682d,0x1a1b]):
            raise ValueError('IRQ result choice must preserve both comparisons and all four terminal paths')
        for i,off in ((22,50),(34,84),(41,102)):
            if ([x.address-entry for x in decoded[i:i+2]]!=[off,off+2] or
                    [(x.word,x.ext)for x in decoded[i:i+2]]!=[(0x30ed,()),(0x30ee,(4,))]):
                raise ValueError('IRQ terminal requires adjacent bank words, R13 then R14')
        if ([x.address-entry for x in decoded[5:11]]!=[10,16,18,20,24,26] or
                [(x.word,x.ext)for x in decoded[5:11]]!=[
                  (0x6cc6,(70,1656)),(0x3067,()),(0xa071,()),(0x2277,(68,)),(0x3c67,()),(0x241,())]):
            raise ValueError('IRQ frame top read, SP switch, 68-byte release and POPN')
        report.update(CPU_assembly_bytes=60,C_irq_frame_release_bytes=14,C_irq_finish_choice_bytes=12,C_irq_action_word_bytes=6,
                      C_irq_terminal_load_bytes=18)
        report['context_frame_contract'].update(policy_result_pair=['R4','R5'],
            C_unsigned_callback_test_above=2,C_choice_before_stack_write=True)
    if kind=='irq_entry':
        report['context_frame_contract'].update(compiler_PUSHN_R0=True,PSR_low_bits_preserved=8,
            IE_enabled=True,IPL=7,policy_result_pair=['R4','R5'],CALL_inside_CPU_terminal=False,
            C_policy_CALL_reuses_released_PC=True)
    if kind=='irq_enter':
        if (body!=end or end-entry!=124 or len(decoded)!=43 or
                targets.get('native_ros_ent_int_body')!=body or targets.get('native_ros_irq_stack')!=0x2319e0c):
            raise ValueError('ROS IRQ stack or depth body changed')
        from typed_timer_vectors import call as exact_call
        exact_call(decoded[21],body)
        # C emits the 12-byte stack lookup, 6 bytes of paired task reads,
        # two 2-byte live SP stores,
        # the linked 6-byte slot address
        # and 2-byte IRQ SP publication. Only the SP capture between
        # the latter two is a CPU-specific instruction.
        # The two PSR operations use 4 bytes, the body call 6, the AHR/ALR
        # reloads 6 and the R6..R14 and R5 loads 40. These lengths include
        # every EXT prefix. Stack restore and RET are explicit CPU code.
        compiled=(0,1,2,3,7,8,9,10,14,16,19,21,24,26,*range(28,37),39,41)
        cbytes=sum(decoded[i].end-decoded[i].address for i in compiled)
        if (cbytes!=86 or [decoded[i].address-entry for i in (6,7,8,9,10)]!=[16,18,20,22,26]
                or decoded[6].word!=0x2e12 or decoded[7].word!=0x3010 or decoded[9].word!=0x3011
                or decoded[14].address!=entry+34 or decoded[15].address!=entry+40
                or decoded[14].word!=decoded[2].word or decoded[14].ext!=decoded[2].ext
                or decoded[16].address!=entry+42 or decoded[19].address!=entry+48
                or decoded[21].address!=entry+52 or decoded[41].address!=entry+118):
            raise ValueError('IRQ entry C instruction layout')
        report['CPU_assembly_bytes']=end-entry-cbytes
        report['C_irq_stack_entry_bytes']=cbytes
        report['context_frame_contract']={'task_stack_scratch_bytes':8,'IRQ_bank_saved_context_bytes':68,
            'C_call_uses_IRQ_bank_with_IE_disabled':True,'restores_all_special_live_register_outputs':True,
            'clears_factory_C_Z_V_N':True,'IRQ_bank_call_return_PC_bytes':4}
    if kind=='irq_enter':
        report['context_frame_contract'].update(compiler_PUSHN_R1=True,
            interrupted_SP='entry SP - 8',IRQ_top_pointer='native_ros_irq_stack',only_R0_R1_before_switch=True)
    if kind=='clock_psr':
        call=decoded[6]
        if (end-entry!=30 or body!=end or call.address!=entry+16 or
                call.word!=0x1c05 or call.ext!=(0,0) or call.target!=body):
            raise ValueError('clock C call does not target adjacent body')
        # Compiler PUSHN R0, two register masks and direct CALL. The
        # explicit return follows the hand-restored register bank.
        if [ins.address-entry for ins in decoded] != [0,2,4,6,10,14,16,22,24,26,28]:
            raise ValueError('clock prefix, masks, or PSR restore moved')
        report.update(CPU_assembly_bytes=14,C_clock_entry_bytes=16)
        report['context_frame_contract']={'R0_through_R5_and_PSR_restored':True,'native_frame_bytes':28,
            'C_call_return_PC_bytes':4,'C_callee_frame_audited_separately':True}
    if kind=='launcher_power_handoff':
        # This is an actual stack transfer, not an ordinary balanced return.
        if not targets or targets.get('native_launcher_iram_EnterPower')!=0x1584:
            raise ValueError('launcher IRAM power entry moved or absent')
        import launcher_power_transfer as handoff
        handoff.verify_sequence(entry,decoded,targets)
        if decoded[0].word!=0x201 or decoded[-1].word!=0x640 or decoded[-2].word!=0x241:
            raise ValueError('power prologue or return changed')
        report.update(CPU_assembly_bytes=10,C_power_call_bytes=18,C_power_setup_bytes=14)
        stage=targets['native_launcher_power_Stage']
        if not memory.start<=stage<memory.end:
            raise ValueError('launcher staging leaf outside linked C')
        # Verify the C-generated leaf: 0x1400, 0x02000e54, post-increment
        # word copy through 0x2144, unsigned loop, RET. No SP or R1 use.
        pos=stage
        for expected in [(0x6c0a,(80,)),(0x6d4b,(64,57)),(0x31bc,()),(0x3dac,()),
                         (0x684a,(133,)),(0x14fc,()),(0x640,())]:
            ins=memory.decode(pos)
            if (ins.word,ins.ext)!=expected:raise ValueError('launcher staging loop or stack changed')
            pos=ins.end
        if pos!=stage+22 or memory.decode(stage+18).target!=stage+10:
            raise ValueError('launcher staging copy loop extent')
        report.update(balanced_exit_paths=0,context_transfer_exit_paths=1,
            context_frame_contract=dict(old_stack_local_bytes=16,old_stack_C_call_PC_bytes=4,
                reason='R1 = low byte of R6, forwarded as R6 to IRAM',PSR_written=0,
                handoff_SP='0x3f80',stage_call_PC_and_iram_call_PC_slot='0x3f7c',
                C_staging_leaf_frame_bytes=0,staged_words=849,IRAM_entry='0x1584',
                original_new_stack_epilogue_preserved=True,ordinary_caller_return_claimed=False))
    if kind=='dictionary_speech_frame':
        if end-entry!=48 or body is not None or targets.get('native_dictionary_SpeechFrame')!=entry:
            raise ValueError('dictionary speech CPU helper extent or identity')
        call,=[ins for ins in decoded if ins.base=='call']
        delta=targets['native_audio_SpeechReadFrame']-call.pc
        if (call.address!=entry+16 or call.ext!=((delta>>19)&8191,(delta>>9)&8191) or
                call.word!=0x1c00|((delta>>1)&255)):
            raise ValueError('noncanonical dictionary speech CALL')
        if (len(decoded)!=17 or decoded[1].address!=entry+2 or decoded[1].end!=entry+6 or
                [decoded[i].address-entry for i in (8,9,10)]!=[22,28,30] or
                decoded[-1].address!=entry+46 or decoded[-1].word!=0x640):
            raise ValueError('dictionary speech C stack address or RET')
        # Clang snapshots the caller SP in R4, materializes the IRAM
        # top in R5, calls the decoder and returns on the caller stack.
        if decoded[0].word!=0xa414 or decoded[0].address!=entry:
            raise ValueError('dictionary caller SP must be captured in R4 first')
        report.update(CPU_assembly_bytes=26,C_speech_call_bytes=6,C_speech_count_store_bytes=8,
            C_speech_stack_address_bytes=6,C_speech_return_bytes=2,
            machine_own_frame_max_bytes=72,context_frame_contract=dict(
            caller_SP_saved_in_R4=True,published_old_SP='0x22f854c',frame_bytes_slot='0x22f8520',
            new_SP='0x3f00',saved_registers='R0..R15, AHR, ALR',decoder_entry_SP='0x3eb4',
            R6='PCM destination',decoder_return_R4_stored_before_restore=True,
            old_stack_restored_before_return=True,decoder_call_PC_bytes=4,
            caller_scratch_registers=['R4','R5'],PSR_not_explicitly_changed=True))
    if kind=='system_start':
        if end-entry!=16 or body!=end:
            raise ValueError('system_start needs one SP read, two direct CALLs and RET')
        from typed_timer_vectors import call as exact_call
        exact_call(decoded[1],body)
        exact_call(decoded[2],targets['native_ros_schedule_select'])
        report['C_dispatch_entry_bytes']=report.pop('CPU_assembly_bytes')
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

def own_frame(memory,entry,end,*,noreturn_targets=(),allow_closed_loops=False,trace_record=None):
    trace_loads=set()
    trace_calls=set()
    pending=[(entry,0)];seen=set();maximum=0;exits=0;operations={};terminals=[];revisits=set()
    def apply(ins,depth):
        before=depth
        if trace_record is not None:
            if ins.relative and ins.base=='call' and ins.target==trace_record:
                trace_calls.add(ins.address)
            # In each instrumented allocator the compiler emits LD.W r10,
            # [SP + index], publishes the result pointer, subtracts six
            # from r10, writes the caller word and calls the recorder.
            if ins.word&0xfc0f==0x500a and not ins.ext:
                store=memory.decode(ins.end)
                bias=memory.decode(store.end)
                if bias.word==0x646a and not bias.ext:
                    publish=memory.decode(bias.end)
                    save=memory.decode(publish.end)
                    if store.word&0xff00!=0x3c00 or publish.word&0xff0f!=0x3c0a:
                        raise ValueError('heap trace publication changed')
                    if not save.relative or save.base!='call' or save.target!=trace_record:
                        raise ValueError('heap trace recorder target')
                    if 4*((ins.word>>4)&63)!=before:
                        raise ValueError('heap trace caller stack offset')
                    trace_loads.add((ins.address,before,save.address))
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
    if trace_record is not None:
        if len(trace_loads)!=1 or trace_calls!={v[2]for v in trace_loads}:
            raise ValueError('heap trace caller not verified')
        at,depth,call=next(iter(trace_loads))
        result['heap_trace_caller']={'load':hex(at),'offset_bytes':depth,
            'return_pc_bias_bytes':-6,'record_call':hex(call)}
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

def USB_task_producer(code):
    # The asm goto may keep the tail alive at compile time only. There
    # must be no machine jump past the nonreturning provider call.
    tag='\nnative_usb_task_entry:'
    if code.count(tag)!=1:raise ValueError('USB task compiler entry')
    inline=False;rows=[]
    for line in code.split(tag,1)[1].splitlines():
        op=' '.join(line.partition(';')[0].split())
        if line.strip()==';APP':inline=True
        elif line.strip()==';NO_APP':inline=False
        elif op.startswith('.size'):break
        elif op and not op.endswith(':'):rows.append((inline,op))
    if inline or rows!=[
        (False,'pushn %r0'),(True,'ld.w %r0, %psr'),(False,'or %r0, 16'),(True,'ld.w %psr, %r0'),
        (True,'popn %r0'),(True,'pushn %r15'),(True,'ld.w %r0, %alr'),(True,'ld.w %r1, %ahr'),
        (True,'pushn %r1'),(False,'call native_usb_task'),(True,'popn %r1'),(True,'ld.w %ahr, %r1'),
        (True,'ld.w %alr, %r0'),(True,'popn %r15'),(True,'reti')]:
        raise ValueError('USB task must emit exact hardware frame and compiler CALL')


def verify_USB_task_producer(source,out):
    dst=Path(out)/'usb-task-producer.s'
    subprocess.run([config.TOOLCHAIN/'clang.exe','--target=s1c33-none-elf','-Oz','-ffreestanding',
                    '-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding',
                    '-I',source.parent,'-S',source,'-o',dst],check=True)
    USB_task_producer(dst.read_text())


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
        if boundary['kind'].startswith('fault_'):
            import typed_fault_vectors as fault
            if CPU_body_provider(f,spec['functions'])!=fault.BODY:raise ValueError('fault display body')
            if f['name']==fault.DEFAULT:
                slots={v:dict(interrupt_provider=n,vector_number=v)for v,n in fault.VECTORS.items()}
                fault.validate_types(slots,source_root,folder/'fault-display')
            continue
        body=CPU_body_provider(f,spec['functions']);frame=definition(f['name']);definition(body)
        if boundary['kind']=='usb_irq_register_frame':
            from typed_usb_vectors import check_irq_call
            check_irq_call(cache[(Path(source_root)/f['source']).resolve()],f['name'],body)
        elif boundary['kind']=='usb_task_register_frame':
            if (f['name']!='native_usb_task_entry' or body!='native_usb_task' or
                frame['attributes']!=['NoInlineAttr','SectionAttr'] or not frame['contains_inline_assembly']):
                raise ValueError('USB task IE and full CPU frame')
            ast=cache[(Path(source_root)/f['source']).resolve()]
            chain=[(r['callee'],r['visible_type']) for r in ast['function_references'] if r['caller']==f['name']]
            signature='void (void) __attribute__((noreturn))'
            if chain!=[(body,signature),('__builtin_unreachable',signature)] or not definition(body)['noreturn']:
                raise ValueError('USB task must directly call the nonreturning provider')
            verify_USB_task_producer(Path(source_root)/f['source'],folder)
        else:raise ValueError('unexpected USB CPU boundary')
        proof.append({'entry':f['name'],'ordinary_C_body_provider':body,'actual_C_signature':expected,'actual_frame_Naked_attribute':'NakedAttr'in frame['attributes'],'C_USB_IRQ_call':boundary['kind']=='usb_irq_register_frame'})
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
        identity={
            'native_usb_halt3':('usb_halt3','usb_cpu_boundaries.c',0x2084d32),
            'native_usb_ie_set':('usb_ie_set','usb_cpu_boundaries.c',0x2084d3a),
            'native_usb_ie_clear':('usb_ie_clear','usb_cpu_boundaries.c',0x2084d46),
            'native_system_MaskInterrupts':('usb_ie_clear','system_warm_restart.c',0x2008670),
            'native_system_UnmaskInterrupts':('usb_ie_set','system_bootstrap.c',0x2008664)}
        if identity.get(f['name'])!=(kind,f['source'],int(f['start'],0)):
            raise ValueError('unexpected CPU leaf identity '+f['name'])
        halt=kind=='usb_halt3'
        attrs=['NoInlineAttr','SectionAttr']
        if halt and cache[source]['source_sha256']!='9b7cd56e94f608e339a8754408bcfcd5bd8689349e6409a4590ff30ba1c69329':
            raise ValueError('triple HALT source differs')
        if f['name'].startswith('native_system_'):attrs.append('UsedAttr')
        if (len(rows)!=1 or rows[0]['signature']!=expected or rows[0]['attributes']!=attrs or
                rows[0]['noreturn'] or not rows[0]['contains_inline_assembly']):
            raise ValueError('invalid CPU leaf signature or attributes: '+f['name'])
        if any(r['caller']==f['name'] for r in cache[source]['function_references']):
            raise ValueError('unexpected CPU leaf dependency: '+f['name'])
        proof.append({'entry':f['name'],'kind':kind,'actual_C_signature':expected,'actual_C_Naked_attribute':False,
            'actual_C_noreturn':False,'no_C_body':halt,'no_separate_C_body':True,
            'C_IE_update':not halt,'source_sha256':cache[source]['source_sha256']})
    return proof


def verified_glyph_C_types(spec,source_root,out):
    from c_type_introspection import parse_one
    selected=[f for f in spec['functions']if f.get('cpu_boundary',{}).get('kind')=='glyph_implicit_gpr_arguments']
    if not selected:return []
    if len(selected)!=1:raise ValueError('one exact original glyph GPR ABI only')
    f=selected[0];boundary=f['cpu_boundary']
    if(f['name'],int(f['start'],0),int(f['end'],0),f['source'])!=('native_input_GetGlyph',0x2006a60,0x2006d34,'input_calibration_glyph.c'):
        raise ValueError('glyph adapter cannot be attached to a different original entry')
    if boundary!={'kind':'glyph_implicit_gpr_arguments','body':'native_input_GetGlyph_body','body_section':'.c_body_native_input_GetGlyph'}or f.get('implicit_register_input_contract')!={'R0':'initial_index','R2':'initial_bytes'}:
        raise ValueError('glyph raw/body transport declaration differs')
    folder=Path(out);folder.mkdir(parents=True,exist_ok=True)
    actual=parse_one((Path(source_root)/f['source']).resolve(),folder,False)
    contracts={'native_input_GetGlyph':('const unsigned char *',2,True),'native_input_GetGlyph_body':('const unsigned char *',4,False),'native_input_DrawDoubleByteGlyph':('int',3,False)}
    rows=[]
    for name,(result,count,naked)in contracts.items():
        found=[r for r in actual['declarations']if r['name']==name and r['definition']]
        expected={'return':result,'parameters':['unsigned int']*count,'variadic':False,'unspecified_parameters':False}
        if len(found)!=1 or found[0]['signature']!=expected or found[0]['noreturn']:
            raise ValueError('actual glyph C definition disagrees with raw/body/caller contract: '+name)
        row=found[0]
        if('NakedAttr'in row['attributes'])!=naked or row['contains_inline_assembly']!=naked:
            raise ValueError('only the exact raw glyph entry may contain CPU ABI assembly')
        rows.append({'name':name,'actual_C_signature':expected,'actual_C_Naked_attribute':naked,'contains_inline_assembly':row['contains_inline_assembly']})
    callers=[r['callee']for r in actual['function_references']if r['caller']=='native_input_DrawDoubleByteGlyph']
    if 'native_input_GetGlyph'in callers or not {'native_input_GetGlyph_body','native_input_DrawMonoGlyph'}<=set(callers):
        raise ValueError('new ordinary C glyph caller must supply explicit four-argument body inputs')
    return [{'kind':'glyph_implicit_gpr_arguments','actual_definitions':rows,'ordinary_C_caller_uses_explicit_body':True,'source_sha256':actual['source_sha256']}]


def verified_text_layout_C_types(spec,source_root,out):
    from c_type_introspection import parse_one
    kind='text_layout_prior_output'
    selected=[f for f in spec['functions']if f.get('cpu_boundary',{}).get('kind')==kind]
    if not selected:return []
    if len(selected)!=1:raise ValueError('only one original text layout ABI')
    f=selected[0];entry='native_dictionary_LayoutTextView';body=entry+'_body'
    if(f['name'],int(f['start'],0),int(f['end'],0),f['source'])!=(entry,0x205038c,0x2050b78,'dictionary_text_layout.c'):
        raise ValueError('text layout original entry mismatch')
    if f['cpu_boundary']!={'kind':kind,'body':body,'body_section':'.c_body_'+entry}or f.get('implicit_register_input_contract')!={'SP-288':'prior_word'}:
        raise ValueError('text layout implicit argument declaration differs')
    folder=Path(out);folder.mkdir(parents=True,exist_ok=True)
    actual=parse_one((Path(source_root)/f['source']).resolve(),folder,False)
    rows=[]
    for name,bridge in ((entry,True),(body,False)):
        expected={'return':'void','parameters':['int','int','int *','int *']+([]if bridge else['unsigned int']),
                  'variadic':False,'unspecified_parameters':False}
        found=[r for r in actual['declarations']if r['name']==name and r['definition']]
        if len(found)!=1 or found[0]['signature']!=expected or found[0]['noreturn']:
            raise ValueError('text layout entry or C body type differs: '+name)
        if found[0]['attributes']!=['NoInlineAttr','SectionAttr','UsedAttr'] or found[0]['contains_inline_assembly']!=bridge:
            raise ValueError('only the text layout argument bridge may use assembly')
        rows.append({'name':name,'actual_C_signature':expected,'naked':False,'inline_prior_word':bridge,'source_sha256':actual['source_sha256']})
    transfers=[r['callee']for r in actual['function_references']if r['caller']==entry]
    if transfers!=[body]:raise ValueError('layout entry must call its typed body once')
    return rows


def verified_dict_layout_C_types(spec,source_root,out):
    from c_type_introspection import parse_one
    kind='dict_layout_prior_output'
    selected=[f for f in spec['functions']if f.get('cpu_boundary',{}).get('kind')==kind]
    if not selected:return []
    if len(selected)!=1:raise ValueError('only one original dict layout ABI')
    f=selected[0];entry='native_dictionary_LayoutDictView';body=entry+'_body'
    if(f['name'],int(f['start'],0),int(f['end'],0),f['source'])!=(entry,0x204fd28,0x205038c,'dictionary_dict_layout.c'):
        raise ValueError('dict layout original entry mismatch')
    if f['cpu_boundary']!={'kind':kind,'body':body,'body_section':'.c_body_'+entry}or f.get('implicit_register_input_contract')!={'SP-276':'prior_word'}:
        raise ValueError('dict layout implicit argument declaration differs')
    folder=Path(out);folder.mkdir(parents=True,exist_ok=True)
    actual=parse_one((Path(source_root)/f['source']).resolve(),folder,False)
    rows=[]
    for name,bridge in ((entry,True),(body,False)):
        expected={'return':'void','parameters':['int','int','int *','int *']+([]if bridge else['unsigned int']),
                  'variadic':False,'unspecified_parameters':False}
        found=[r for r in actual['declarations']if r['name']==name and r['definition']]
        if len(found)!=1 or found[0]['signature']!=expected or found[0]['noreturn']:
            raise ValueError('dict layout entry or C body type differs: '+name)
        if found[0]['attributes']!=['NoInlineAttr','SectionAttr','UsedAttr'] or found[0]['contains_inline_assembly']!=bridge:
            raise ValueError('only the dict layout argument bridge may use assembly')
        rows.append({'name':name,'actual_C_signature':expected,'naked':False,'inline_prior_word':bridge,'source_sha256':actual['source_sha256']})
    transfers=[r['callee']for r in actual['function_references']if r['caller']==entry]
    if transfers!=[body]:raise ValueError('layout entry must call its typed body once')
    return rows


def verified_dict_R2_C_types(spec,source_root,out):
    """Check both saved-register boundaries and explicit C call sites."""
    from c_type_introspection import parse_one
    contracts={
        'dict_related_saved_line':('ProcessRelatedSelection','dictionary_viewer_render.c',0x2049724,0x2049966,
            'saved_line','int',['unsigned int *','int','int'],'dictionary_viewer_render.c'),
        'dict_text_saved_kind':('ProcessSelectedText','dictionary_collection_lookup.c',0x204b23a,0x204b3ee,
            'initial_saved_kind','unsigned int',['const char *','unsigned int'],'dictionary_viewer_actions.c')}
    checks={}
    for f in spec['functions']:
        kind=f.get('cpu_boundary',{}).get('kind')
        if kind not in contracts:continue
        stem,src,start,stop,reg,ret,args,caller=contracts[kind]
        entry='native_dictionary_'+stem
        body=entry+'WithState'
        if kind in checks or (f['name'],int(f['start'],0),int(f['end'],0),f['source'])!=(entry,start,stop,src):
            raise ValueError('dictionary R2 entry mismatch: '+kind)
        if f['cpu_boundary']!=dict(kind=kind,body=body,body_section='.c_body_'+entry) or f.get('implicit_register_input_contract')!={'R2':reg}:
            raise ValueError('dictionary saved-register contract mismatch: '+kind)
        folder=Path(out);folder.mkdir(parents=True,exist_ok=True)
        actual=parse_one((Path(source_root)/src).resolve(),folder,False)
        rows=[]
        for name,naked in ((entry,True),(body,False)):
            expected={'return':ret,'parameters':args+([] if naked else ['unsigned int']),
                      'variadic':False,'unspecified_parameters':False}
            found=[r for r in actual['declarations'] if r['name']==name and r['definition']]
            if len(found)!=1 or found[0]['signature']!=expected or found[0]['noreturn']:
                raise ValueError('dictionary saved-register function type differs: '+name)
            if ('NakedAttr' in found[0]['attributes'])!=naked or found[0]['contains_inline_assembly']!=naked:
                raise ValueError('only the dictionary R2 adapter may use assembly')
            rows.append({'name':name,'actual_C_signature':expected,'naked':naked,'source_sha256':actual['source_sha256']})
        origin=actual if caller==src else parse_one((Path(source_root)/caller).resolve(),folder,False)
        calls={r['callee'] for r in origin['function_references']}
        if entry in calls or body not in calls:raise ValueError('C caller must pass saved R2 explicitly: '+caller)
        checks[kind]=rows
    return checks


def verified_dict_selection_C_types(spec,source_root,out):
    from c_type_introspection import parse_one
    kind='dict_selection_saved_kind'
    selected=[f for f in spec['functions']if f.get('cpu_boundary',{}).get('kind')==kind]
    if not selected:return []
    if len(selected)!=1:raise ValueError('one exact selection ABI only')
    f=selected[0];entry='native_dictionary_OpenDictSelection';body=entry+'_body'
    if(f['name'],int(f['start'],0),int(f['end'],0),f['source'])!=(entry,0x204b85a,0x204bc14,'dictionary_dict_selection.c'):
        raise ValueError('selection original entry mismatch')
    if f['cpu_boundary']!={'kind':kind,'body':body,'body_section':'.c_body_'+entry}or f.get('implicit_register_input_contract')!={'R1':'initial_saved_kind'}:
        raise ValueError('selection implicit argument declaration differs')
    folder=Path(out);folder.mkdir(parents=True,exist_ok=True)
    actual=parse_one((Path(source_root)/f['source']).resolve(),folder,False)
    rows=[]
    for name,naked in ((entry,True),(body,False)):
        expected={'return':'int','parameters':['int','const char *','unsigned int']+([]if naked else['unsigned int']),
                  'variadic':False,'unspecified_parameters':False}
        found=[r for r in actual['declarations']if r['name']==name and r['definition']]
        if len(found)!=1 or found[0]['signature']!=expected or found[0]['noreturn']:
            raise ValueError('selection entry or C body type differs: '+name)
        if ('NakedAttr'in found[0]['attributes'])!=naked or found[0]['contains_inline_assembly']!=naked:
            raise ValueError('only the selection argument bridge may use assembly')
        rows.append({'name':name,'actual_C_signature':expected,'naked':naked,'source_sha256':actual['source_sha256']})
    window=parse_one((Path(source_root)/'dictionary_dict_window.c').resolve(),folder,False)
    calls={r['callee']for r in window['function_references']}
    if entry in calls or body not in calls:raise ValueError('DictView must use explicit saved-kind C argument')
    return rows


def verified_skin_image_C_types(spec,source_root,out):
    from c_type_introspection import parse_one
    kind='skin_image_implicit_arguments'
    selected=[f for f in spec['functions']if f.get('cpu_boundary',{}).get('kind')==kind]
    if not selected:return []
    if len(selected)!=1:raise ValueError('only one original PutImage ABI')
    f=selected[0];entry='native_gui_DrawSkinImage';body=entry+'_body'
    if(f['name'],int(f['start'],0),int(f['end'],0),f['source'])!=(entry,0x2039d62,0x2039e20,'gui_skin_image.c'):
        raise ValueError('PutImage original entry mismatch')
    if f['cpu_boundary']!={'kind':kind,'body':body,'body_section':'.c_body_'+entry}or f.get('implicit_register_input_contract')!={'R0':'incoming_image','SP-24':'incoming_size'}:
        raise ValueError('PutImage implicit argument declaration differs')
    folder=Path(out);folder.mkdir(parents=True,exist_ok=True)
    actual=parse_one((Path(source_root)/f['source']).resolve(),folder,False)
    rows=[]
    for name,bridge,middle in ((entry,True,'int'),(body,False,'unsigned int')):
        expected={'return':'int','parameters':['int']*3+[middle,middle,'unsigned short'],
                  'variadic':False,'unspecified_parameters':False}
        found=[r for r in actual['declarations']if r['name']==name and r['definition']]
        if len(found)!=1 or found[0]['signature']!=expected or found[0]['noreturn']:
            raise ValueError('PutImage entry or C body type mismatch: '+name)
        if found[0]['attributes']!=['NoInlineAttr','SectionAttr','UsedAttr'] or found[0]['contains_inline_assembly']!=bridge:
            raise ValueError('only the exact PutImage argument bridge may use assembly')
        rows.append({'name':name,'actual_C_signature':expected,'naked':False,'inline_image_arguments':bridge,'source_sha256':actual['source_sha256']})
    calls=[r['callee']for r in actual['function_references']if r['caller']==body]
    if sorted(calls)!=['native_gui_PutImageArea','native_runtime_memcpy']:
        raise ValueError('PutImage C providers differ')
    transfers=[r['callee']for r in actual['function_references']if r['caller']==entry]
    if transfers!=['__builtin_assume',body]:raise ValueError('PutImage entry must call its typed body once')
    return rows


def verified_display_C_types(spec,source_root,out):
    from c_type_introspection import parse_one
    selected=[f for f in spec['functions']if f.get('cpu_boundary',{}).get('kind')=='display_full_register_frame']
    if not selected:return []
    if len(selected)!=1:raise ValueError('one exact boot74 display entry only')
    f=selected[0]
    if(f['name'],int(f['start'],0),int(f['end'],0),f['source'])!=('native_input_RotatePortraitScreen',0x2001bfc,0x2001cd6,'input_iram_rotation.c'):raise ValueError('wrong original boot display source/entry')
    if f['cpu_boundary']!={'kind':'display_full_register_frame','body':'native_input_RotatePortraitScreen_body','body_section':'.c_body_native_input_RotatePortraitScreen'}:raise ValueError('wrong display CPU/body relationship')
    Path(out).mkdir(parents=True,exist_ok=True)
    actual=parse_one((Path(source_root)/f['source']).resolve(),Path(out),False);rows=[]
    expected={'return':'void','parameters':[],'variadic':False,'unspecified_parameters':False}
    for name,bridge in(('native_input_RotatePortraitScreen',True),('native_input_RotatePortraitScreen_body',False)):
        found=[r for r in actual['declarations']if r['name']==name and r['definition']]
        if len(found)!=1 or found[0]['signature']!=expected or found[0]['noreturn']or 'NakedAttr'in found[0]['attributes'] or found[0]['contains_inline_assembly']!=bridge:raise ValueError('actual display ABI/CPU use differs: '+name)
        rows.append({'name':name,'actual_C_signature':expected,'naked':False,'inline_register_frame':bridge,'source_sha256':actual['source_sha256']})
    import iram_rotation
    iram_rotation.types(actual,Path(source_root)/f['source'])
    return rows

def display_body_policy(memory,entry,end):
    flow=memory.trace(entry)
    if flow['calls']or flow['unresolved']or flow['external_transfers']or any(not entry<=a<end for a in flow['instructions']):raise ValueError('display body must be closed within its actual C section')
    at=entry;count=0
    while at<end:
        i=memory.decode(at)
        if i.end>end or any(v in i.text for v in('%alr','%ahr','%psr','halt','slp','reti'))or i.base.startswith(('mac','mul')):raise ValueError('display body may not borrow special CPU state/accumulators')
        at=i.end;count+=1
    return {'complete_leaf_CFG_verified':True,'calls_or_dynamic_callbacks':0,'ALR_AHR_PSR_special_borrow_operations':0,'actual_decoded_instructions':count}


def verified_launcher_power(spec,source_root,out,memory,targets,include_dirs=()):
    # The low-RAM driver is copied as ROM data. Keep auditing its real
    # dependency at 0208a916 even when calls elsewhere use a C replacement.
    from c_type_introspection import parse_one
    import hashlib
    kind='launcher_power_handoff';entry='native_launcher_backend_audio'
    selected=[f for f in spec['functions']if f.get('cpu_boundary',{}).get('kind')==kind or f['name']==entry]
    if not selected:return []
    body=entry+'_body';stage='native_launcher_power_Stage';low='native_launcher_iram_EnterPower'
    if len(selected)!=1:raise ValueError('launcher power boundary must be unique')
    f=selected[0]
    if (f['name'],int(f['start'],0),int(f['end'],0),f['source'],f.get('return'))!=(entry,0x200867c,0x2008754,'launcher_power.c','void'):
        raise ValueError('launcher power original entry mismatch')
    if f.get('cpu_boundary')!=dict(kind=kind,body=body,body_section='.c_body_'+entry) or f.get('noreturn'):
        raise ValueError('launcher power CPU/C body relationship')
    import iram_power as power
    fixed=power.active(spec)
    if entry in spec['imports'] or (not fixed and int(spec['imports'].get(low,'0'),0)!=0x1584) or targets.get(low)!=0x1584:
        raise ValueError('launcher power IRAM provider mismatch')
    folder=Path(out);folder.mkdir(parents=True,exist_ok=True)
    actual=parse_one((Path(source_root)/f['source']).resolve(),folder,False,include_dirs=include_dirs)
    rows=[]
    for n in (entry,body,stage,low):
        expected=dict(return_type='void',parameters=['unsigned int'] if n in (entry,low) else [],
                      variadic=False,unspecified_parameters=False)
        expected['return']=expected.pop('return_type')
        found=[r for r in actual['declarations'] if r['name']==n and r['definition']==(n!=low)]
        if len(found)!=1 or found[0]['signature']!=expected or found[0]['noreturn']:
            raise ValueError('launcher power C signature mismatch: '+n)
        if 'NakedAttr'in found[0]['attributes']or found[0]['contains_inline_assembly']!=(n==entry):
            raise ValueError('launcher power assembly outside CPU boundary: '+n)
        rows.append(dict(name=n,signature=expected,naked=False,source_sha256=actual['source_sha256']))
    import launcher_power_transfer as handoff
    rows[0]['direct_calls']=handoff.verify_types(actual)
    deps=[r['callee']for r in actual['function_references']if r['caller']in (body,stage)]
    if deps!=['native_audio_CloseAll','native_settings_WriteRecord','physical_atomic_clear',
              'native_gui_boot_TouchCommand','native_gui_boot_TouchRead','physical_atomic_set',
              'native_alarm_GetNewestAlarmInfo','read_alarm_fields','native_runtime_memcpy',
              'native_rtc_SetAlarmTime','native_rtc_ClearAlarmIRQ','read_alarm_fields','native_fs_flush_cache']:
        raise ValueError('launcher power provider list changed')
    if memory.base!=0x2000000:raise ValueError('launcher payload base mismatch')
    payload=memory.body
    if fixed:
        power.check_payload(payload,targets[power.AUDIO])
        return rows
    raw=payload[0xe54:0x1b98]
    if hashlib.sha256(raw).hexdigest()!='bbbd80e80a153ccb147c503ea86c7b19caf058c6a39521836302e46707507e0e':
        raise ValueError('factory IRAM staging image changed')
    if hashlib.sha256(payload[0x8a916:0x8a936]+payload[0x8a93c:0x8a93e]).hexdigest()!='0951b63d107685fd4dfd270b0920c015bcf1e3354fe6e0a827ae5ec76defff5e':
        raise ValueError('retained IRAM audio dependency at 0208a916 changed')
    retained=Image(payload,memory.base,memory.base,memory.base+len(payload),memory.opcodes).decode(0x208a936)
    if retained.base!='call' or retained.delayed or not retained.relative or retained.target!=targets['native_audio_ShutdownStep']:
        raise ValueError('IRAM shutdown dependency does not reach C ShutdownStep')
    return rows

def verified_dictionary_speech(spec,source_root,out,memory,targets,include_dirs=()):
    # The original function publishes an actual stack address. Verify the
    # generated old-stack frame and direct edges across the CPU helper.
    from c_type_introspection import parse_one
    import hashlib
    entry='native_dictionary_PlayCompressedWord';gate='native_dictionary_SpeechFrame'
    decoder='native_audio_SpeechReadFrame';kind='dictionary_speech_frame'
    selected=[f for f in spec['functions'] if f['name']==entry]
    assistants=[f for f in spec.get('cpu_support',[]) if f['name']==gate or f.get('kind')==kind]
    if not selected and not assistants:return []
    if len(selected)!=1 or assistants!=[dict(name=gate,section='.cpu_'+gate,kind=kind,source='dictionary_compressed.c')]:
        raise ValueError('dictionary speech entry and CPU support must be paired')
    f=selected[0]
    if (int(f['start'],0),int(f['end'],0),f['source'],f.get('return'))!=(0x205ea3e,0x205ebd0,'dictionary_compressed.c','int'):
        raise ValueError('dictionary speech entry mismatch')
    if f.get('cpu_boundary') or f.get('noreturn') or {entry,gate,decoder}&set(spec['imports']):
        raise ValueError('dictionary speech must use ordinary recovered C and a distinct CPU helper')
    folder=Path(out);folder.mkdir(parents=True,exist_ok=True)
    actual=parse_one((Path(source_root)/f['source']).resolve(),folder,False,include_dirs=include_dirs)
    rows=[]
    for n,params,ret in [(entry,['const unsigned char *','unsigned int'],'int'),(gate,['void *'],'void'),(decoder,['void *'],'int')]:
        expected={'return':ret,'parameters':params,'variadic':False,'unspecified_parameters':False}
        found=[r for r in actual['declarations'] if r['name']==n and r['definition']==(n!=decoder)]
        if len(found)!=1 or found[0]['signature']!=expected or found[0]['noreturn']:
            raise ValueError('dictionary speech C signature mismatch: '+n)
        if 'NakedAttr'in found[0]['attributes'] or found[0]['contains_inline_assembly']!=(n==gate):
            raise ValueError('dictionary speech assembly outside CPU helper: '+n)
        rows.append(dict(name=n,signature=expected,naked=False,source_sha256=actual['source_sha256']))
    deps=[r['callee']for r in actual['function_references']if r['caller']==entry]
    if deps.count(gate)!=1 or decoder in deps:raise ValueError('dictionary speech must cross the single stack bridge')
    names={targets[n]:n for n in deps}
    at=targets[entry];end=at+292;norm=[]
    while at<end:
        x=memory.decode(at);at=x.end
        if x.base=='call':
            if not x.relative or x.target not in names:raise ValueError('unrecognized dictionary speech call')
            norm.append(('call',x.mnemonic,names[x.target]))
        else:norm.append((x.word,x.ext))
    if at!=end or len(norm)!=88 or hashlib.sha256(json.dumps(norm,separators=(',',':')).encode()).hexdigest()!='9c9ea2c2dd18579640061866d724394356da7030c62bbc0bf2ca4f9f3d03e4be':
        raise ValueError('dictionary speech C code or linked edges changed')
    frame=own_frame(memory,targets[entry],end)
    if frame['machine_own_frame_max_bytes']!=20 or [r['delta_bytes']for r in frame['stack_operations']]!=[16,4,-4,-16]:
        raise ValueError('dictionary speech published old SP must equal entry_SP - 24')
    import iram_speech as speech
    if speech.active(spec):
        if memory.base!=0x2000000:raise ValueError('speech image base')
        speech.check_payload(memory.body,targets)
    elif memory.base!=0x2000000 or hashlib.sha256(memory.body[0x1cf6:0x468a]).hexdigest()!='0704d5dfade4d51415707dd5f8022ede5155cb87b6acd99199797eec8c345025':
        raise ValueError('factory speech IRAM image changed')
    import dictionary_pcm_transfer
    handoff=dictionary_pcm_transfer.verify_types(actual)
    dictionary_pcm_transfer.verify_producer(Path(source_root)/f['source'],folder,include_dirs)
    return dict(actual_C_types=rows,private_transfer=handoff,caller_frame_bytes=20,bridge_call_PC_bytes=4,
                published_entry_SP_delta=-24,decoder_entry_SP='0x3eb4',complete_codec_stack_bound_proven=False)

def verified_C_first_dispatch(src,out):
    from c_type_introspection import parse_one
    out.mkdir(parents=True,exist_ok=True)
    entry='native_ros_sys_sta'
    target='native_ros_schedule_select'
    expected=[(entry+'_body','void (native_addr32)'),('__builtin_stack_address','void *(void)'),(target,'int (void)')]
    ast=parse_one((src/'ros_task_lifecycle.c').resolve(),out,False)
    chain=[(r['callee'],r['visible_type'])for r in ast['function_references']if r['caller']==entry]
    if chain!=expected:raise ValueError('unexpected first-task call tree')
    for name,params in [(entry,[]),(entry+'_body',['unsigned int'])]:
        found=[f for f in ast['declarations']if f['name']==name and f['definition']]
        signature={'return':'void','parameters':params,'variadic':False,'unspecified_parameters':False}
        if len(found)!=1 or found[0]['signature']!=signature or found[0]['noreturn'] or found[0]['contains_inline_assembly']:
            raise ValueError('incorrect C first-task ABI '+name)
        attrs=['DisableTailCallsAttr','NoInlineAttr','SectionAttr']if name==entry else ['NoInlineAttr','SectionAttr','UsedAttr']
        if found[0]['attributes']!=attrs:raise ValueError('incorrect C first-task attributes '+name)
    select=parse_one((src/'ros_scheduler.c').resolve(),out,False)
    definitions=[d for d in select['declarations']if d['name']==target and d['definition']]
    if (len(definitions)!=1 or definitions[0]['raw_type']!='int (void)' or
            definitions[0]['attributes']!=['NoInlineAttr','SectionAttr'] or
            definitions[0]['noreturn'] or not definitions[0]['contains_inline_assembly']):
        raise ValueError('first-task dispatch target ABI')
    return dict(entry=entry,calls=chain,entry_source=ast['source_sha256'],target_source=select['source_sha256'])

def verify_C_lock_entry(src,out,name):
    from c_type_introspection import parse_one
    if name not in ('native_ros_loc_cpu','native_ros_unl_cpu'):raise ValueError('lock API identity')
    out.mkdir(parents=True,exist_ok=True)
    spec=parse_one((src/'ros_init_cpu.c').resolve(),out,False)
    int0={'return':'int','parameters':[],'variadic':False,'unspecified_parameters':False}
    for n in (name,name+'_body'):
        found=[d for d in spec['declarations'] if d['name']==n and d['definition']]
        if len(found)!=1 or found[0]['signature']!=int0 or found[0]['noreturn']:
            raise ValueError('lock C signature '+n)
        attributes=['NoInlineAttr','SectionAttr']+([] if n=='native_ros_unl_cpu' else ['UsedAttr'])
        if found[0]['attributes']!=attributes or found[0]['contains_inline_assembly']!=(n==name):
            raise ValueError('lock CPU boundary '+n)
    chain=[(r['callee'],r['visible_type'])for r in spec['function_references']if r['caller']==name]
    if chain!=[(name+'_body','int (void)'),('__builtin_expect','long (long, long)')]:
        raise ValueError('lock C result control flow '+name)
    return dict(entry=name,calls=chain,source=spec['source_sha256'])

def verify_C_queue_entry(src,out,name):
    from c_type_introspection import parse_one
    if name not in ('native_ros_queue_move','native_ros_queue_remove','native_ros_timer_insert','native_ros_callback_insert'):
        raise ValueError('queue contract identity')
    cb=name=='native_ros_callback_insert'
    out.mkdir(parents=True,exist_ok=True)
    unit=parse_one((src/('ros_irq.c'if cb else 'ros_sync.c')).resolve(),out,False)
    link='struct native_ros_link *'
    arity=2 if name=='native_ros_queue_move' else 1
    expected={'return':link,'parameters':[link]*arity,'unspecified_parameters':False,'variadic':False}
    for n in (name,name+'_body'):
        matches=[f for f in unit['declarations']if f['name']==n and f['definition']]
        attrs=['NoInlineAttr','SectionAttr']+([]if cb and n==name else ['UsedAttr'])
        if len(matches)!=1 or matches[0]['signature']!=expected or matches[0]['noreturn']:
            raise ValueError('ROS queue entry signature '+n)
        if matches[0]['attributes']!=attrs or matches[0]['contains_inline_assembly']!=(n==name):
            raise ValueError('ROS queue C method '+n)
    calls=[(r['callee'],r['visible_type'])for r in unit['function_references']if r['caller']==name]
    if calls!=[(name+'_body','native_ros_link *('+', '.join(['native_ros_link *']*arity)+')')]:
        raise ValueError('ROS queue body target '+name)
    return dict(entry=name,calls=calls,source=unit['source_sha256'],typed_task_slot='saved_psr',offset=68)

def verify_C_schedule_entry(src,out):
    from c_type_introspection import parse_one
    out.mkdir(parents=True,exist_ok=True)
    ast=parse_one((src/'ros_scheduler.c').resolve(),out,False)
    name='native_ros_schedule'
    gate='native_ros_schedule_gate_body'
    calls=ast['function_references']
    if any(r['callee']==name for r in calls):
        raise ValueError('C schedule entry and callers must remain in separate translation units')
    chain=[(r['callee'],r['visible_type'])for r in calls if r['caller']==name]
    expected=[(gate,'int (void)')]+[('__builtin_unreachable','void (void) __attribute__((noreturn))')]*2
    if chain!=expected:raise ValueError('scheduler gate and terminals')
    for sym in (name,gate):
        rows=[d for d in ast['declarations']if d['name']==sym and d['definition']]
        sig={'return':'int','parameters':[],'unspecified_parameters':False,'variadic':False}
        attrs=['NoInlineAttr','SectionAttr']+(['UsedAttr']if sym==gate else [])
        if len(rows)!=1 or rows[0]['noreturn']or rows[0]['signature']!=sig or rows[0]['attributes']!=attrs:
            raise ValueError('scheduler C entry ABI '+sym)
        if rows[0]['contains_inline_assembly']!=(sym==name):raise ValueError('scheduler CPU partition '+sym)
    return dict(entry=name,calls=chain,source=ast['source_sha256'],separate_callers=True)

def restore_producer(code):
    marker='\nnative_ros_schedule_select:'
    if code.count(marker)!=1:raise ValueError('normal restore compiler entry')
    transfers=[];inline=False
    for line in code.split(marker,1)[1].splitlines():
        op=' '.join(line.partition(';')[0].split())
        if line.strip()==';APP':inline=True
        elif line.strip()==';NO_APP':inline=False
        elif op.startswith('.size'):break
        elif op and not op.endswith(':'):transfers.append((inline,op))
    handoff=(True,'ld.w %sp, %r8')
    if inline or transfers.count(handoff)!=2 or transfers[transfers.index(handoff):]!=[
        handoff,(False,'ld.w %r4, [%sp+0]'),(True,'add %sp, 1'),(True,'popn %r3'),(True,'reti'),
        handoff,(True,'popn %r1'),(True,'ld.w %alr, %r1'),(True,'ld.w %ahr, %r0'),
        (True,'popn %r15'),(True,'reti')]:
        raise ValueError('selected frame must restore result directly from active SP')


def verify_restore_producer(source,out):
    dst=Path(out)/'restore.s'
    subprocess.run([config.TOOLCHAIN/'clang.exe','--target=s1c33-none-elf','-Oz','-ffreestanding',
                    '-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding',
                    '-I',source.parent,'-S',source,'-o',dst],check=True)
    restore_producer(dst.read_text())


def verify_C_restore_entry(src,out):
    from c_type_introspection import parse_one
    out.mkdir(parents=True,exist_ok=True)
    ast=parse_one((src/'ros_scheduler.c').resolve(),out,False)
    name='native_ros_schedule_select'
    policy=name+'_body'
    calls=ast['function_references']
    if any(r['callee']==name for r in calls):
        raise ValueError('C context restore and callers must remain in separate translation units')
    chain=[(r['callee'],r['visible_type'])for r in calls if r['caller']==name]
    expected=[(policy,'native_addr32 (void)'),('__builtin_expect','long (long, long)'),
              ('__builtin_stack_address','void *(void)')]
    expected+=[('__builtin_unreachable','void (void) __attribute__((noreturn))')]
    if chain!=expected:raise ValueError('scheduler selection and terminals')
    verify_restore_producer(src/'ros_scheduler.c',out)
    for sym,ret in [(name,'int'),(policy,'unsigned int')]:
        rows=[d for d in ast['declarations']if d['name']==sym and d['definition']]
        sig={'return':ret,'parameters':[],'unspecified_parameters':False,'variadic':False}
        attrs=['NoInlineAttr','SectionAttr']+(['UsedAttr']if sym==policy else [])
        if len(rows)!=1 or rows[0]['noreturn']or rows[0]['signature']!=sig or rows[0]['attributes']!=attrs:
            raise ValueError('scheduler C restore ABI '+sym)
        if rows[0]['contains_inline_assembly']!=(sym==name):raise ValueError('scheduler CPU partition '+sym)
    return dict(entry=name,calls=chain,source=ast['source_sha256'],separate_callers=True)

def irq_choice_producer(code):
    marker='\nnative_ros_irq_finish:'
    if code.count(marker)!=1:raise ValueError('IRQ finish compiler entry')
    instructions=[];inline=False
    for line in code.split(marker,1)[1].splitlines():
        op=' '.join(line.partition(';')[0].split())
        if line.strip()==';APP':inline=True
        elif line.strip()==';NO_APP':inline=False
        elif op.startswith('.size'):break
        elif op and not op.endswith(':'):
            instructions.append((inline,re.sub(r'\.LBB[0-9]+_[0-9]+$','label',op)))
    ordinary=[op for hand,op in instructions if not hand]
    slot='native_ros_irq_stack'
    before=['ext '+slot+'@h','ext '+slot+'@m','ld.w %r6, '+slot+'@l','ld.w %r7, [%r6]']
    after=['ext 68','add %r7, %r7','ld.w [%r6], %r7']
    switch=[(False,op)for op in before]+[(True,'ld.w %sp, %r7')]+[(False,op)for op in after]
    if instructions[5:14]!=switch+[(True,'popn %r1')]:
        raise ValueError('IRQ stack pointer read and release around CPU SP switch')
    load='ld.w %r14, [%r14]'
    pair=['ld.w %r13, [%r14]','ext 4',load]
    if inline or ordinary!=['cmp %r4, 2','jrugt label','ld.w [%sp+0], %r4','ld.w %r13, %sp',
            *before,*after,'ld.w %r13, [%sp+0]','cmp %r13, 1','jreq label','cmp %r13, 2','jrne label',*pair,*pair,*pair]:
        raise ValueError('IRQ action comparisons and final R13/R14 loads must be compiled C operations')
    at=[i for i,(_,op) in enumerate(instructions)if op==load]
    if len(at)!=3:raise ValueError('IRQ terminal load count')
    for i,target in zip(at,('jp native_ros_schedule_select','pushn %r15','reti')):
        if instructions[i-2:i+2]!=[(False,op)for op in pair]+[(True,target)]:
            raise ValueError('IRQ register loads must be adjacent compiler operations before the CPU transfer')


def verify_C_irq_finish(src,out):
    from c_type_introspection import parse_one
    entry='native_ros_irq_finish'
    out.mkdir(parents=True,exist_ok=True)
    ast=parse_one((src/'ros_irq.c').resolve(),out,False)
    refs=ast['function_references']
    if any(r['callee']==entry for r in refs):raise ValueError('shared IRQ end may only be entered by JP')
    chain=[(r['callee'],r['visible_type'])for r in refs if r['caller']==entry]
    if chain!=[('__builtin_stack_address','void *(void)')]+[('__builtin_unreachable','void (void) __attribute__((noreturn))')]*4:
        raise ValueError('shared IRQ end requires the task SP and four terminal transfers')
    generated=out/'irq-end.s'
    subprocess.run([config.TOOLCHAIN/'clang.exe','--target=s1c33-none-elf','-Oz','-ffreestanding',
                    '-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding',
                    '-I',src,'-S',src/'ros_irq.c','-o',generated],check=True)
    irq_choice_producer(generated.read_text())
    rows=[r for r in ast['declarations']if r['name']==entry and r['definition']]
    sig={'return':'void','parameters':[],'unspecified_parameters':False,'variadic':False}
    if (len(rows)!=1 or rows[0]['signature']!=sig or rows[0]['storage']!='external' or
            rows[0]['attributes']!=['NoInlineAttr','SectionAttr'] or rows[0]['noreturn'] or
            not rows[0]['contains_inline_assembly']):raise ValueError('shared IRQ end ABI')
    return dict(entry=entry,source=ast['source_sha256'],registers=['R4','R5'],terminal='RETI or JP',C_calls=chain)

def verify_C_irq_mask(src,out,entry):
    from c_type_introspection import parse_one
    if entry not in ('native_ros_ret_int','native_ros_ret_tmr'):raise ValueError('IRQ exit entry')
    out.mkdir(parents=True,exist_ok=True)
    ast=parse_one((src/'ros_irq.c').resolve(),out,False)
    calls=ast['function_references']
    if any(r['callee']==entry for r in calls):raise ValueError('unexpected local IRQ handoff')
    chain=[(r['callee'],r['visible_type'])for r in calls if r['caller']==entry]
    if chain!=[(entry+'_body','irq_action (void)'),
               ('__builtin_unreachable','void (void) __attribute__((noreturn))')]:
        raise ValueError('IRQ handoff requires the C policy call and terminal transfer')
    for sym,ret in [(entry,'void'),(entry+'_body','unsigned long long')]:
        rows=[d for d in ast['declarations']if d['name']==sym and d['definition']]
        sig={'return':ret,'parameters':[],'unspecified_parameters':False,'variadic':False}
        attrs=['NoInlineAttr','SectionAttr']+([]if sym==entry else ['UsedAttr'])
        if len(rows)!=1 or rows[0]['noreturn']or rows[0]['signature']!=sig or rows[0]['attributes']!=attrs:
            raise ValueError('IRQ exit ABI '+sym)
        if rows[0]['contains_inline_assembly']!=(sym==entry):raise ValueError('IRQ exit CPU boundary '+sym)
    return dict(entry=entry,source=ast['source_sha256'],terminal_call=entry+'_body',C_calls=chain,transfer='native_ros_irq_finish')

def verify_C_clock_entry(src,out):
    from c_type_introspection import parse_one
    out.mkdir(parents=True,exist_ok=True)
    tree=parse_one((src/'ros_clock.c').resolve(),out,False)
    import clock_entry_audit as clock
    name=clock.ENTRY
    helper=clock.PART
    body=clock.BODY
    done=('__builtin_unreachable','void (void) __attribute__((noreturn))')
    refs=tree['function_references']
    if any(r['callee']==helper for r in refs):raise ValueError('reference to private clock transfer')
    def calls(n):
        return [(r['callee'],r['visible_type'])for r in refs if r['caller']==n]
    if calls(name)!=[done] or calls(helper)!=[(body,'void (void)'),done]:
        raise ValueError('clock C call chain')
    sig={'return':'void','parameters':[],'unspecified_parameters':False,'variadic':False}
    for fn in (name,helper,body):
        decl=[d for d in tree['declarations']if d['name']==fn and d['definition']]
        attrs=['NoInlineAttr','SectionAttr']+(['UsedAttr']if fn!=name else [])
        if (len(decl)!=1 or decl[0]['noreturn']or decl[0]['signature']!=sig or
                decl[0]['storage']!=('static' if fn==helper else 'external') or
                decl[0]['attributes']!=attrs or decl[0]['contains_inline_assembly']!=(fn!=body)):
            raise ValueError('clock C entry or body contract: '+fn)
    emitted=clock.producer(src/'ros_clock.c',out,config.TOOLCHAIN)
    return dict(entry=name,local=helper,calls=calls(helper),source=tree['source_sha256'],signature=sig,producers=emitted)

def irq_bank_producer(code):
    # The original SP is valid only before the bank switch. Check
    # compiler ownership and live SP operands independently of the
    # linked opcode check, which also covers the rest of the routine.
    marker='\nnative_ros_ent_int:'
    if code.count(marker)!=1:raise ValueError('IRQ bank compiler entry')
    rows=[];inline=False
    for line in code.split(marker,1)[1].splitlines():
        op=' '.join(line.partition(';')[0].split())
        if line.strip()==';APP':inline=True
        elif line.strip()==';NO_APP':inline=False
        elif op.startswith('.size'):break
        elif op and not op.endswith(':'):rows.append((inline,op))
    if inline or rows[:18]!=[
        (False,'pushn %r1'),(False,'ld.w %r1, %sp'),(False,'ext 70'),
        (False,'ext 1656'),(False,'ld.w %r0, 12'),(False,'ld.w %r0, [%r0]'),
        (True,'ld.w %sp, %r0'),(True,'pushn %r14'),(True,'ld.w %r2, %r1'),
        (False,'ld.w %r0, [%r1]'),(False,'ld.w [%sp+0], %r0'),
        (False,'ext 4'),(False,'ld.w %r1, [%r1]'),(False,'ld.w [%sp+1], %r1'),
        (True,'ld.w %r0, %ahr'),(True,'ld.w %r1, %alr'),(True,'pushn %r1'),
        (False,'ext native_ros_irq_stack@h')]:
        raise ValueError('IRQ bank requires two C reads from the interrupted pair and two C stores to the switched SP')


def verify_IRQ_bank_producer(source,out):
    dst=Path(out)/'irq-bank.s'
    subprocess.run([config.TOOLCHAIN/'clang.exe','--target=s1c33-none-elf','-Oz','-ffreestanding',
                    '-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding',
                    '-I',source.parent,'-S',source,'-o',dst],check=True)
    irq_bank_producer(dst.read_text())


def verify_C_irq_stack_entry(src,out):
    from c_type_introspection import parse_one
    out.mkdir(parents=True,exist_ok=True)
    ast=parse_one((src/'ros_clock.c').resolve(),out,False)
    name='native_ros_ent_int';calls=ast['function_references']
    if any(r['callee']==name for r in calls):raise ValueError('unexpected local interrupt caller')
    chain=[(r['callee'],r['visible_type'])for r in calls if r['caller']==name]
    expected=[('__builtin_stack_address','void *(void)'),('__builtin_stack_address','void *(void)'),
              (name+'_body','unsigned int (void)'),
              ('__builtin_unreachable','void (void) __attribute__((noreturn))')]
    if chain!=expected:raise ValueError('IRQ entry requires interrupted SP, IRQ SP, C depth handler, CPU return')
    verify_IRQ_bank_producer(src/'ros_clock.c',out)
    for sym,ret in [(name,'void'),(name+'_body','unsigned int')]:
        rows=[d for d in ast['declarations']if d['name']==sym and d['definition']]
        sig={'return':ret,'parameters':[],'unspecified_parameters':False,'variadic':False}
        attrs=['NoInlineAttr','SectionAttr']+([]if sym==name else ['UsedAttr'])
        if len(rows)!=1 or rows[0]['noreturn']or rows[0]['signature']!=sig or rows[0]['attributes']!=attrs:
            raise ValueError('IRQ entry ABI '+sym)
        if rows[0]['contains_inline_assembly']!=(name==sym):raise ValueError('IRQ entry CPU partition '+sym)
    return dict(entry=name,calls=chain,source=ast['source_sha256'],separate_callers=True)

def reset_producer(code):
    # Validate the producers as well as the linked bytes. The reserved R15
    # must remain intact until IE is clear and the old R0 has been restored.
    from iram_wake import instruction_owners
    actual=instruction_owners(code,'native_system_ResetEntry')
    if actual!=[
        (False,'pushn %r0'),(True,'ld.w %r0, %psr'),(False,'and %r0, -17'),
        (True,'ld.w %psr, %r0'),(True,'popn %r0'),
        (False,'ext 254'),(False,'ld.w %r15, 0'),(True,'ld.w %sp, %r15'),
        (False,'ld.w %r15, 0'),(True,'ld.w %psr, %r15'),
        (True,'ext 0'),(True,'ext 0'),(True,'ld.w %r15, 0')]:
        raise ValueError('reset C stack setup and CPU transfer order')
    return dict(C_words=[i for i,(inline,_)in enumerate(actual)if not inline],
                CPU_words=[i for i,(inline,_)in enumerate(actual)if inline])


def verify_C_reset_mask(src,out):
    from c_type_introspection import parse_one
    out.mkdir(parents=True,exist_ok=True)
    ast=parse_one((src/'system_bootstrap.c').resolve(),out,False)
    name='native_system_ResetEntry'
    chain=[(r['callee'],r['visible_type'])for r in ast['function_references']if r['caller']==name]
    if chain!=[('__builtin_unreachable','void (void) __attribute__((noreturn))')]:
        raise ValueError('reset cannot call into old stack')
    for sym in (name,name+'_body'):
        rows=[d for d in ast['declarations']if d['name']==sym and d['definition']]
        sig={'return':'void','parameters':[],'unspecified_parameters':False,'variadic':False}
        if len(rows)!=1 or not rows[0]['noreturn']or rows[0]['signature']!=sig:
            raise ValueError('reset signature '+sym)
        if rows[0]['attributes']!=['NoInlineAttr','SectionAttr','UsedAttr'] or rows[0]['contains_inline_assembly']!=(name==sym):
            raise ValueError('reset CPU boundary '+sym)
    source=src/'system_bootstrap.c'
    code=subprocess.check_output([config.TOOLCHAIN/'clang.exe','--target=s1c33-none-elf',
        '-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror',
        '-Wno-invalid-source-encoding','-I',source.parent,'-S',source,'-o','-'],text=True)
    return dict(entry=name,source=ast['source_sha256'],terminal_no_return=True,
                producers=reset_producer(code))

def verify_C_context_save(src,out):
    from c_type_introspection import parse_one
    out.mkdir(parents=True,exist_ok=True)
    ast=parse_one((src/'ros_scheduler.c').resolve(),out,False)
    entry='native_ros_schedule_save_context'
    chain=[(r['callee'],r['visible_type'])for r in ast['function_references']if r['caller']==entry]
    expected=[(entry+'_body','void (native_addr32)'),('__builtin_stack_address','void *(void)'),
              ('__builtin_unreachable','void (void) __attribute__((noreturn))')]
    if chain!=expected:raise ValueError('context save C call chain')
    for name,ret,params in [(entry,'int',[]),(entry+'_body','void',['unsigned int'])]:
        rows=[r for r in ast['declarations']if r['name']==name and r['definition']]
        sig={'return':ret,'parameters':params,'unspecified_parameters':False,'variadic':False}
        if len(rows)!=1 or rows[0]['noreturn']or rows[0]['signature']!=sig:raise ValueError('context save ABI '+name)
        attrs=['NoInlineAttr','SectionAttr']+([]if name==entry else ['UsedAttr'])
        if rows[0]['attributes']!=attrs or rows[0]['contains_inline_assembly']!=(name==entry):
            raise ValueError('context save CPU boundary '+name)
    return dict(entry=entry,calls=chain,source=ast['source_sha256'],final_JP='native_ros_schedule_select')

def verified_C_service_types(spec,src,out):
    from c_type_introspection import parse_one
    out.mkdir(parents=True,exist_ok=True)
    units={};contracts={}
    for f in spec['functions']:
        kind=f.get('cpu_boundary',{}).get('kind')
        if kind not in ('service_reti','service_reti_arg5'):continue
        fifth=kind=='service_reti_arg5'
        path=src/f['source']
        if path not in units:units[path]=parse_one(path.resolve(),out,False)
        tree=units[path];name=f['name'];callee=name+'_body'
        if f['cpu_boundary'].get('body')!=callee:
            raise ValueError('incorrect C service target '+name)
        def declaration(symbol):
            rows=[d for d in tree['declarations']if d['name']==symbol and d['definition']]
            if len(rows)!=1:raise ValueError('service definition '+symbol)
            return rows[0]
        wrapper=declaration(name);body=declaration(callee)
        sig=wrapper['signature'];parameters=sig['parameters']
        ret='void' if name=='native_ros_ext_tsk'else'int'
        if fifth:
            if (name!='native_ros_twai_flg' or parameters!=['volatile unsigned int *','int','unsigned int','unsigned int','int'] or
                    wrapper['raw_type']!='int (volatile unsigned int *, int, unsigned int, unsigned int, volatile int)'):
                raise ValueError('expected volatile fifth timeout at the flag-wait boundary')
        if (sig['return']!=ret or sig['variadic'] or sig['unspecified_parameters'] or (not fifth and len(parameters)>4) or
                body['signature']!={**sig,'return':'int'} or wrapper['noreturn'] or body['noreturn']):
            raise ValueError('service return or argument type '+name)
        attrs=['NoInlineAttr','SectionAttr']
        exported=f['source']=='ros_message_buffers.c'
        if (wrapper['attributes']!=attrs+(['UsedAttr']if exported else[]) or
                body['attributes']!=attrs+['UsedAttr'] or
                not wrapper['contains_inline_assembly'] or body['contains_inline_assembly']):
            raise ValueError('service frame attributes '+name)
        calls=[(r['callee'],r['visible_type'])for r in tree['function_references']if r['caller']==name]
        if calls!=[(callee,body['raw_type'])]:raise ValueError('unexpected service call '+name)
        contracts[name]=dict(source=tree['source_sha256'],signature=sig,call=calls[0],ABI='registers and stack timeout, PSR and RETI'if fifth else'register arguments, PSR and RETI')
    return contracts

def build(out):
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
    built=ROOT/'firmware-rebuild/build/system-linked';receipt=json.loads((built/'system-C-build-validation.json').read_text())
    profile=ROOT/'firmware-rebuild/profiles/system-c-recovery-9288s.json';spec=json.loads(profile.read_text())
    assert sha(built/'kernel-system-C.bin')==receipt['output_sha256']and sha(profile)==receipt['C_profile_sha256']
    for name,digest in receipt['C_headers_sha256'].items():assert sha(flat_sources(ROOT/'firmware-rebuild/src')/name)==digest
    for name,digest in receipt.get('C_data_sources_sha256',{}).items():assert sha(flat_sources(ROOT/'firmware-rebuild/src')/name)==digest
    usage={};object_proofs={}
    from concurrent.futures import ThreadPoolExecutor
    files=sorted({f['source']for f in spec['functions']})
    if len({Path(f).stem.casefold()for f in files})!=len(files):
        raise ValueError('duplicate object path in stack audit')
    from iram_idle import compile_options as idle_options
    def compile_stack(filename):
        source=flat_sources(ROOT/'firmware-rebuild/src')/filename;assert sha(source)==receipt['C_sources_sha256'][filename]
        obj=out/(source.stem+'.o')
        subprocess.run([str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin',
            '-fno-stack-protector','-fstack-usage',*idle_options(source),'-I',str(source.parent),'-c',str(source),'-o',str(obj)],check=True)
        assert obj.read_bytes()==(built/'C'/obj.name).read_bytes(),'stack-report compilation changed object: '+filename
        return obj,sha(obj)
    # Emit private object and stack reports in parallel. Consume in source order
    # so the audit and duplicate local-name resolution stay deterministic.
    with ThreadPoolExecutor(max_workers=6) as workers:
        compiled=list(workers.map(compile_stack,files))
    for filename,(obj,digest) in zip(files,compiled):
        object_proofs[filename]=digest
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
    noreturn=verified_noreturn_providers(spec,flat_sources(ROOT/'firmware-rebuild/src'),out/'noreturn-C-types')
    USB_types=verified_USB_CPU_C_types(spec,flat_sources(ROOT/'firmware-rebuild/src'),out/'USB-CPU-C-types')
    import soft_entry_audit
    soft_types=soft_entry_audit.verify_sources(spec,flat_sources(ROOT/'firmware-rebuild/src'),out/'soft-entry-types',config.TOOLCHAIN)
    soft_parts=soft_entry_audit.verify_link(spec,built/'C/C-probe.elf',config.TOOLCHAIN)
    service_types=verified_C_service_types(spec,flat_sources(ROOT/'firmware-rebuild/src'),out/'service-types')
    CPU_only_types=verified_CPU_only_C_types(spec,flat_sources(ROOT/'firmware-rebuild/src'),out/'CPU-only-C-types')
    glyph_types=verified_glyph_C_types(spec,flat_sources(ROOT/'firmware-rebuild/src'),out/'glyph-GPR-C-types')
    layout_types=verified_text_layout_C_types(spec,flat_sources(ROOT/'firmware-rebuild/src'),out/'text-layout-CPU-C-types')
    dict_layout_types=verified_dict_layout_C_types(spec,flat_sources(ROOT/'firmware-rebuild/src'),out/'dict-layout-CPU-C-types')
    dict_R2_types=verified_dict_R2_C_types(spec,flat_sources(ROOT/'firmware-rebuild/src'),out/'dict-R2-CPU-C-types')
    dict_selection_types=verified_dict_selection_C_types(spec,flat_sources(ROOT/'firmware-rebuild/src'),out/'dict-selection-CPU-C-types')
    skin_types=verified_skin_image_C_types(spec,flat_sources(ROOT/'firmware-rebuild/src'),out/'skin-image-CPU-C-types')
    display_types=verified_display_C_types(spec,flat_sources(ROOT/'firmware-rebuild/src'),out/'display-CPU-C-types')
    from uart_write_audit import validate_types as validate_uart_write_types,validate_body as validate_uart_write_body
    uart_types=validate_uart_write_types(spec,flat_sources(ROOT/'firmware-rebuild/src'),out/'UART-write-C-types')
    noreturn_targets={targets[name]for name in noreturn}
    body=(built/'kernel-system-C.bin').read_bytes()[64:]
    import media_sections as ms
    # Regions retain their historical ledger indices, not address order.
    # Each function must still be fully within its own named region below.
    assert ms.ORIGIN==min(a for a,z,*_ in ms.REGIONS) and ms.ORIGIN==0x20169d6
    memory=Image(body,0x2000000,ms.ORIGIN,0x2000000+len(body),op);rows=[]
    speech_pair={}
    launcher_power_types=verified_launcher_power(spec,flat_sources(ROOT/'firmware-rebuild/src'),out/'launcher-power-C-types',memory,targets)
    speech_types=verified_dictionary_speech(spec,flat_sources(ROOT/'firmware-rebuild/src'),out/'dictionary-speech-C-types',memory,targets)
    for f in spec['functions']:
        name=f['name'];entry,size=sections['.c_'+name]
        import iram_idle as idle
        import iram_speech as speech
        import iram_power as power
        import prefix_hardware as early
        if name in early.REGIONS:
            if (entry,size)!=(early.REGIONS[name][0],early.REGIONS[name][2]):raise ValueError('fixed ROM section')
        elif name==power.NAME:
            if (entry,size)!=(power.VMA,power.SIZE):raise ValueError('wrong power section extent')
        elif name==idle.NAME:
            if (entry,size)!=(idle.VMA,idle.SIZE):raise ValueError('wrong boot IRAM stack extent')
        elif name in power.wake.REGIONS:
            if (entry,size)!=(power.wake.REGIONS[name][0],power.wake.REGIONS[name][2]):raise ValueError('wrong wake section')
        elif name in speech.REGIONS:
            if (entry,size)!=(speech.REGIONS[name][0],speech.REGIONS[name][2]):raise ValueError('wrong speech section')
        elif entry<0x2396000:
            i=ms.owner(entry)
            assert i is not None and name in ms.names(i) and ms.owner(entry+size-1)==i
            assert not f.get('cpu_boundary')
        else:assert all(name not in ms.names(i) for i in range(len(ms.REGIONS)))
        row={'name':name,'source':f['source'],'address':hex(entry),'code_section_bytes':size,**usage[name]}
        if name in early.REGIONS:
            if f.get('cpu_boundary') and CPU_body_provider(f,spec['functions'])is not None:raise ValueError('unexpected prefix frame')
            row.update(early.audit_stack(name,spec,flat_sources(ROOT/'firmware-rebuild/src'),out/'ROM-prefix-types',built,memory.body,op,targets))
        elif name in power.wake.REGIONS:
            if CPU_body_provider(f,spec['functions'])is not None:raise ValueError('extra wake body')
            row.update(power.wake.audit_stack(name,spec,flat_sources(ROOT/'firmware-rebuild/src'),out/'wake-types',built,memory.body,op,targets))
        elif speech.cpu_operation(f):
            if CPU_body_provider(f,spec['functions']) is not None:raise ValueError('extra speech CPU body')
            row.update(speech.audit_stack(name,spec,flat_sources(ROOT/'firmware-rebuild/src'),out/'speech-IRAM-types',built,memory.body,op,targets,speech_pair))
        elif f.get('cpu_boundary'):
            boundary=f['cpu_boundary'];body_name=CPU_body_provider(f,spec['functions'])
            if body_name is None:
                row.update(cpu_boundary(memory,entry,entry+size,boundary['kind'],None,targets))
                if boundary['kind'] in ('usb_ie_set','usb_ie_clear') and (
                        row['compiler_reported_local_bytes'] or row['machine_own_frame_max_bytes']!=4):
                    raise ValueError('unexpected IE stack or R0 save')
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
                row['C_body_call_return_PC_bytes']=0 if boundary['kind'] in ('glyph_implicit_gpr_arguments','dict_selection_saved_kind','dict_related_saved_line','dict_text_saved_kind','cold_reset')else 4
                if boundary['kind']in ('service_reti','service_reti_arg5'):
                    frame_bytes=8 if boundary['kind']=='service_reti_arg5'else 4
                    if row['compiler_reported_local_bytes']!=frame_bytes or row['machine_own_frame_max_bytes']!=frame_bytes:
                        raise ValueError('unexpected service PSR stack '+name)
                    row['verified_C_service_type']=service_types[name]
                if boundary['kind'] in ('soft_register_frame','integer_divmod_signed_registers','integer_divmod_unsigned_registers'):
                    helper=soft_parts[name]['local_continuation']
                    zero={'compiler_reported_local_bytes':0,'compiler_kind':'static'}
                    signed_or_unsigned=boundary['kind']!='soft_register_frame'
                    extent=76 if signed_or_unsigned else 72
                    if usage[name]!=zero or usage[helper]!=zero or row['machine_own_frame_max_bytes']!=extent:
                        raise ValueError('unexpected stack space in CPU register bridge '+name)
                    label='verified_C_integer_entry' if signed_or_unsigned else 'verified_C_soft_entry'
                    row[label]=dict(symbols=soft_parts[name],producer=soft_types[name],
                                                      continuation_usage=usage[helper])
                if boundary['kind']=='system_start':
                    if name!='native_ros_sys_sta'or row['compiler_reported_local_bytes']or row['machine_own_frame_max_bytes']:
                        raise ValueError('first dispatch must capture unmodified entry SP')
                    row['verified_C_first_dispatch']=verified_C_first_dispatch(flat_sources(ROOT/'firmware-rebuild/src'),out/'first-dispatch-types')
                if boundary['kind']in ('cpu_lock','cpu_unlock'):
                    if row['compiler_reported_local_bytes']or row['machine_own_frame_max_bytes']:
                        raise ValueError('unexpected CPU lock stack')
                    row['verified_C_lock_entry']=verify_C_lock_entry(flat_sources(ROOT/'firmware-rebuild/src'),out/'cpu-lock-types',name)
                if boundary['kind']=='queue_psr':
                    if row['compiler_reported_local_bytes']or row['machine_own_frame_max_bytes']:
                        raise ValueError('unexpected ROS queue stack')
                    row['verified_C_queue_entry']=verify_C_queue_entry(flat_sources(ROOT/'firmware-rebuild/src'),out/'queue-types',name)
                if boundary['kind']=='schedule_entry':
                    if name!='native_ros_schedule'or row['compiler_reported_local_bytes']!=4 or row['machine_own_frame_max_bytes']!=24:
                        raise ValueError('C schedule PSR slot or register frame')
                    row['verified_C_schedule_entry']=verify_C_schedule_entry(flat_sources(ROOT/'firmware-rebuild/src'),out/'schedule-types')
                if boundary['kind']=='schedule_restore':
                    if name!='native_ros_schedule_select'or row['compiler_reported_local_bytes'] or row['machine_own_frame_max_bytes']:
                        raise ValueError('scheduler C restore requires no prologue')
                    row['verified_C_restore_entry']=verify_C_restore_entry(flat_sources(ROOT/'firmware-rebuild/src'),out/'restore-types')
                if boundary['kind']=='irq_entry':
                    if body_name!=name+'_body'or row['compiler_reported_local_bytes']or row['machine_own_frame_max_bytes']!=4:
                        raise ValueError('IRQ return handoff can only save R0')
                    row['verified_C_irq_mask']=verify_C_irq_mask(flat_sources(ROOT/'firmware-rebuild/src'),out/'irq-mask-types',name)
                if boundary['kind']=='clock_psr':
                    if (name!='native_ros_sys_clk' or body_name!=name+'_body' or
                            row['compiler_reported_local_bytes'] or row['machine_own_frame_max_bytes']!=28):
                        raise ValueError('clock entry must keep only R0 through R5 and PSR')
                    import clock_entry_audit as clock
                    zero={'compiler_reported_local_bytes':0,'compiler_kind':'static'}
                    if usage[clock.PART]!=zero or usage[name]!=zero:
                        raise ValueError('clock PSR transfer stack usage')
                    links=[clock.layout(p.read_bytes()) for p in (built/'C/C-probe.elf',built/'system-C.elf')]
                    if links[0]!=links[1] or int(links[0]['public_entry'],16)!=entry:
                        raise ValueError('clock bridge placement mismatch')
                    row['clock_symbols']=links[0]
                    row['verified_C_clock_entry']=verify_C_clock_entry(flat_sources(ROOT/'firmware-rebuild/src'),out/'clock-entry-types')
                if boundary['kind']=='irq_enter':
                    if name!='native_ros_ent_int'or row['compiler_reported_local_bytes']or row['machine_own_frame_max_bytes']!=68:
                        raise ValueError('IRQ stack handoff cannot use a local frame')
                    row['verified_C_irq_stack_entry']=verify_C_irq_stack_entry(flat_sources(ROOT/'firmware-rebuild/src'),out/'irq-stack-types')
                if boundary['kind']=='schedule_save':
                    if name!='native_ros_schedule_save_context'or row['compiler_reported_local_bytes']or row['machine_own_frame_max_bytes']:
                        raise ValueError('context save entry can have no prologue')
                    row['verified_C_context_save']=verify_C_context_save(flat_sources(ROOT/'firmware-rebuild/src'),out/'save-context-types')
                if boundary['kind']=='launcher_power_handoff':
                    import launcher_power_transfer as handoff
                    zero={'compiler_reported_local_bytes':0,'compiler_kind':'static'}
                    if (usage[name]!=zero or usage[handoff.COPY]!=zero or handoff.PREP in usage or handoff.STAGE in usage):
                        raise ValueError('unexpected power frame or SP displacement')
                    row['verified_launcher_power_C_types']=launcher_power_types
                    row['verified_launcher_power_transfer']=handoff.inspect((built/'C/C-probe.elf').read_bytes())
                if boundary['kind']=='uart_write_irq_handoff':
                    if row['compiler_reported_local_bytes']!=4 or row['machine_own_frame_max_bytes']!=8:
                        raise ValueError('UART output pointer or R0 slot mismatch')
                    row['verified_UART_write_types']=uart_types
                    row['compiled_C_body'].update(validate_uart_write_body(memory,body,body_size,targets))
                if boundary['kind']=='glyph_implicit_gpr_arguments':row['verified_glyph_actual_C_types']=glyph_types
                if boundary['kind']=='text_layout_prior_output':row['verified_text_layout_actual_C_types']=layout_types
                if boundary['kind']=='dict_layout_prior_output':row['verified_dict_layout_actual_C_types']=dict_layout_types
                if boundary['kind'] in dict_R2_types:row['verified_dict_R2_actual_C_types']=dict_R2_types[boundary['kind']]
                if boundary['kind']=='dict_selection_saved_kind':row['verified_dict_selection_actual_C_types']=dict_selection_types
                if boundary['kind']=='skin_image_implicit_arguments':row['verified_skin_image_actual_C_types']=skin_types
                if name in ('native_uart_ErrorIRQ','native_timer_KeyWakeIRQ','native_timer_TickIRQ'):
                    if (row['compiler_reported_local_bytes']!=8 or row['machine_own_frame_max_bytes']!=8
                            or row['compiler_kind']!='static' or row['C_IRQ_pair_bytes']!=10
                            or row['CPU_assembly_bytes']!=4 or row['C_IRQ_call_bytes']!=6):
                        raise ValueError('IRQ pair must use exactly two compiler-owned words')
                if boundary['kind'] in ('uart_error_reti','uart_receive_ros','uart_transmit_ros'):
                    from typed_uart_vectors import validate_body as validate_uart_irq_body
                    row['compiled_C_body'].update(validate_uart_irq_body(memory,body,body_size,boundary['kind'],targets))
                import typed_timer_vectors as timer
                if boundary['kind'] in timer.KINDS.values():
                    proof=timer.validate_body(memory,body,body_size,boundary['kind'],targets)
                    if proof['expected_C_body_stack_bytes']!=row['compiled_C_body']['machine_own_frame_max_bytes']:
                        raise ValueError('timer body stack changed')
                    row['compiled_C_body'].update(proof)
                if boundary['kind']=='display_full_register_frame':
                    row['boot_compatibility_copy']=idle.rotation.audit(built,memory.body,op)
                    row['compiled_C_body'].update(display_body_policy(memory,body,body+body_size));row['verified_display_actual_C_types']=display_types
        elif name==power.NAME:
            row.update(power.audit_stack(spec,flat_sources(ROOT/'firmware-rebuild/src'),out/'power-C-types',built,memory.body,op,targets))
        elif name in speech.REGIONS:
            row.update(speech.audit_stack(name,spec,flat_sources(ROOT/'firmware-rebuild/src'),out/'speech-IRAM-types',built,memory.body,op,targets,speech_pair))
        elif name==idle.NAME:
            row.update(idle.audit_stack(spec,flat_sources(ROOT/'firmware-rebuild/src'),out/'idle-C-types',built,memory.body,op,targets))
        else:
            tracing='native_heap_TraceStart'in targets and name in ('native_runtime_malloc','native_runtime_calloc','native_runtime_realloc')
            row.update(own_frame(memory,entry,entry+size,noreturn_targets=noreturn_targets,allow_closed_loops=name in noreturn,
                                 trace_record=targets['native_heap_TraceRecord'] if tracing else None))
        assert row['compiler_kind']=='static'
        if name=='native_dictionary_PlayCompressedWord':
            if size!=292:raise ValueError('dictionary speech ordinary C section size')
            row['verified_dictionary_speech']=speech_types
        row['machine_frame_above_compiler_report_bytes']=row['machine_own_frame_max_bytes']-row['compiler_reported_local_bytes']
        if name in ('native_system_StartTasks','native_system_IdleTask'):
            if row['machine_own_frame_max_bytes']:raise ValueError('unexpected task/IRQ stack displacement')
        if name=='native_system_ResetEntry':
            if (row['compiler_reported_local_bytes'] or row['machine_own_frame_max_bytes']!=4
                    or row['C_reset_mask_bytes']!=4 or row['C_reset_setup_bytes']!=6 or row['CPU_assembly_bytes']!=16):
                raise ValueError('unexpected reset prologue')
            row['verified_C_reset_mask']=verify_C_reset_mask(flat_sources(ROOT/'firmware-rebuild/src'),out/'reset-types')
            if name not in noreturn or row['compiled_C_body']['machine_own_frame_max_bytes']:
                raise ValueError('reset body must hand off with original SP')
        rows.append(row)
    support=[]
    for f in spec.get('cpu_support',[]):
        entry,size=sections[f['section']]
        if f['kind']=='dictionary_speech_frame':
            import dictionary_pcm_transfer as pcm
            zero={'compiler_reported_local_bytes':0,'compiler_kind':'static'}
            if usage[pcm.GATE]!=zero or pcm.CONT in usage:
                raise ValueError('unexpected caller or IRAM stack displacement')
            speech_types['private_link']=pcm.verify_link(spec,built/'C/C-probe.elf')
        support.append({'name':f['name'],'source':f['source'],'address':hex(entry),'code_section_bytes':size,
            **usage[f['name']],**cpu_boundary(memory,entry,entry+size,f['kind'],None,targets)})
        if f['kind']=='irq_finish':
            if f['name']!='native_ros_irq_finish' or usage[f['name']]!={'compiler_reported_local_bytes':0,'compiler_kind':'static'}:
                raise ValueError('unexpected shared IRQ entry or compiler prologue')
            support[-1]['verified_C_irq_finish']=verify_C_irq_finish(flat_sources(ROOT/'firmware-rebuild/src'),out/'irq-finish-types')
    report={'result':'PASS','kernel_sha256':receipt['output_sha256'],'profile_sha256':sha(profile),
        'clang_sha256':sha(config.TOOLCHAIN/'clang.exe'),'C_functions_audited':len(rows),
        'stack_report_objects_identical_to_linked_objects':True,'object_sha256':object_proofs,
        'entries_with_CPU_assembly_boundary':sum('CPU_assembly_bytes'in r for r in rows),
        'entries_with_C_ROS_frame':sum('C_ROS_entry_bytes'in r for r in rows),
        'entries_with_C_USB_IRQ_call':sum('C_USB_IRQ_call_bytes'in r for r in rows),
        'C_USB_IRQ_call_bytes':sum(r.get('C_USB_IRQ_call_bytes',0)for r in rows),
        'entries_with_C_IRQ_call':sum('C_IRQ_call_bytes'in r for r in rows),
        'C_IRQ_call_bytes':sum(r.get('C_IRQ_call_bytes',0)for r in rows),
        'C_IRQ_pair_bytes':sum(r.get('C_IRQ_pair_bytes',0)for r in rows),
        'C_ROS_entry_bytes':sum(r.get('C_ROS_entry_bytes',0)for r in rows),
        'C_dispatch_entry_bytes':sum(r.get('C_dispatch_entry_bytes',0)for r in rows),
        'C_lock_entry_bytes':sum(r.get('C_lock_entry_bytes',0)for r in rows),
        'C_service_entry_bytes':sum(r.get('C_service_entry_bytes',0)for r in rows),
        'C_service_unused_epilogue_bytes':sum(r.get('C_service_unused_epilogue_bytes',0)for r in rows),
        'C_integer_entry_bytes':sum(r.get('C_integer_entry_bytes',0)for r in rows),
        'C_soft_entry_bytes':sum(r.get('C_soft_entry_bytes',0)for r in rows),
        'C_queue_entry_bytes':sum(r.get('C_queue_entry_bytes',0)for r in rows),
        'C_schedule_entry_bytes':sum(r.get('C_schedule_entry_bytes',0)for r in rows),
        'C_restore_entry_bytes':sum(r.get('C_restore_entry_bytes',0)for r in rows),
        'C_irq_mask_entry_bytes':sum(r.get('C_irq_mask_entry_bytes',0)for r in rows),
        'C_irq_policy_call_bytes':sum(r.get('C_irq_policy_call_bytes',0)for r in rows),
        'C_irq_stack_entry_bytes':sum(r.get('C_irq_stack_entry_bytes',0)for r in rows),
        'C_fault_entry_bytes':sum(r.get('C_fault_entry_bytes',0)for r in rows),
        'C_USB_task_mask_bytes':sum(r.get('C_USB_task_mask_bytes',0)for r in rows),
        'C_USB_task_call_bytes':sum(r.get('C_USB_task_call_bytes',0)for r in rows),
        'C_reset_mask_bytes':sum(r.get('C_reset_mask_bytes',0)for r in rows),
        'C_reset_setup_bytes':sum(r.get('C_reset_setup_bytes',0)for r in rows),
        'C_UART_write_entry_bytes':sum(r.get('C_UART_write_entry_bytes',0)for r in rows),
        'C_save_entry_bytes':sum(r.get('C_save_entry_bytes',0)for r in rows),
        'C_halt_return_bytes':sum(r.get('C_halt_return_bytes',0)for r in rows),
        'C_IE_entry_bytes':sum(r.get('C_IE_entry_bytes',0)for r in rows),
        'entries_with_necessary_CPU_assembly_only':sum(r.get('CPU_assembly_only_no_C_body',False)for r in rows),
        'C_power_call_bytes':sum(r.get('C_power_call_bytes',0)for r in rows),
        'C_power_setup_bytes':sum(r.get('C_power_setup_bytes',0)for r in rows),
        'C_layout_entry_bytes':sum(r.get('C_layout_entry_bytes',0)for r in rows),
        'C_skin_entry_bytes':sum(r.get('C_skin_entry_bytes',0)for r in rows),
        'C_display_entry_bytes':sum(r.get('C_display_entry_bytes',0)for r in rows),
        'C_clock_entry_bytes':sum(r.get('C_clock_entry_bytes',0)for r in rows),
        'CPU_support_audited':support,
        'C_irq_finish_choice_bytes':sum(r.get('C_irq_finish_choice_bytes',0)for r in support),
        'C_irq_frame_release_bytes':sum(r.get('C_irq_frame_release_bytes',0)for r in support),
        'C_irq_terminal_load_bytes':sum(r.get('C_irq_terminal_load_bytes',0)for r in support),
        'C_irq_action_word_bytes':sum(r.get('C_irq_action_word_bytes',0)for r in support),
        'C_speech_call_bytes':sum(r.get('C_speech_call_bytes',0)for r in support),
        'C_speech_count_store_bytes':sum(r.get('C_speech_count_store_bytes',0)for r in support),
        'C_speech_stack_address_bytes':sum(r.get('C_speech_stack_address_bytes',0)for r in support),
        'C_speech_return_bytes':sum(r.get('C_speech_return_bytes',0)for r in support),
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
