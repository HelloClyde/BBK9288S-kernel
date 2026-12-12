"""Actual stock MultiEdit windows, original/main/moved; no result handlers."""
from pathlib import Path
import argparse,collections,gzip,hashlib,json,os,struct,sys,shutil
from types import SimpleNamespace
R=Path(__file__).resolve().parents[2]
S=R
sys.path.insert(0,str(R/'firmware-rebuild/tools'));import config
os.environ.update(BBK9288S_SOURCE=str(config.SOURCE),BBK9288S_QEMU=str(config.QEMU),BBK9288S_TOOLCHAIN=str(config.TOOLCHAIN.parent))
sys.path.insert(0,str(S/'firmware-rebuild/tools'))
from test_system_c import OracleGuest
from test_c_recovery import STOP,STACK
from link_c_module import build as link_C
from oracle_provider_aliases import original_provider_symbols,selected_C_provider_symbols,expand_provider_aliases
from oracle_module_ownership import choose_isolated_moved_address
from runtime_family_guest_scope import DedicatedFamilyGuests
from gui_lifecycle_scope import owned_scope
from gui_lifecycle_cases import initialize,snapshot,INPUT,OUTPUT,HEAP,U,W
from gui_lifecycle_natural import active_gui
from gui_bitmap_trace import BitmapGuest,BitmapRemote
from gui_fillbox_trace import CopyGuest
from launcher_flow_oracle_common import REQUIRED_GUEST_QEMU_ARGS
from test_gui_fillbox import frame_contracts
from run_progressbar_actual import stop_observer

PROC='native_gui_multiedit_Proc'

