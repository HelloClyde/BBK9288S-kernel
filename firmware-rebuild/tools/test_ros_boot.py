"""Original/C cold reset through task initialization and first dispatch.

No NAND, task/queue/scheduler or context fixtures. Observe real create/start
calls, stop before sys_sta, compare all TCBs/initial frames with only the
explicit Task3 USBTask code identity, then execute the real first dispatch
and check restored registers. This bounded pre-app boot
test is not a whole-system cold-start stability or hardware acceptance claim.
"""
from pathlib import Path
import argparse,copy,json,struct,subprocess
from test_c_recovery import Guest,ROOT,config
from c33_assembly import sha,symbols as elf_symbols
from c33_link_relocations import repair
TASK_ROOT=0x231a2c8;CURRENT=0x2319df8;STATUS=0x2319e01;IRQ_SP=0x2319e0c;READY=0x2319e18
ORIGINAL={'native_ros_vcre_tsk':0x2092c36,'native_ros_sta_tsk':0x20938e2,'native_ros_sys_sta':0x20930f6,
    'native_ros_schedule_select':0x2094ed2,'native_ros_ext_tsk':0x20939a6}
PROBE=0x27b2000;MARK=0x2743a00;TEST_TOP=0x2746000
USB_TASK_ORIGINAL=0x20832bc;USB_TASK_ID=3;USB_TASK_TCB_ENTRY=72*USB_TASK_ID+24


def validated_task3_usb_identity(symbols,image_bytes):
    """Accept one named C provider identity, bound to the checked image metadata."""
    target=symbols.get('native_usb_task',USB_TASK_ORIGINAL)
    if target==USB_TASK_ORIGINAL:return None
    assert 0x2396000<=target<0x2400000 and not target&1,'USBTask C entry outside code window'
    assert symbols.get('legacy_native_usb_task')==USB_TASK_ORIGINAL,'USBTask legacy symbol differs'
    assert symbols.get('REF_native_usb_task')==target,'USBTask REF symbol differs'
    assert symbols.get('.c_native_usb_task')==target,'USBTask C section entry differs'
    offset=64+target-0x2000000
    assert 64<=offset<=len(image_bytes)-2,'USBTask entry outside SHA-checked image'
    return {'task_id':USB_TASK_ID,'provider':'native_usb_task','original':USB_TASK_ORIGINAL,'C':target,
        'validated_symbols':{n:hex(symbols[n])for n in
            ['native_usb_task','legacy_native_usb_task','REF_native_usb_task','.c_native_usb_task']},
        'image_entry_offset':offset,'actual_entry_word':image_bytes[offset:offset+2].hex()}


