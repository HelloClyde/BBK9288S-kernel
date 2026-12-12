"""V2 SOFTWARE DOMAIN: real ROS tasks; quiescent SPPT6/7 low-trigger hardware configuration. Original v1 hardware/exit failures remain OPEN.

The physical block return and raw ADC packet suppliers are explicit component
inputs. No selected C or twai_flg return is replaced. Not hardware acceptance.
"""
from pathlib import Path
import os,sys,json,hashlib,struct,collections,gzip,shutil
S=Path(os.environ.get('BBK_MSGBOX_TEST_SOURCE')or Path(__file__).resolve().parents[2]);F=S/'firmware-rebuild';R=S;A=Path(os.environ.get('BBK_MSGBOX_PROOF_ROOT')or F/'build/ime-proof');A.mkdir(parents=True,exist_ok=True)
os.environ['BBK_MSGBOX_TEST_SOURCE']=str(S);
import messagebox_integration_harness as D
from messagebox_integration_harness import W,U
from gui_lifecycle_cases import initialize
from gui_lifecycle_natural import active_gui
import gui_lifecycle_cases as LC
from timeout_observer import install
from ime_application_probe import probe,CODE,STATE
from pen_fs_component import *
from test_c_recovery import STACK,STOP
LC.HEAP=0x2400000;LC.HEAP_BYTES=0x1f0100
BUILD=sys.argv[sys.argv.index('--build')+1]if'--build'in sys.argv else'Ime-GUI-WIP-v4'
MODE=int(os.environ.get('BBK_IME_CAPTURE_MODE','64'));assert MODE in(64,128)
ONLY=int(os.environ.get('BBK_IME_ONLY_IMPLEMENTATION','-1'))
MODEL=Path(os.environ['BBK9288S_IME_PEN_INPUT'])
# Trace physical IRQs through the fixed QEMU log as well as code guards.
OriginalGuest=D.OracleGuest
class DomainGuest(OriginalGuest):
    def __init__(self,kernel,directory,name):
        super().__init__(kernel,directory,name,qemu_args=('-d','int','-D',str(Path(directory)/(name+'-physical-IRQ.log'))))
D.OracleGuest=DomainGuest
cleanup_original=D.cleanup_resources
def owned_cleanup(**kw):
    rows=[{'role':i,'owned_Popen_PID':g.process.pid,'argv':g.process.args,'poll_before_cleanup':g.process.poll()}for i,g in enumerate(kw.get('guests',()))]
    errors=cleanup_original(**kw)
    for row,g in zip(rows,kw.get('guests',())):row['poll_after_own_handle_wait']=g.process.poll()
    out=A/sys.argv[sys.argv.index('--out')+1];(out/'owned-process-cleanup.json').write_text(json.dumps({'owned_handles_only':True,'cleanup_errors':errors,'processes':rows},indent=2)+'\n')
    return errors
D.cleanup_resources=owned_cleanup

