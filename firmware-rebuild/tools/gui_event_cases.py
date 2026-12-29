"""Normal event inputs; all event algorithms and recovered dependencies execute."""
from ros_roots import address as ros_registry_address
from pathlib import Path
import collections,gzip,hashlib,json,struct
from gui_lifecycle_cases import initialize as base_initialize,snapshot as base_snapshot,INPUT,OUTPUT,U,W

POINT=INPUT+0x600
EVENT=INPUT+0x700
QUEUE=INPUT+0x800
MESSAGE=INPUT+0x900

def flag_address(g,spec):return U(g.remote,ros_registry_address(spec,'native_ros_flag_wait_root'))+20
def mailbox_address(g,spec):return U(g.remote,ros_registry_address(spec,'native_ros_mail_receive_root'))+12

def prepare_flag(g,n,spec,pattern):
    address=flag_address(g,spec)
    g.remote.write(address,W(address,address,0,0,0))
    assert g.run(n['native_ros_set_flg'],[1,pattern])[0]==0

def initialize(g,n,spec,index,driver=True):
    base_initialize(g,n,spec,index)
    if driver:
        assert g.run(n['native_gui_gal_InitOutput'],[])[0]==1
        g.run(n['native_gui_lifecycle_InitializeInputDriver'],[])
    g.remote.write(0x3fc0,bytes(32))
    g.remote.write(0x3fcc,struct.pack('<HHII',1000,1000,0x3f800000,0x3f800000))
    g.remote.write(0x229230c,struct.pack('<5H',0,1005,1007,0,0))
    g.remote.write(0x2380068,b'\x01')
    g.remote.write(0x22681ec,b'\x3e');g.remote.write(0x22681f4,b'\x01')
    g.remote.write(EVENT,W(0,0,0,0,0,0,0))
    g.remote.write(MESSAGE,W(0,0x10,1,0x1000,100,85,113))
    g.remote.write(OUTPUT,bytes(256))
    prepare_flag(g,n,spec,0x110)

def snapshot(g,n,spec):
    result=base_snapshot(g,n,spec)
    result['event_inputs_and_outputs']=g.remote.read(INPUT,0x1000).hex()
    result['calibration_RAM']=g.remote.read(0x3fcc,12).hex()
    result['raw_touch_packet']=g.remote.read(0x229230c,10).hex()
    result['actual_ROS_flag']=g.remote.read(flag_address(g,spec),20).hex()
    return result

def exercise(guests,lookup,out,spec):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);records=[];counts=collections.Counter()
    def case(subject,label,action,driver=True):
        values=[]
        for i,g in enumerate(guests):
            initialize(g,lookup[i],spec,i,driver)
            result=action(g,lookup[i],i)
            values.append({'result':result,'memory':snapshot(g,lookup[i],spec)})
        if values[1:]!=[values[0],values[0]]:
            (out/'first-difference.json').write_text(json.dumps({'function':subject,'label':label,'values':values},indent=2)+'\n')
            raise AssertionError(subject+' '+label+' differs')
        counts[subject]+=1
        records.append({'function':subject,'label':label,'values':values[0],
                        'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
        with gzip.open(out/'partial-cases.json.gz','wt',encoding='utf-8')as stream:json.dump(records,stream)
        print('GUI event PASS',len(records),subject,label,flush=True)
    def direct(name,args=()):return lambda g,n,i:g.run(n[name],list(args))
    for name in ('native_gui_ial_GetMouseX','native_gui_ial_GetMouseY','native_gui_ial_GetMouseButton',
                 'native_gui_ial_SuspendMouse','native_gui_ial_ResumeMouse','native_gui_ial_SuspendKeyboard',
                 'native_gui_ial_ResumeKeyboard','native_gui_event_KeyboardNoop','native_gui_event_AlarmValue'):
        case(name,'valid-initialized-driver',direct(name))
    case('native_gui_ial_SetMouseXY','in-range-coordinate',direct('native_gui_ial_SetMouseXY',(40,70)))
    case('native_gui_ial_SetMouseRange','normal160x240-range',direct('native_gui_ial_SetMouseRange',(0,0,159,239)))
    case('native_gui_ial_SetLeds','actual-noop-callee',direct('native_gui_ial_SetLeds',(1,)))
    case('native_gui_event_FirstClearKeyBit','first-six-scan-bit',direct('native_gui_event_FirstClearKeyBit',(0x3e,)))
    for name in ('native_gui_event_ReadKeyCode','native_gui_event_ReadKeyboard'):
        case(name,'IRQ-owned-raw-key-state',direct(name,(OUTPUT,)))
    case('native_gui_ial_UpdateKeyboard','real-key-array-update',direct('native_gui_ial_UpdateKeyboard'))
    def calibrate(g,n,i):
        g.remote.write(POINT,struct.pack('<5H',0,1005,1007,0,0))
        return g.run(n['native_gui_event_CalibrateTouch'],[POINT])
    case('native_gui_event_CalibrateTouch','actual-five-C-soft-arithmetic-providers',calibrate)
    case('native_gui_event_ReadTouchCoordinates','calibrated-normal-point',direct('native_gui_event_ReadTouchCoordinates',(OUTPUT,)))
    case('native_gui_event_AcknowledgeTouch','ordered-controller-write',direct('native_gui_event_AcknowledgeTouch'))
    case('native_gui_event_ReadTouchTransition','touch-down-with-valid-calibration',direct('native_gui_event_ReadTouchTransition',(OUTPUT,OUTPUT+4,OUTPUT+8)))
    case('native_gui_ial_UpdateMouse','real-touch-clamp-and-state',direct('native_gui_ial_UpdateMouse'))
    def mouse_state(g,n,i):
        g.run(n['native_gui_ial_UpdateMouse'],[])
        return g.run(n['native_gui_event_MouseState'],[OUTPUT,OUTPUT+4,OUTPUT+8])
    case('native_gui_event_MouseState','actual-IAL-table-three-C-calls',mouse_state)
    def collect(g,n,i):
        g.run(n['native_gui_ial_UpdateKeyboard'],[])
        return g.run(n['native_gui_event_Collect'],[2,EVENT])
    case('native_gui_event_Collect','one-normal-key-transition',collect)
    def queue(g,n):assert g.run(n['native_gui_internal_InitQueue'],[QUEUE,4])[0]==1
    def enqueue(g,n,i):queue(g,n);return g.run(n['native_gui_event_Enqueue'],[QUEUE,MESSAGE])
    case('native_gui_event_Enqueue','actual-allocated-ring',enqueue)
    def convert(g,n,i):queue(g,n);return g.run(n['native_gui_event_Convert'],[QUEUE,8])
    case('native_gui_event_Convert','system-event-to-real-ring',convert)
    case('native_gui_event_PollTimer','actual-ROS-tick-flag',direct('native_gui_event_PollTimer'))
    case('native_gui_ial_WaitEvent','actual-key-flag-to-keyboard-driver',direct('native_gui_ial_WaitEvent',(1,)))
    def idle(g,n,i):
        queue(g,n);prepare_flag(g,n,spec,0x100)
        return g.run(n['native_gui_lifecycle_AcquireEvents'],[QUEUE,1])
    case('native_gui_lifecycle_AcquireEvents','actual-timeout-timer-converter-queue',idle)
    assert len(records)==28 and len(counts)==28
    return {'result':'PASS','cases':records,'case_count':len(records),'per_function':dict(counts),
            'function_calls':sum(counts.values()),'normal_inputs':True,'NAND_opened':False}