def compare_boot_observations(original,candidate,identity):
    """Compare every value after only the explicitly located Task3 entry fields.

    No address scan or generic pointer substitution is permitted. Raw inputs
    remain intact, including the registered-exit TCB and all PSR/frame bytes.
    """
    left=copy.deepcopy(original);right=copy.deepcopy(candidate);trace=[]
    if identity is not None:
        old,new=identity['original'],identity['C']
        assert old==USB_TASK_ORIGINAL and 0x2396000<=new<0x2400000 and old!=new
        def code_word(field,old_value,new_value,offset=None):
            assert (old_value,new_value)==(old,new),('unexpected Task3 USBTask pointer',field,hex(old_value),hex(new_value))
            row={'field':field,'task_id':USB_TASK_ID,'original_actual_address':hex(old_value),
                'C_actual_address':hex(new_value),'provider':'native_usb_task'}
            if offset is not None:row['byte_offset']=offset
            trace.append(row)
        def tcb_entry(field,a,b):
            aa,bb=bytes.fromhex(a),bytearray.fromhex(b)
            assert len(aa)==len(bb)==9*72
            code_word(field,struct.unpack_from('<I',aa,USB_TASK_TCB_ENTRY)[0],
                struct.unpack_from('<I',bb,USB_TASK_TCB_ENTRY)[0],USB_TASK_TCB_ENTRY)
            bb[USB_TASK_TCB_ENTRY:USB_TASK_TCB_ENTRY+4]=aa[USB_TASK_TCB_ENTRY:USB_TASK_TCB_ENTRY+4]
            return bb.hex()
        # The one creation of slot3, at the same trace position in both images.
        selected=[]
        assert len(left['calls'])==len(right['calls'])
        for i,(a,b)in enumerate(zip(left['calls'],right['calls'])):
            if a['function']=='native_ros_vcre_tsk'and a['arguments'][0]==USB_TASK_ID:
                assert b['function']==a['function']and len(a['arguments'])==len(b['arguments'])==4 and b['arguments'][0]==USB_TASK_ID
                code_word(f'calls[{i}].arguments[1]',a['arguments'][1],b['arguments'][1])
                b['arguments'][1]=a['arguments'][1];selected.append(i)
        assert len(selected)==1,'expected exactly one real Task3 create call'
        right['TCBs_before_sys_sta']=tcb_entry('TCBs_before_sys_sta.slot3.entry',left['TCBs_before_sys_sta'],right['TCBs_before_sys_sta'])
        right['TCBs_after_first_restore']=tcb_entry('TCBs_after_first_restore.slot3.entry',left['TCBs_after_first_restore'],right['TCBs_after_first_restore'])
        a,b=left['initial_frames']['3'],right['initial_frames']['3']
        code_word('initial_frames.3.entry',int(a['entry'],16),int(b['entry'],16))
        b['entry']=a['entry']
        aa,bb=bytes.fromhex(a['frame']),bytearray.fromhex(b['frame'])
        assert len(aa)==len(bb)==80
        code_word('initial_frames.3.frame.PC',struct.unpack_from('<I',aa,76)[0],struct.unpack_from('<I',bb,76)[0],76)
        bb[76:80]=aa[76:80];b['frame']=bb.hex()
        if 'registered_task_exit'in left and 'registered_task_exit'in right:
            field='TCBs_except_dormant_SP_and_scratch_condition_bits'
            right['registered_task_exit'][field]=tcb_entry('registered_task_exit.'+field+'.slot3.entry',
                left['registered_task_exit'][field],right['registered_task_exit'][field])
    return {'equal':left==right,'raw_observations_equal':original==candidate,'Task3_USBTask_identity':identity,
        'explicit_field_identity_trace':trace,'all_other_values_and_bytes_compared_without_changes':True}

def build_exit_probe(directory,exit_entry):
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True);tc=config.TOOLCHAIN
    source=ROOT/'firmware-rebuild/tests/fixtures/task_exit_runtime_probe.c'
    obj=directory/'probe.o';script=directory/'probe.ld';elf=directory/'probe.elf';binary=directory/'probe.bin'
    subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-c',str(source),'-o',str(obj)],check=True)
    script.write_text(f'ENTRY(probe_task_entry)\nSECTIONS {{ . = {PROBE}; .probe : {{ *(.probe) *(.probe_return) }} '
        '/DISCARD/ : { *(.comment*) *(.note*) *(.llvm_addrsig) } }\n'
        f'probe_ext_tsk = {exit_entry};\nprobe_task_state = {MARK};\n')
    subprocess.run([str(tc/'ld.lld.exe'),'--emit-relocs','-T',str(script),str(obj),'-o',str(elf)],check=True);repair(elf)
    subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True)
    found=elf_symbols(elf,tc/'llvm-readelf.exe')
    return binary,found['probe_task_entry'],found['probe_task_returned'],{'source_sha256':sha(source),
        'binary_sha256':sha(binary),'exit_entry_binding':hex(exit_entry),'part_of_firmware':False}