def exercise(gs,ns,out,spec):
    model=MODEL.read_bytes();assert hashlib.sha256(model).hexdigest()=='0353efe4d6bd12a875ef71f5fb69c8600b1ef94c578b37790d6cd028dd209402'
    primary=json.loads((F/'build'/BUILD/'C/C-probe.json').read_text());moved=json.loads((out/'moved/C-probe.json').read_text());values=[];counts=[]
    cache=F/'build/system-linked/native/opcode-map.json.gz';expected=F/'build'/BUILD/'native/opcode-map.json.gz'
    if not cache.exists():cache.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(expected,cache)
    assert gzip.decompress(cache.read_bytes())==gzip.decompress(expected.read_bytes())
    observed=[f['name']for f in spec['functions']if f['source'].startswith(('gui_ime_','pen_','ros_'))]+['native_gui_SendMessage','native_gui_desk_InputFilter','native_gui_DispatchMessage','native_gui_GetMessage','native_gui_event_WaitRawEvent','native_gui_event_ReadTouchCoordinates','native_gui_event_AcknowledgeTouch','native_gui_edit_proc']
    for i,g in enumerate(gs):
        if ONLY>=0 and i!=ONLY:continue
        n=ns[i];g.initialized_data_module=(None,primary,moved)[i];initialize(g,n,spec,i)
        # Test INPUT CONFIGURATION before real InitGUI: release pin is high;
        # choose low-trigger PORT6/7, instead of generic GUI fixture's C0.
        initial_polarity=g.remote.read(0x402c8,1)[0];assert initial_polarity==0xc0
        g.remote.write(0x402c8,bytes([initial_polarity&0x3f]))
        original=g.remote;original.sock.settimeout(60)
        observer=install(g,out/'timeout-state',str(i),implementation=i,context=lambda:{'mode':MODE,'phase':'genuine ROS tasks through registered desktop MouseHook and Capture'})
        r=ComponentRemote(original);g.remote=r;r.failure=out/('old-entry-'+str(i)+'.json')
        for name in observed:
            if name in n:r.positive[n[name]]=name;r.add(n[name])
        for name,word in spec['imports'].items():
            at=int(word,0)
            if 0x2000e54<=at<0x2099016 and at not in(BLOCK_READ,BLOCK_WRITE)and at not in r.positive:r.positive[at]='native-import:'+name;r.add(at)
        r.negative={0x14,0x74,0x1584,0x200867c}|({int(f['start'],0)for f in spec['functions']}if i else set())
        for at in(0x14,0x74,0x1584,0x200867c):r.add(at)
        physical_vector_guards=[]
        for vector in (42,64,70):
            target=U(r,0x2000000+vector*4);physical_vector_guards.append({'vector':vector,'actual_slot':hex(0x2000000+vector*4),'actual_target':hex(target)});r.negative.add(target);r.add(target)
        (out/('domain2-physical-vector-guards-'+str(i)+'.json')).write_text(json.dumps({'vectors':physical_vector_guards,'SPPT402C8_before_InitGUI':hex(initial_polarity&0x3f),'original_generic_fixture_polarity':hex(initial_polarity),'physical_hardware_closed':False},indent=2)+'\n')
        try:
            mount(g,n,disk_image(model));active_gui(g,n,i,spec,out,'ime-task')
            application_source='ime_task_application_async.c'if os.environ.get('BBK_IME_CAPTURE_ASYNC')else'ime_task_application.c'
            raw,syms=probe(out/('application-'+str(i)),n,application_source);r.write(CODE,raw);r.write(STATE,bytes(512))
            assert g.run(syms['ime_test_setup'],[])[0]
            assert g.run(n['native_gui_SetImeFilter'],[255])[1]==[]
            assert g.run(syms['ime_test_task_prepare'],[MODE])[0]==0
            before=r.read(0x231a310,8*72)
            # Single conventional API invocation starts a real scheduler.
            # All task frames, ready queues and switches are produced by C.
            v=[0x13579bdf^j*0x01010101 for j in range(21)];v[6:10]=[0]*4;v[15]=0;v[16]=n['native_ros_sys_sta'];v[17]=0;v[18]=STACK
            r.write(STACK,W(STOP));r.setregs(v);r.add(syms['ime_test_task_finished'])
            assert r.command('c').startswith(('T05','S05'));stopped=r.regs();assert stopped[16]==syms['ime_test_task_finished'],list(map(hex,stopped))
            state=list(struct.unpack('<32I',r.read(STATE,128)));state[2]='verified actual initial idle handler'if state[2]==n['native_gui_lifecycle_AcquireEvents']else state[2]
            (out/('stopped-state-'+str(i)+'.json')).write_text(json.dumps({'state':state,'registers':stopped,'TCBs':r.read(0x231a310,8*72).hex(),'raw_packet':r.read(0x229230c,10).hex(),'stroke_count':U(r,0x2306fdc)},indent=2)+'\n')
            # Native sta_tsk ignores start_code and creates a zero r6 frame.
            assert state[10]==state[22]==0
            assert state[20]==state[26]==1 and state[21]==0 and state[24]==7 and 0<state[25]<=64 and not state[29]
            assert state[17]>0 and state[18]>1 and state[19]!=65535
            counter=dict(collections.Counter(x['function']for x in r.real_entries));counts.append(counter)
            assert not counter.get('native_ros_ent_int',0),'software-only input domain admitted ROS IRQ'
            physical_log=out/(('original','linked','moved')[i]+'-physical-IRQ.log')
            actual_IRQ_text=physical_log.read_text(errors='replace');assert 'IRQ vector='not in actual_IRQ_text and 'NMI vector='not in actual_IRQ_text,'domain2 admitted physical IRQ; preserve FAIL'
            assert r.read(0x402c8,1)[0]&0xc0==0,'PORT6/7 input polarity changed'
            (out/('software-hardware-boundary-readback-'+str(i)+'.json')).write_text(json.dumps({'ICU_enable70_77':r.read(0x40270,8).hex(),'ICU_factors80_87':r.read(0x40280,8).hex(),'timer3_CTRL4819E':r.read(0x4819e,1).hex(),'ADC_CTL40244':r.read(0x40244,1).hex(),'actual_ent_int_calls':counter.get('native_ros_ent_int',0),'stopped_PSR':hex(stopped[17]),'physical_driver_acceptance':False},indent=2)+'\n')
            required=['native_gui_ime_MouseHook','native_pen_CaptureAndRecognize','native_gui_event_WaitRawEvent','native_ros_set_flg','native_ros_twai_flg','native_ros_sys_clk','native_ros_rot_rdq','native_pen_Recognize','native_pen_NormalizeStrokeFeatures','native_pen_ExtractDirectionFeatures','native_pen_EvaluateCandidates','native_gui_ime_MainProc','native_gui_edit_proc']
            assert all(counter.get(k,0)>0 for k in required),(required,counter)
            assert not{k:v for k,v in counter.items()if k.startswith('native-import:')}
            row={'mode':MODE,'state':state,'text':r.read(STATE+256,128).hex(),'points':r.read(0x23067c8,2048).hex(),'candidates':r.read(0x2306fe0,22).hex(),'context_sha256':hashlib.sha256(r.read(0x2305fc4,2048)).hexdigest(),'heap20':r.read(0x231a790,20).hex(),'front':r.read(0x3c2580,9600).hex(),'shadow':r.read(0x3c0000,9600).hex(),'flag1':r.read(U(r,int(spec['bindings']['native_ros_flag_wait_root'],0))+20,20).hex(),'tick':r.read(0x2319e04,8).hex(),'before_TCBs_actual_C_created':before.hex(),'after_TCBs_actual_C_consumed':r.read(0x231a310,8*72).hex(),'block_events':r.medium.events.copy(),'disk_digest':disk_digest(r.medium.model['disk'])}
            (out/('implementation-'+str(i)+'.json')).write_text(json.dumps(row,indent=2)+'\n')
            # Only three proven private stack identities differ. Verify each
            # against its actual producing API/callback trace, then compare all
            # remaining bytes. Raw TCBs are retained above without alteration.
            tcbs=bytearray.fromhex(row['after_TCBs_actual_C_consumed']);identity=[]
            for index,top in ((6,0x27a0000),(7,0x27b0000)):
                offset=index*72+16;address=struct.unpack_from('<I',tcbs,offset)[0]
                producers=[x for x in r.real_entries if x['function']=='native_ros_schedule_save_context'and top-0x4000<=x['SP']<top]
                assert producers and producers[-1]['SP']==address and not address&3
                identity.append({'task_id':index+1,'field_offset':16,'actual_saved_sp':hex(address),'verified_last_schedule_save_context_entry_SP':hex(producers[-1]['SP'])});struct.pack_into('<I',tcbs,offset,0)
            waits=[x for x in r.real_entries if x['function']=='native_ros_twai_flg'];offset=6*72+28;address=struct.unpack_from('<I',tcbs,offset)[0]
            assert waits and waits[-1]['args'][0]==address and 0x279c000<=address<0x27a0000
            identity.append({'task_id':7,'field_offset':28,'actual_last_flag_output_pointer':hex(address),'verified_last_twai_flg_output_argument':hex(waits[-1]['args'][0])});struct.pack_into('<I',tcbs,offset,0)
            (out/('explicit-TCB-stack-identity-proof-'+str(i)+'.json')).write_text(json.dumps(identity,indent=2)+'\n')
            row['after_TCBs_actual_C_consumed']=tcbs.hex();values.append(row)
            with gzip.open(out/('entry-trace-'+str(i)+'.json.gz'),'wt')as f:json.dump(r.real_entries,f)
            print('IME REAL ROS TASK CAPTURE',i,MODE,'PASS_LOCAL_EXECUTION',flush=True)
        finally:
            (out/('last-entry-trace-'+str(i)+'.json')).write_text(json.dumps(r.real_entries,indent=2)+'\n')
            for at in tuple(r.owned):
                try:r.unown(at)
                except BaseException:break
            observer.close();g.remote=original
    if ONLY>=0:raise AssertionError('diagnostic single-role probe is never a three-way PASS')
    if not values[0]==values[1]==values[2]:(out/'first-difference.json').write_text(json.dumps(values,indent=2)+'\n');raise AssertionError('real task/capture/UI three-way differs')
    receipt={'result':'PASS_DOMAIN2_QUIESCENT_PIN_CONFIG_REAL_ROS_CAPTURE_GUI_COMPONENT_ONLY','separate_domain2_low_trigger_SPPT6_7_before_InitGUI':True,'fixed_QEMU_physical_IRQ_trace_count':0,'original_domain1_guest_shutdown_and_vector42_70_unclosed':True,'mode':MODE,'per_implementation_entries':counts,'task_frames_queue_wait_result_never_injected':True,'selected_C_outputs_or_returns_never_substituted':True,'physical_block_returns_fixture':True,'IRQ_owned_raw_ADC_packet_software_producer_boundary':True,'test_CPU_IE_clear_and_ICU_mask_ADC_timer3_PRUN_stop_disclosed':True,'raw_TCBs_retained_only_3_exact_traced_stack_identities_canonicalized':True,'unquiesced_vector42_original_ROM_ent_int_gap_still_open':True,'physical_ADC_MMIO_or_NAND_driver_complete':False,'whole_IME_or_system_complete':False}
    (out/'ime-task-capture-validation.json').write_text(json.dumps(receipt,indent=2)+'\n');return values
D.A=A;D.exercise=exercise
if __name__=='__main__':D.main()