class MultiEditRemote(BitmapRemote):
    """Observe real bodies; reject known unsafe factory domains before opcode 1."""
    def __init__(self,remote,lookup,frame,factory,trace_scratch):
        super().__init__(remote,lookup,frame,{STOP});self.factory=factory;self.safety_entries=[];self.trace_scratch=trace_scratch;self.scratch_rows=[]
        self.positive[lookup['native_gui_packed2_OperationRow']]='native_gui_packed2_OperationRow'
        self.add(lookup['native_gui_packed2_OperationRow'])
    def entry(self,name,v):
        if self.factory and name=='native_gui_packed2_PutBox':
            stride=U(self.remote,v[18]+12)
            self.safety_entries.append({'body':name,'PC':v[16],'SP':v[18],'source_stride':stride})
            assert 0<stride<=288,('PREEXEC_UNSAFE_FACTORY_PUTBOX_STRIDE',stride)
        if name=='native_gui_packed2_OperationRow':
            width=struct.unpack('<h',struct.pack('<H',v[9]&65535))[0]
            x=struct.unpack('<h',struct.pack('<H',v[7]&65535))[0]
            phase=U(self.remote,v[18]+8)&255;operation=U(self.remote,v[18]+12)&255
            row={'body':name,'PC':v[16],'SP':v[18],'x':x,'width':width,'phase':phase,'operation':operation}
            self.safety_entries.append(row)
            if self.factory:
                assert width>0,('PREEXEC_UNSAFE_FACTORY_NONPOSITIVE_OPERATION_ROW',row)
                assert (width,x,phase,operation)!=(2,1,2,1),('PREEXEC_FORBIDDEN_FACTORY_OPERATION_ROW',row)
                assert operation==4 or not((x&3)or phase)or((width+3)//4+2<=64),('PREEXEC_FACTORY_OPERATION_ROW_SNAPSHOT_CAPACITY',row)
        super().entry(name,v)
        if self.trace_scratch and name=='native_gui_packed2_CopyRow':
            state=self.read(0x229376c,140);source=struct.unpack_from('<I',state,132)[0]
            x,y,width=struct.unpack_from('<hhh',state,124)
            row=dict(entry_SP=v[18],return_PC=U(self,v[18]),owner=self.active[-1]['id'],x=x,y=y,width=width,phase=state[136],source=source,source72=self.read(source,72).hex(),before=state.hex())
            self.scratch_rows.append(row);self.watch(row['return_PC'],'ScratchRow',row)
    def returned(self,pc,v):
        tagged=self.watches.get(pc,[]);rows=[r for k,r in tagged if k=='ScratchRow']
        if rows:
            self.watches[pc]=[(k,r)for k,r in tagged if k!='ScratchRow']
            for row in rows:row['after']=self.read(0x229376c,140).hex();row['returned_SP']=v[18]
        super().returned(pc,v)

class MultiEditGuest(CopyGuest):
    def __init__(self,g,lookup,frame,factory,trace_scratch):
        self.remote=MultiEditRemote(g.remote,lookup,frame,factory,trace_scratch);self.void_entries=set(g.void_entries)
def run(guests,lookup,out,spec,styles,inputs=False,advanced=False,boundaries=False,trace_scratch=False,heap_bytes=0x10000,legacy_inputs=False):
    saved=[];adapters=[];raw=[];cases=[]
    try:
        for g in guests:
            assert not hasattr(g,'fillbox_inputs')
            g.fillbox_inputs={'profile':spec,'module':g.gui_lifecycle_inputs['module']}
        frames=frame_contracts(guests,lookup)
        with owned_scope(guests,lookup,out)as(owners,_,contexts):
            extra_saved=[(g.remote,g.remote.read(HEAP+0x10000,heap_bytes-0x10000))for g in owners]if heap_bytes>0x10000 else[]
            try:
                for i,g in enumerate(owners):
                    a=MultiEditGuest(g,lookup[i],frames[i],i==0,trace_scratch);a.initialized_data_module=contexts[i]['module'];a.lifecycle_opcodes=g.lifecycle_opcodes
                    for name in(PROC,'native_runtime_malloc','native_runtime_calloc','native_heap_allocate','native_runtime_free','native_gui_SendNotifyMessage','native_gui_CreateMainWindow','native_gui_CreateWindowEx','native_gui_DestroyControl','native_gui_DefaultMainWinProc'):
                        a.remote.positive[lookup[i][name]]=name;a.remote.add(lookup[i][name])
                    if advanced:
                        for import_name,word in spec['imports'].items():
                            address=int(word,0)
                            if 0x2000e54<=address<0x2099016 and address not in a.remote.positive:
                                a.remote.positive[address]='UNRECOVERED_IMPORT:'+import_name;a.remote.add(address)
                    forbidden={0x14,0x74,0x1584,0x20092ca}
                    if i:forbidden.update(lookup[0][f['name']]for f in spec['functions'])
                    a.remote.guards(forbidden)
                    adapters.append(a)
                for style in styles:
                    values=[]
                    for i,a in enumerate(adapters):
                        n=lookup[i];initialize(a,n,spec,i)
                        if heap_bytes>0x10000:
                            a.remote.write(HEAP+0x10000,b'\x6a'*(heap_bytes-0x10000))
                            result,events=a.run(n['native_heap_init'],[HEAP+0x100,HEAP+heap_bytes-0x100]);assert not events and result==0
                        a.remote.write(STACK-4096,b'\xb9'*64)
                        active_gui(a,n,i,spec,out,'main-'+hex(style))
                        a.remote.write(INPUT,b'MultiEdit parent\0');a.remote.write(INPUT+64,b'mledit\0')
                        a.remote.write(INPUT+96,(b'ABCDEFGHIJKLMNOPQRSTUVWXYZ\r\nSecond line\r\nThird\0'if inputs else b'First line\r\nSecond line\r\nThird\0'))
                        desc=INPUT+256;a.remote.write(desc,W(0x08000000,0,INPUT,0,0,0,n['native_gui_DefaultMainWinProc'],0,0,159,239,0,0))
                        parent,events=a.run(n['native_gui_CreateMainWindow'],[desc]);assert not events and parent not in(0,0xffffffff)
                        start=len(a.remote.real_entries)
                        window,events=a.run(n['native_gui_CreateWindowEx'],[INPUT+64,INPUT+96,0x08000000|style,0,17,4,8,136,42 if inputs else 72,parent,0])
                        assert not events and window not in(0,0xffffffff),(i,hex(style),hex(window),events)
                        assert U(a.remote,window+116)==n[PROC]
                        data=U(a.remote,window+112);assert HEAP<=data<HEAP+0x10000
                        stages=[]
                        def capture(label,result=None):
                            state=a.remote.read(data,1216)
                            count=struct.unpack_from('<I',state,24)[0];ptr=struct.unpack_from('<I',state,1128)[0];lines=[];seen=set()
                            while ptr:
                                assert HEAP<=ptr<HEAP+heap_bytes and ptr not in seen;seen.add(ptr)
                                record=a.remote.read(ptr,1424);lines.append({'address':ptr,'data':record.hex()});ptr=U(a.remote,ptr+12)
                            assert len(lines)==count,(i,count,len(lines))
                            control=bytearray(a.remote.read(window,220));assert struct.unpack_from('<I',control,116)[0]==n[PROC]
                            struct.pack_into('<I',control,116,lookup[0][PROC])
                            positions,advances=struct.unpack_from('<2I',state,1140)
                            assert a.remote.read(STACK-4096,64)==b'\xb9'*64,'actual execution exceeded4096-byte declared stack fence'
                            stages.append({'label':label,'return':result,'state':state.hex(),'control_except_verified_callback_identity':control.hex(),'character_positions4004':a.remote.read(positions,4004).hex(),'character_advances4004':a.remote.read(advances,4004).hex(),'lines':lines,'front':a.remote.read(0x3c2580,9600).hex(),'shadow':a.remote.read(0x3c0000,9600).hex()})
                        def send(msg,wp=0,lp=0):
                            ret,events=a.run(n['native_gui_SendMessage'],[window,msg,wp,lp]);assert not events
                            return ret
                        capture('create')
                        assert send(0x122)==25
                        length=send(0x132);assert length>0
                        a.remote.write(OUTPUT,b'\xa5'*256);send(0x133,200,OUTPUT)
                        text=a.remote.read(OUTPUT,256).hex();capture('query',length)
                        send(0xb1);capture('paint')
                        if inputs:
                            a.run(n['native_gui_SetFocus'],[window]);capture('focus')
                            operations=[
                                ('home',0x10,102,0),('right',0x10,106,0),
                                ('ascii',0x11,ord('X'),0),('GBK',0x11,0xd0d6,0),
                                ('left',0x10,105,0),('backspace',0x10,14,0),
                                ('end',0x10,107,0),('enter',0x10,28,0),('after-enter',0x11,ord('Q'),0),
                                ('join-home',0x10,102,0),('cross-left',0x10,105,0),('cross-right',0x10,106,0),('join-home-again',0x10,102,0),('join-backspace',0x10,14,0),('up',0x10,103,0),('down',0x10,108,0),
                                ('page-down',0x10,109,0),('page-up',0x10,104,0),
                                ('insert',0x10,110,0),('replace',0x11,ord('R'),0),
                                ('touch-down',1,0,20|(20<<16)),('touch-move1',2,0,28|(20<<16)),('touch-move2',2,0,36|(24<<16)),('touch-up',3,0,36|(24<<16)),
                                ('v-down',0x43,2,0),('v-up',0x43,1,0),('v-page-down',0x43,6,0),('v-page-up',0x43,5,0),('v-thumb',0x43,10,1),
                                ('h-right',0x42,4,0),('h-left',0x42,3,0),('h-page-right',0x42,8,0),('h-page-left',0x42,7,0),
                                ('h-thumb',0x42,10,8),('h-end',0x42,11,0),('delete',0x10,111,0)]
                            if legacy_inputs:
                                fixture=json.loads((Path(__file__).parent/'fixtures/multiedit-legacy1000.json').read_text())
                                assert styles==[0x1000]and not advanced and not boundaries and heap_bytes==0x10000
                                operations=fixture['operations'];(out/'exact-legacy-input-fixture.json').write_text(json.dumps(fixture,indent=2)+'\n')
                            for label,msg,wp,lp in operations:
                                result=send(msg,wp,lp);capture(label,result)
                            send(0xb1);capture('paint-after-inputs')
                            a.remote.write(OUTPUT,b'\xa5'*256);send(0x133,200,OUTPUT);text=a.remote.read(OUTPUT,256).hex()
                        if advanced:
                            for label,msg,wp,lp in [('readonly-on',0xf0cf,1,0),('ignored-char',0x11,ord('Z'),0),('readonly-off',0xf0cf,0,0),('password-set',0xf0cc,35,0),('password-query',0xf0d2,0,OUTPUT+220),('limit',0xf0c5,200,0),('disable',0x135,0,0),('enable',0x135,1,0),('font-query',0x130,0,0)]:
                                capture(label,send(msg,wp,lp))
                            font=a.run(n['native_gui_GetSystemFont'],[])[0];capture('font-set',send(0x131,0,font))
                            a.remote.write(INPUT+512,b'One two three four five six seven eight nine ten\r\nNew second\r\nNew third\0')
                            capture('replace-text',send(0x134,0,INPUT+512))
                            capture('selection',send(0xf0b1,0,3));send(0xb1);capture('selection-painted')
                            capture('selection-clear',send(0xf0b1,0xffffffff,0));send(0xb1)
                            resize,events=a.run(n['native_gui_MoveWindow'],[window,4,8,112,56,1]);assert not events;capture('resize',resize)
                            send(0xb1);capture('paint-resized')
                            for label,msg,wp,lp in [('negative-limit',0xf0c5,0xffffffff,0),('zero-limit',0xf0c5,0,0),('reject-character',0x11,ord('T'),0),('restore-limit',0xf0c5,100000,0),('ignored-escape-char',0x11,27,0),('default-message',0x177,0,0)]:capture(label,send(msg,wp,lp))
                        boundary_inputs=None
                        if boundaries:
                            from multiedit_boundary_inputs import exercise
                            boundary_inputs=exercise(a,n,window,data,style,send,capture,large_heap=heap_bytes>0x10000)
                        assert a.run(n['native_gui_DestroyControl'],[window])[0]==1
                        assert a.run(n['native_gui_DestroyMainWindow'],[parent])[0]==1
                        a.run(n['native_gui_MainWindowCleanup'],[parent]);a.run(n['native_gui_TerminateGUI'],[])
                        memory=snapshot(a,n,spec);heap=bytearray.fromhex(memory['private_heap']);extra=bytearray(a.remote.read(HEAP+0x10000,heap_bytes-0x10000));ids=[]
                        nested=[]if boundary_inputs is None else[(row['window'],PROC)for row in boundary_inputs['nested_real_controls']]+[(address,PROC)for address in boundary_inputs['retired_callback_windows']]
                        for address,provider in[(parent,'native_gui_DefaultMainWinProc'),(window,PROC),*nested]:
                            actual=U(a.remote,address+116)
                            if actual==n[provider]:
                                offset=address+116-HEAP;target=heap if offset<0x10000 else extra
                                if offset>=0x10000:offset-=0x10000
                                target[offset:offset+4]=W(lookup[0][provider]);ids.append({'field':address+116,'actual':actual,'provider':provider})
                        memory['private_heap']=heap.hex();memory['extra_owned_heap']=extra.hex();memory['GUI_globals']=a.remote.normalize(0x2292500,bytes.fromhex(memory['GUI_globals'])).hex()
                        events=a.remote.real_entries[start:];assert any(e['function']==PROC for e in events)
                        freed=[e['register_args'][0]for e in events if e['function']=='native_runtime_free'];assert all(v in freed for v in(data,window,parent))
                        value={'parent':parent,'window':window,'state_address':data,'stages':stages,'text_guard':text,'memory':memory,'boundary_inputs':boundary_inputs}
                        raw.append({'style':style,'implementation':i,'value':value,'callback_identities':ids,'actual_entries':events});values.append(value)
                    if values[1:]!=[values[0],values[0]]:
                        (out/'first-difference.json').write_text(json.dumps({'style':style,'values':values},indent=2)+'\n');raise AssertionError('MultiEdit lifecycle differs style'+hex(style))
                    cases.append({'function':PROC,'label':'stock-create-query-paint-destroy-'+hex(style),'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
                    print('MULTIEDIT_MAIN_PASS',len(cases),hex(style),flush=True)
            finally:
                with gzip.open(out/'raw-three-way.json.gz','wt',encoding='utf8')as z:json.dump(raw,z)
                (out/'actual-entry-counts.json').write_text(json.dumps([dict(collections.Counter(e['function']for e in a.remote.real_entries))for a in adapters],indent=2)+'\n')
                (out/'actual-copy-frame-DMA-lifetime.json').write_text(json.dumps([{'frame':a.remote.frame,'retired':a.remote.retired,'DMA':a.remote.dmas,'exact_pointer_identities':a.remote.raw_normalizations}for a in adapters])+'\n')
                (out/'preexecution-safety-inputs.json').write_text(json.dumps([a.remote.safety_entries for a in adapters],indent=2)+'\n')
                if trace_scratch:(out/'scratch-row-observations.json').write_text(json.dumps([a.remote.scratch_rows for a in adapters])+'\n')
                for a in reversed(adapters):stop_observer(a)
                for remote,raw_extra in reversed(extra_saved):
                    remote.write(HEAP+0x10000,raw_extra);assert remote.read(HEAP+0x10000,len(raw_extra))==raw_extra
                (out/'extra-heap-caller-lease.json').write_text(json.dumps(dict(result='PASS_RESTORED',range_start=hex(HEAP+0x10000),bytes_per_guest=heap_bytes-0x10000,three_actual_guest_ranges_restored=True,heap_initialized_before_InitGUI=True,live_GUI_heap_reinitialized=False),indent=2)+'\n')
        report={'result':'PASS','ordinary_scenarios':len(cases),'cases':cases,'physical_device':False,'handlers_used':False,'strict_full_snapshot_equality':True,'known_baseline1000_tail_observation_is_not_masked':True,'whole_system_C_complete':False}
        (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n');return report
    finally:
        for g in guests:del g.fillbox_inputs

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--reuse-moved',type=Path);p.add_argument('--inputs',action='store_true');p.add_argument('--advanced',action='store_true');p.add_argument('--boundaries',action='store_true');p.add_argument('--trace-scratch',action='store_true');p.add_argument('--legacy-inputs',action='store_true');p.add_argument('--heap-bytes',type=lambda x:int(x,0),choices=(0x10000,0x40000),default=0x10000);p.add_argument('--styles',default='0x800,0,0x2000,0x2800,0x1000,0x820');a=p.parse_args();out=a.out;out.mkdir(parents=True,exist_ok=False)
    profile=S/'firmware-rebuild/profiles/system-c-recovery-9288s.json';spec=json.loads(profile.read_text());build=S/'firmware-rebuild/build/system-linked';primary=json.loads((build/'C/C-probe.json').read_text())
    receipt=json.loads((build/'system-C-build-validation.json').read_text())
    binding={k:receipt[k]for k in ('C_profile_sha256','C_sources_sha256','C_headers_sha256','output_sha256')}
    if a.reuse_moved:
        assert json.loads((a.reuse_moved/'product-source-binding.json').read_text())==binding,'moved module belongs to a different product source'
        shutil.copytree(a.reuse_moved,out/'moved');moved=json.loads((out/'moved/C-probe.json').read_text());assert moved['profile_sha256']==hashlib.sha256(profile.read_bytes()).hexdigest();assert moved['sha256']==hashlib.sha256((out/'moved/C-probe.bin').read_bytes()).hexdigest()
    else:moved=link_C(out/'moved',address=choose_isolated_moved_address(primary),profile=profile,image_link=True)
    (out/'moved/product-source-binding.json').write_text(json.dumps(binding,indent=2)+'\n')
    lookup=[expand_provider_aliases(spec,original_provider_symbols(spec))]+[expand_provider_aliases(spec,selected_C_provider_symbols(spec,{**m['symbols'],**m.get('CPU_labels',{}),**m.get('C_support',{})}))for m in(primary,moved)]
    module=SimpleNamespace(REQUIRED_FRESH_HARDWARE_GUESTS=True,DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True,REQUIRE_NO_PHYSICAL_INTERRUPTS=True,GUEST_INPUT_CONTEXT='gui_lifecycle_inputs')
    dedicated=DedicatedFamilyGuests(OracleGuest,config.SOURCE,build/'kernel-system-C.bin',{'qemu_args':REQUIRED_GUEST_QEMU_ARGS},spec,lookup,moved,out/'moved/C-probe.bin',out,primary=primary,primary_binary=build/'C/C-probe.bin')
    with dedicated('GUI_lifecycle58',module)as guests:run(guests,lookup,out,spec,[int(x,0)for x in a.styles.split(',')],a.inputs,a.advanced,a.boundaries,a.trace_scratch,a.heap_bytes,a.legacy_inputs)
if __name__=='__main__':main()