def exercise(kernel,out,with_exit_task=False):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    metadata=json.loads(kernel.with_suffix('.json').read_text());image_sha=sha(kernel)
    assert metadata['output_sha256']==image_sha
    symbols={n:int(a,16)for n,a in metadata['symbols'].items()}
    assert all(0x2396000<=symbols[n]<0x2400000 for n in ORIGINAL)
    usb_identity=validated_task3_usb_identity(symbols,kernel.read_bytes())
    observations=[];details=[]
    for index,(path,lookup)in enumerate([(config.SOURCE,ORIGINAL),(kernel,symbols)]):
        g=Guest(path,out,'factory'if index==0 else'C-boot')
        try:
            r=g.remote;word=lambda a:struct.unpack('<I',r.read(a,4))[0]
            entries={lookup[n]:n for n in ['native_ros_vcre_tsk','native_ros_sta_tsk','native_ros_sys_sta']}
            negative=set(ORIGINAL.values())|{0x2094ea6}if index else set()
            for pc in set(entries)|negative:assert r.command(f'Z0,{pc:x},2')=='OK'
            calls=[]
            for _ in range(100):
                assert r.command('c').startswith(('T05','S05'));v=r.regs();pc=v[16]
                assert pc not in negative,('retained legacy lifecycle/scheduler executed during boot',hex(pc))
                assert pc in entries,list(map(hex,v))
                name=entries[pc]
                if name=='native_ros_sys_sta':break
                count=4 if name=='native_ros_vcre_tsk'else 2
                calls.append({'function':name,'arguments':v[6:6+count]})
                assert r.command('s').startswith(('T05','S05'))
            else:raise AssertionError('first-dispatch boot trace budget exceeded')
            assert any(c['function']=='native_ros_vcre_tsk'for c in calls)and any(c['function']=='native_ros_sta_tsk'for c in calls)
            for pc in entries:assert r.command(f'z0,{pc:x},2')=='OK'
            probe=None
            if with_exit_task:
                code,probe_entry,returned,probe=build_exit_probe(out/('factory-probe'if index==0 else'C-probe'),lookup['native_ros_ext_tsk'])
                r.write(PROBE,code.read_bytes());r.write(MARK,bytes(8)+struct.pack('<I',0xdeadbeef))
                r.write(TEST_TOP-0x200,b'\xa5'*0x40)
                assert word(TASK_ROOT+72*8+24)==0,'test task slot 8 is in use'
                def bootstrap_call(name,args):
                    # A regular API CALL below the paused bootstrap caller,
                    # not an injected TCB, frame or scheduling return.
                    saved=list(v);pc_slot=saved[18]-4;old=r.read(pc_slot,4)
                    values=list(saved);values[16]=lookup[name];values[18]=pc_slot
                    values[6:10]=list(args)+[0]*(4-len(args))
                    r.write(pc_slot,struct.pack('<I',0x27ff040));r.setregs(values)
                    assert r.command('c').startswith(('T05','S05'));after_call=r.regs()
                    assert after_call[16]==0x27ff040 and after_call[18]==saved[18]and after_call[4]==0
                    assert after_call[:4]==saved[:4]and after_call[15]==saved[15]
                    r.write(pc_slot,old);r.setregs(saved)
                    calls.append({'function':name,'arguments':list(args),'test_API_call_at_bootstrap':True})
                bootstrap_call('native_ros_vcre_tsk',[8,probe_entry,1,TEST_TOP])
                bootstrap_call('native_ros_sta_tsk',[8,0x12345678])
            before=r.read(TASK_ROOT,9*72);frames={}
            for i in range(1,9):
                t=before[72*i:72*(i+1)]
                if t[62]&1:
                    sp,top,entry=struct.unpack_from('<3I',t,16);frame=r.read(sp,80)
                    assert sp==top-80 and frame[8:72]==bytes(64)
                    assert struct.unpack_from('<2I',frame,72)==(16,entry)
                    frames[str(i)]={'SP':hex(sp),'top':hex(top),'entry':hex(entry),'frame':frame.hex()}
            assert frames,'no factory-style task frames created'
            entry_sp=v[18];old_status=r.read(STATUS,1)[0]
            select=lookup['native_ros_schedule_select'];assert r.command(f'Z0,{select:x},2')=='OK'
            assert r.command('c').startswith(('T05','S05'));at_select=r.regs()
            assert at_select[16]==select and at_select[18]==entry_sp-4,list(map(hex,at_select))
            assert word(IRQ_SP)==entry_sp and r.read(STATUS,1)==bytes([old_status&0xfc])
            assert r.command(f'z0,{select:x},2')=='OK'
            selected=None
            for priority in range(8):
                head=READY+8*priority;node=word(head)
                for _ in range(10):
                    if node==head:break
                    assert TASK_ROOT<=node<TASK_ROOT+9*72 and (node-TASK_ROOT)%72==0
                    if not r.read(node+63,1)[0]&8:selected=node;break
                    node=word(node)
                if selected is not None:break
            assert selected is not None
            target_pc=word(selected+24);frame_sp=word(selected+16);frame=struct.unpack('<20I',r.read(frame_sp,80))
            assert r.command(f'Z0,{target_pc:x},2')=='OK'
            assert r.command('c').startswith(('T05','S05'));after=r.regs()
            assert after[16]==target_pc and after[:16]==list(frame[2:18]),list(map(hex,after))
            assert after[17]==frame[18]and after[18]==frame_sp+80 and after[19:21]==[frame[1],frame[0]]
            assert word(CURRENT)==selected and r.read(selected+62,2)==b'\0\x01'
            result={'calls':calls,'TCBs_before_sys_sta':before.hex(),'initial_frames':frames,
                'entry_SP':hex(entry_sp),'status_before':old_status,'IRQ_stack_top_after':hex(word(IRQ_SP)),
                'status_after':r.read(STATUS,1)[0],'selected_task':(selected-TASK_ROOT)//72,
                'first_PC':hex(target_pc),'restored_registers':after[:16]+after[17:21],
                'TCBs_after_first_restore':r.read(TASK_ROOT,9*72).hex(),'ready_queues':r.read(READY,72).hex()}
            exit_details=None
            if with_exit_task:
                test_task=TASK_ROOT+72*8;assert selected==test_task and target_pc==probe_entry
                assert r.command(f'z0,{target_pc:x},2')=='OK'
                next_task=None
                for priority in range(8):
                    head=READY+8*priority;node=word(head)
                    for _ in range(10):
                        if node==head:break
                        if node!=test_task and not r.read(node+63,1)[0]&8:next_task=node;break
                        node=word(node)
                    if next_task is not None:break
                assert next_task is not None
                next_pc=word(next_task+24);next_frame_sp=word(next_task+16);next_frame=struct.unpack('<20I',r.read(next_frame_sp,80))
                assert r.command(f'Z0,{next_pc:x},2')=='OK'and r.command(f'Z0,{returned:x},2')=='OK'
                assert r.command('c').startswith(('T05','S05'));finished=r.regs()
                assert finished[16]==next_pc and finished[:16]==list(next_frame[2:18]),list(map(hex,finished))
                assert finished[17]==next_frame[18]and finished[18]==next_frame_sp+80
                assert finished[19:21]==[next_frame[1],next_frame[0]]and word(CURRENT)==next_task
                assert r.read(MARK,12)==struct.pack('<3I',1,0,0),'task did not exit exactly once or returned normally'
                assert r.read(test_task+63,1)==b'\x13'and r.read(test_task,8)==struct.pack('<2I',test_task,test_task)
                assert r.read(TEST_TOP-0x200,0x40)==b'\xa5'*0x40
                tcbs=bytearray(r.read(TASK_ROOT,9*72));dead_sp=struct.unpack_from('<I',tcbs,8*72+16)[0]
                dead_psr=struct.unpack_from('<I',tcbs,8*72+68)[0]
                assert TEST_TOP-0x100<=dead_sp<TEST_TOP and not dead_sp&3
                struct.pack_into('<I',tcbs,8*72+16,0);struct.pack_into('<I',tcbs,8*72+68,dead_psr&~15)
                result['registered_task_exit']={'task_id':8,'entry_count':1,'normal_return_executed':False,'ignored_start_code':0,
                    'restored_task_id':(next_task-TASK_ROOT)//72,'restored_registers':finished[:16]+finished[17:21],
                    'TCBs_except_dormant_SP_and_scratch_condition_bits':tcbs.hex(),'stack_guard_preserved':True}
                exit_details={'probe':probe,'dormant_SP':hex(dead_sp),'raw_scratch_PSR':hex(dead_psr)}
            observations.append(result);details.append({'image_sha256':sha(path),'observed_entry_addresses':{n:hex(lookup[n])for n in ORIGINAL},
                'legacy_entry_negative_guards':list(map(hex,sorted(negative))),'test_task_exit':exit_details})
        finally:g.close()
    raw={'implementations':details,'observations':observations}
    (out/'boot-raw-observations.json').write_text(json.dumps(raw,indent=2)+'\n')
    try:comparison=compare_boot_observations(*observations,usb_identity)
    except AssertionError as error:
        (out/'boot-first-difference.json').write_text(json.dumps(dict(raw,identity_validation_error=str(error)),indent=2)+'\n')
        raise
    if not comparison['equal']:
        (out/'boot-first-difference.json').write_text(json.dumps(dict(raw,comparison=comparison),indent=2)+'\n')
        raise AssertionError('first-dispatch boot differs; see boot-first-difference.json')
    report={'result':'PASS','kernel_sha256':image_sha,'source_sha256':sha(config.SOURCE),'test_source_sha256':sha(Path(__file__)),
        'implementations':details,'observation':observations[0],'raw_observations':observations,
        'comparison':comparison,'original_and_C_equal':True,
        'create_start_sys_sta_entries_observed':True,'legacy_entries_not_executed_in_C_guest':True,
        'all_TCB_and_initial_frame_bytes_equal':True,
        'TCB_and_frame_byte_comparison_scope':'all bytes after only the explicitly traced Task3 USBTask code identity; raw bytes retained',
        'real_first_task_registers_PSR_SP_ALR_AHR_checked':True,
        'registered_test_task_exit_executed':with_exit_task,
        'NAND_opened':False,'task_queue_scheduler_context_fixtures':False,'physical_device':False,'scope':__doc__}
    (out/'ROS-first-dispatch-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--kernel',type=Path,default=ROOT/'firmware-rebuild/build/system-linked/kernel-system-C.bin')
    p.add_argument('--out',type=Path,default=ROOT/'firmware-rebuild/build/ros-first-dispatch');a=p.parse_args()
    results=[exercise(a.kernel,a.out/'normal'),exercise(a.kernel,a.out/'registered-exit',True)]
    report={'result':'PASS','kernel_sha256':sha(a.kernel),'test_source_sha256':sha(Path(__file__)),
        'boot_modes':['normal first dispatch','task registered by APIs during bootstrap, then real ext_tsk'],
        'normal_and_registered_exit_equal':all(r['original_and_C_equal']for r in results),
        'registered_task_source_sha256':sha(ROOT/'firmware-rebuild/tests/fixtures/task_exit_runtime_probe.c'),
        'no_task_queue_scheduler_context_return_fixtures':True,'physical_device':False,'NAND_opened':False,
        'registered_exit_exclusions':['dormant saved SP; bounds/alignment checked','critical-helper scratch low four condition bits; raw values recorded'],
        'reports':results}
    (a.out/'ROS-first-dispatch-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items()if k!='reports'},indent=2))
if __name__=='__main__':main()
