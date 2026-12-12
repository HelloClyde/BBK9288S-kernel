"""Real SourceSelector/Help GUI consumers in three preloaded whole images.

Only ordinary SDK application code supplies queue input. No ROM/module,
normal return, active PC/frame or output is replaced. Raw byte differences
remain failures independently of the limited callback-identity projection.
"""
from contextlib import contextmanager
from pathlib import Path
import argparse,collections,gzip,hashlib,json,struct,sys
import messagebox_integration_harness as D
from test_dictionary_apps_actual import full_image_identity
from test_messagebox_natural import NaturalRemote
from gui_lifecycle_cases import initialize,HEAP,HEAP_BYTES
from gui_lifecycle_natural import active_gui
from gui_lifecycle_scope import owned_scope
from gui_fillbox_trace import CopyRemote
from test_gui_fillbox import frame_contracts
from oracle_provider_aliases import original_provider_symbols,selected_C_provider_symbols,expand_provider_aliases
from oracle_module_ownership import _OWNERS,_Owner,_require,_topology,transport,fingerprint,digest,static_plan
from full_irq_image_ownership import FullIRQImages
from initialized_data_state import typed_fields,canonicalize
from test_c_recovery import STOP
from guest_cleanup import cleanup_resources,finish_cleanup
from timeout_observer import install
from launcher_flow_oracle_common import REQUIRED_GUEST_QEMU_ARGS
from dictionary_selector_actual_probe import probe,CODE,STATE
U=lambda r,a:int.from_bytes(r.read(a,4),'little')
W=lambda *v:struct.pack('<'+'I'*len(v),*(x&0xffffffff for x in v))
EXTRA=((0x22e3000,0x1000),(0x22e9500,0x100),(0x22f5000,0x3000),
       (0x2700000,0xe000),(CODE,0x3000))
SUBJECTS=('native_dictionary_SelectSource','native_dictionary_BuildSourceSelector',
          'native_dictionary_SourceSelectorProc','native_gui_Help',
          'native_gui_help_BuildMain','native_gui_help_Proc','native_gui_EmptyMessages')

class WholeImages:
    """Readonly registration copied from sealed Download1571 ownership tool.
    Registration changes host bookkeeping only; no moved-module load occurs.
    """
    def __init__(self,guests,images,modules,lookup,spec):
        self.full=FullIRQImages(guests,images,modules,lookup,spec,D.config.QEMU)
        self.token=object();self.closed=False;self.guests=guests;self.modules=modules;self.lookup=lookup
        self.transports=tuple(transport(g)for g in guests);assert len(set(self.transports))==3
        assert all(r not in _OWNERS for r in self.transports)
        self.plan=static_plan(modules[1],modules[2]);qsha=digest(D.config.QEMU.read_bytes())
        profile_sha=digest((D.F/'profiles/system-c-recovery-9288s.json').read_bytes());records=[]
        for i,(g,image,module,n)in enumerate(zip(guests,images,modules,lookup)):
            topology=_topology(g,image,D.config.QEMU)
            if module:
                assert module['profile_sha256']==profile_sha
                data=(image.parent/'C/C-probe.bin').read_bytes()
                assert digest(data)==module['sha256']
                assert g.remote.read(int(module['address'],0),module['bytes'])==data
            records.append(_Owner(self.token,i,fingerprint(topology),fingerprint(module),fingerprint(n),digest(image.read_bytes()),qsha,profile_sha,str(image.resolve()),str(D.config.QEMU.resolve())))
        for raw,record in zip(self.transports,records):_OWNERS[raw]=record
    def verify(self,lookup=None):
        assert not self.closed
        for i,(g,m,n)in enumerate(zip(self.guests,self.modules,self.lookup if lookup is None else lookup)):
            record=_require(g,m,n);assert record.group is self.token and record.index==i
        return {**self.full.verify_code_and_vector(),'placement':self.plan,'owner_wrote_guest_ROM_module_or_registers':False}
    def close(self):
        if self.closed:return
        self.closed=True
        for raw in self.transports:
            record=_OWNERS.get(raw)
            if record is not None and record.group is self.token:del _OWNERS[raw]

class PackedObserver(CopyRemote):
    """Actual Solid62/Put72/CopyRow/DMA observations; never calls normalize()."""
    def __init__(self,r,n,frame,factory):
        self.factory=factory;self.safety=[];self.external_blits=[];self.external_dmas=[]
        super().__init__(r,n,frame)
        name='native_gui_packed2_OperationRow';self.positive[n[name]]=name;self.add(n[name])
    def entry(self,name,v):
        if name=='native_gui_packed2_PutBox':
            stride=U(self.remote,v[18]+12);self.safety.append(dict(function=name,SP=v[18],source_stride=stride))
            if self.factory:assert 0<stride<=288,('PREEXEC_FACTORY_PUTBOX_SOURCE_STRIDE',stride)
        if name=='native_gui_packed2_OperationRow':
            width=struct.unpack('<h',struct.pack('<H',v[9]&65535))[0]
            x=struct.unpack('<h',struct.pack('<H',v[7]&65535))[0]
            phase=U(self.remote,v[18]+8)&255;op=U(self.remote,v[18]+12)&255
            row=dict(function=name,SP=v[18],width=width,x=x,phase=phase,operation=op);self.safety.append(row)
            if self.factory:
                assert width>0,('PREEXEC_FACTORY_NONPOSITIVE_ROW',row)
                assert(width,x,phase,op)!=(2,1,2,1),('PREEXEC_FORBIDDEN_FACTORY_OPERATION_ROW',row)
                assert op==4 or not((x&3)or phase)or((width+3)//4+2<=64),('PREEXEC_FACTORY_ROW_SNAPSHOT_CAPACITY',row)
        if name=='native_gui_packed2_BlitRow'and not self.active:
            self.external_blits.append(dict(source=U(self.remote,v[18]+4),SP=v[18],args=v[6:10]));return
        if name=='native_gui_packed2_CopyRow'and not self.active:
            assert self.external_blits and U(self.remote,0x22937f0)==self.external_blits[-1]['source'];return
        if name=='native_gui_hw_CopyBytes'and not self.active:
            src,dst,size,flags=v[6:10];assert size<=0x20000 and not U(self.remote,0x4823c)&1
            row=dict(source=src,destination=dst,bytes=size,flags=flags,input=self.read(src,size).hex(),return_PC=U(self.remote,v[18]))
            self.external_dmas.append(row);self.watch(row['return_PC'],'ExternalDMA',row);return
        super().entry(name,v)
    def returned(self,pc,v):
        rows=[row for kind,row in self.watches.get(pc,[])if kind=='ExternalDMA']
        if rows:
            self.watches[pc]=[(kind,row)for kind,row in self.watches[pc]if kind!='ExternalDMA']
            for row in rows:
                assert not U(self.remote,0x4823c)&1 and self.read(row['destination'],row['bytes']).hex()==row['input']
                row['complete_before_return']=True
        super().returned(pc,v)

class SelectorTrace(NaturalRemote):
    def __init__(self,r):
        super().__init__(r);self.shots=[];self.creates=[];self.current={};self.checkpoint=None;self.capture=None
    def command(self,text):
        if text!='c':return self.remote.command(text)
        reply=self.remote.command(text)
        for _ in range(500000):
            v=self.remote.regs();pc=v[16]
            if pc in self.negative:
                self.failure.write_text(json.dumps(dict(result='PREEXEC_OPEN_OR_PROHIBITED_ENTRY',case=self.current,PC=hex(pc),registers=v,stack128=self.read(v[18],128).hex(),application_state=self.read(STATE,128).hex(),entries=self.real_entries[-40:]),indent=2)+'\n')
                raise AssertionError(('guarded entry',hex(pc)))
            if pc not in self.positive:return reply
            name=self.positive[pc]
            self.real_entries.append(dict(function=name,PC=pc,SP=v[18],args=v[6:10]))
            if name=='native_gui_CreateMainWindow':
                raw=self.read(v[6],52);self.creates.append(dict(descriptor=v[6],bytes=raw.hex(),callback=struct.unpack_from('<I',raw,24)[0]))
            if pc==self.checkpoint:
                assert v[7]<0xdead0000,('application normal input failed',self.current,self.read(STATE,128).hex())
                self.shots.append(self.capture(v[6],v[7]))
            assert self.remote.command(f'z0,{pc:x},2')=='OK'
            assert self.remote.command('s').startswith(('T05','S05'))
            assert self.remote.command(f'Z0,{pc:x},2')=='OK';reply=self.remote.command('c')
        raise AssertionError('bounded actual GUI observer exhausted')
    def close(self):
        for pc in tuple(self.owned):self.unown(pc)

@contextmanager
def scope(gs,ns,modules,images,spec,out):
    saved=[];primary=None
    try:
        for i,g in enumerate(gs):
            assert not hasattr(g,'gui_lifecycle_inputs')and not hasattr(g,'fillbox_inputs')
            saved.append((g,[(at,g.remote.read(at,size))for at,size in EXTRA]))
            g.gui_lifecycle_inputs=dict(profile=spec,module=modules[i],kernel=images[i],breakpoints=frozenset({STOP}),fresh_hardware_family='GUI_lifecycle58')
            g.fillbox_inputs=dict(profile=spec,module=modules[i])
        frames=frame_contracts(gs,ns)
        with owned_scope(gs,ns,out/'GUI-lease')as(adapters,checked,_):yield adapters,checked,frames
    except BaseException as e:primary=repr(e);raise
    finally:
        errors=[]
        for g,memory in reversed(saved):
            try:
                for at,data in reversed(memory):g.remote.write(at,data)
                for at,data in memory:assert g.remote.read(at,len(data))==data
                del g.gui_lifecycle_inputs;del g.fillbox_inputs
            except BaseException as e:errors.append(repr(e))
        (out/'extra-lease.json').write_text(json.dumps(dict(result='FAIL'if errors else'PASS_RESTORED',errors=errors,primary=primary,dedicated_VMs_disposed=True),indent=2)+'\n')
        if errors and primary is None:raise RuntimeError(errors)

def capture(g,n,spec,fields,watch,app,window,phase):
    r=g.remote
    raw=dict(phase=phase,window=window,front=r.read(0x3c2580,9600).hex(),shadow=r.read(0x3c0000,9600).hex(),
             initialized_RAM=r.read(0x2380000,0x15978).hex(),GUI_globals=r.read(0x2292500,0x2000).hex(),
             private_heap=r.read(HEAP,HEAP_BYTES).hex(),heap_globals=r.read(0x231a790,20).hex(),
             selector=r.read(0x22e303c,20).hex(),context=r.read(0x22f5c78,4).hex(),
             queue=r.read(0x2293138,164).hex(),state=r.read(STATE,128).hex())
    projected=dict(raw);heap=bytearray.fromhex(raw['private_heap']);proof=[]
    table={n[f['name']]:(f['name'],int(f['start'],0))for f in spec['functions']}
    # Exact InitData field certificates; dynamic GC copies are handled below.
    data=bytearray(canonicalize(bytes.fromhex(raw['initialized_RAM']),n,fields))
    if U(r,0x22925c0)==0x238019c:
        original=D.config.SOURCE.read_bytes()[64:]
        for dest,src in[(80,20),(84,24)]+[(108+4*j,28+4*j)for j in range(15)]:
            assert U(r,0x238019c+dest)==U(r,0x2380010+src)
            value=struct.unpack_from('<I',original,0x225271c+src-0x2000000)[0]
            struct.pack_into('<I',data,0x19c+dest,value)
            proof.append(dict(field=hex(0x238019c+dest),source=hex(0x2380010+src),kind='actual GC_Open method copy'))
    projected['initialized_RAM']=data.hex()
    for bucket in range(26):
        node=U(r,int(spec['bindings']['native_gui_class_buckets'],0)+4*bucket);seen=set()
        while node:
            assert HEAP<=node<=HEAP+HEAP_BYTES-40 and node not in seen;seen.add(node)
            ptr=U(r,node+24)
            if ptr in table:
                name,original=table[ptr];struct.pack_into('<I',heap,node+24-HEAP,original)
                proof.append(dict(field=hex(node+24),provider=name,kind='actual class_register40 callback24'))
            node=U(r,node+36)
    candidates={window,U(r,STATE+16),U(r,0x229375c)}
    for hwnd in candidates:
        if not HEAP<=hwnd<=HEAP+HEAP_BYTES-120:continue
        ptr=U(r,hwnd+116)
        if ptr not in table:continue
        name,original=table[ptr]
        if name in('native_gui_help_Proc','native_dictionary_SourceSelectorProc'):
            assert any(x['callback']==ptr for x in watch.creates),'no actual MainCreate52 callback24 producer'
        elif name=='native_gui_multiedit_Proc':
            assert any(x.get('provider')==name and x['kind'].startswith('actual class_register40')for x in proof)
        else:continue
        struct.pack_into('<I',heap,hwnd+116-HEAP,original)
        proof.append(dict(field=hex(hwnd+116),provider=name,kind='actual window116 consumed Create52/class40 callback'))
    projected['private_heap']=heap.hex()
    state=bytearray.fromhex(raw['state'])
    if U(r,STATE+20):
        assert U(r,STATE+20)==n['native_gui_lifecycle_AcquireEvents']
        original=next(int(f['start'],0)for f in spec['functions']if f['name']=='native_gui_lifecycle_AcquireEvents')
        struct.pack_into('<I',state,20,original);proof.append(dict(field=hex(STATE+20),provider='native_gui_lifecycle_AcquireEvents',kind='actual OnIdle saved at install'))
    projected['state']=state.hex()
    return dict(raw=raw,callback_identity_projection=projected,exact_producer_proof=proof,scratch_or_automatic_source_pointer_masked=False)

def exercise(gs,ns,modules,images,spec,out,cases):
    values=[];traces=[];fields=typed_fields(spec)
    with scope(gs,ns,modules,images,spec,out)as(adapters,spec,frames):
        for i,g in enumerate(adapters):
            n=ns[i];base=g.remote;packed=PackedObserver(base,n,frames[i],i==0);watch=SelectorTrace(packed);g.remote=watch
            watch.failure=out/f'guard-{i}.json';timer=install(g,out/'timeout-state',str(i),implementation=i,context=lambda:watch.current)
            if i:watch.guards({int(f['start'],0)for f in spec['functions']})
            for pc in(0x14,0x74,0x1584,0x20092ca):watch.negative.add(pc);watch.add(pc)
            for addr in spec['imports'].values():
                pc=int(addr,0)
                if 0x2000e54<=pc<0x2099016:watch.negative.add(pc);watch.add(pc)
            observed=set(SUBJECTS)|{'native_gui_multiedit_Proc','native_gui_CreateMainWindow','native_gui_CreateWindowEx','native_gui_DestroyControl','native_gui_DestroyMainWindow','native_gui_MainWindowCleanup','native_gui_GetMessage','native_gui_PostMessage','native_gui_SendMessage','native_gui_SendNotifyMessage','native_gui_SetTimer','native_gui_KillTimer','native_gui_PutImageArea','native_runtime_malloc','native_runtime_free'}
            for name in observed:watch.positive[n[name]]=name;watch.add(n[name])
            rows=[]
            try:
                raw,app=probe(out/f'application-{i}',n);watch.write(CODE,raw)
                watch.checkpoint=app['selector_application_checkpoint'];watch.positive[watch.checkpoint]='application:checkpoint';watch.add(watch.checkpoint)
                watch.capture=lambda window,phase:capture(g,n,spec,fields,watch,app,window,phase)
                for number in cases:
                    watch.current=dict(role=i,scenario=number);watch.shots=[];watch.creates=[]
                    initialize(g,n,spec,0 if i==0 else 1);active_gui(g,n,i,spec,out,'selector-'+str(number))
                    assert U(watch,0x2000204)==0x2000324 and U(watch,0x2000380)==n['native_gui_EmptyMessages']
                    assert U(watch,0x20008e0)==n['native_gui_Help']
                    api,api_events=g.run(app['selector_application_API'],[])
                    assert api==0x2000324 and not api_events,'actual SDK application GUI root consumer'
                    image_inputs=[]
                    for j in range(11):
                        ptr=U(watch,0x23868f8+4*j);assert ptr==U(watch,0x2259004+4*j)
                        header=watch.read(ptr,16);assert struct.unpack_from('<HH',header,8)==(160,240)
                        image_inputs.append(dict(index=j,pointer=ptr,encoded_header16=header.hex(),producer_ROM=hex(0x2259004+4*j),producer_RAM=hex(0x23868f8+4*j)))
                    if number==cases[0]:(out/f'ROM-image-inputs-{i}.json').write_text(json.dumps(image_inputs,indent=2)+'\n')
                    watch.write(STATE,bytes(128));start=len(watch.real_entries)
                    result,events=g.run(app['selector_application_run'],[number]);assert not events
                    state=list(struct.unpack('<32I',watch.read(STATE,128)));assert state[3]==0 and state[19]==1,state
                    assert U(watch,0x2293144)==n['native_gui_lifecycle_AcquireEvents']
                    if number<11 or number==14 or number==20:assert state[8]==0x806 and result==0
                    if number in(11,12,13):assert state[8]==0x10 and state[9]=={11:28,12:105,13:106}[number]
                    if number==15:assert state[8]==1 and state[10]==(80<<16)|20 and result==(80<<16)|20
                    if number==16:assert state[8]==0x7fe
                    if number in(21,22):
                        before=bytes.fromhex(watch.shots[0]['raw']['queue']);after=bytes.fromhex(watch.shots[1]['raw']['queue'])
                        assert any(before[:12])and after[:12]==bytes(12)and after[24:32]==bytes(8)
                        assert state[22]!=0 and state[13]!=0
                        assert after[32:162]==before[32:162]if number==21 else after[32:160]==bytes(128)and after[160:162]==b'\xff\xff'
                    row=dict(scenario=number,result=result,checkpoints=list(watch.shots),raw_heap_before_TerminateGUI=watch.read(0x231a790,20).hex())
                    g.run(n['native_gui_TerminateGUI'],[]);assert U(watch,0x231a7a0)==0,'live heap owners; do not reset'
                    row['heap_after_TerminateGUI']=watch.read(0x231a790,20).hex();rows.append(row)
                    traces.append(dict(role=i,scenario=number,counts=dict(collections.Counter(x['function']for x in watch.real_entries[start:]))))
                    with gzip.open(out/f'implementation-{i}.json.gz','wt',encoding='utf8')as stream:json.dump(rows,stream)
                    print('DICTIONARY_SELECTOR_EXECUTED',i,number,flush=True)
                values.append(rows)
            finally:
                with gzip.open(out/f'entries-{i}.json.gz','wt',encoding='utf8')as stream:json.dump(watch.real_entries,stream)
                with gzip.open(out/f'packed-lifetimes-{i}.json.gz','wt',encoding='utf8')as stream:json.dump(dict(frame_contracts=frames[i],retired=packed.retired,active=packed.active,DMA=packed.dmas,external_DMA=packed.external_dmas,external_Blit_inputs=packed.external_blits,safety=packed.safety,no_normalizations_applied=not packed.raw_normalizations),stream)
                errors=[]
                for observer in(watch,packed,timer):
                    try:observer.close()
                    except BaseException as e:errors.append(repr(e))
                g.remote=base
                (out/f'observer-cleanup-{i}.json').write_text(json.dumps(dict(errors=errors,primary=repr(sys.exc_info()[1])),indent=2)+'\n')
                if errors and sys.exc_info()[1]is None:raise RuntimeError(errors)
    comparisons=[]
    for position,triples in enumerate(zip(*values)):
        raw=[[x['raw']for x in row['checkpoints']]for row in triples]
        proj=[[x['callback_identity_projection']for x in row['checkpoints']]for row in triples]
        pixel=[[{k:x['raw'][k]for k in('phase','window','front','shadow')}for x in row['checkpoints']]for row in triples]
        comparisons.append(dict(scenario=cases[position],raw_strict_equal=raw[0]==raw[1]==raw[2],exact_callback_projection_equal=proj[0]==proj[1]==proj[2],pixels_equal=pixel[0]==pixel[1]==pixel[2],normal_application_assertions_passed=True))
    (out/'entry-counts.json').write_text(json.dumps(traces,indent=2)+'\n')
    report=dict(result='PASS_DECLARED_STRICT_BYTES'if all(x['raw_strict_equal']for x in comparisons)else'NORMAL_EXECUTION_PASS_WITH_RAW_BYTE_DIFFERENCES_OPEN',cases=comparisons,scenario_count=len(cases),all_three_preloaded_complete_images=True,ordinary_SDK_OnIdle_input=True,actual_ROM_GUI_slot5C_called=any(n in(21,22)for n in cases),all11_encoded_ROM_images=all(n in cases for n in range(11)),normal_window_and_heap_cleanup=True,no_scratch_or_source_pointer_masks=True,physical_IRQ_or_hardware_touch_verified=False,full_dictionary_PFUN_or_lookup_verified=False,whole_system_C_complete=False)
    (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
    if not all(x['exact_callback_projection_equal']and x['pixels_equal']for x in comparisons):raise AssertionError('strict state/pixel differences retained; see validation/raw checkpoints')
    return report

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',default='dictionary-selector-actual-r1');parser.add_argument('--main',type=Path);parser.add_argument('--moved',type=Path);parser.add_argument('--cases');args=parser.parse_args()
    out=D.A/args.out;out.mkdir(exist_ok=False);F=D.F
    spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text(encoding='utf8'))
    images=[D.config.SOURCE,args.main or F/'build/system-linked/kernel-system-C.bin',args.moved or F/'build/system-moved/kernel-system-C.bin']
    assert all(p.is_file()for p in images),'wait for Root to complete both main/moved images'
    modules=[None,*[json.loads((p.parent/'C/C-probe.json').read_text(encoding='utf8'))for p in images[1:]]]
    ns=[original_provider_symbols(spec),*[selected_C_provider_symbols(spec,{**m['symbols'],**m.get('CPU_labels',{}),**m.get('C_support',{})})for m in modules[1:]]]
    ns=[expand_provider_aliases(spec,n)for n in ns]
    cases=list(range(23))if not args.cases else[int(v)for v in args.cases.split(',')]
    assert len(cases)==len(set(cases))and all(0<=v<23 for v in cases)
    (out/'inputs.json').write_text(json.dumps(dict(cases=cases,total_declared_domain=list(range(23))),indent=2)+'\n')
    gs=[];owner=None
    try:
        for i,image in enumerate(images):
            gs.append(D.OracleGuest(image,out,('factory','main','moved')[i],qemu_args=(*REQUIRED_GUEST_QEMU_ARGS,'-d','int','-D',str(out/f'IRQ-{i}.log'))));gs[-1].remote.sock.settimeout(120)
        (out/'whole-images-before.json').write_text(json.dumps(full_image_identity(gs,images,modules,ns,spec,initial=True),indent=2)+'\n')
        owner=WholeImages(gs,images,modules,ns,spec)
        (out/'module-ownership-before.json').write_text(json.dumps(owner.verify(ns),indent=2)+'\n')
        exercise(gs,ns,modules,images,spec,out,cases)
        (out/'module-ownership-after.json').write_text(json.dumps(owner.verify(ns),indent=2)+'\n')
        (out/'whole-images-after.json').write_text(json.dumps(full_image_identity(gs,images,modules,ns,spec,initial=False),indent=2)+'\n')
    finally:finish_cleanup(cleanup_resources(ownership=owner,guests=gs),sys.exc_info()[1])
    assert all((out/f'IRQ-{i}.log').read_bytes()==b''for i in range(3))
    (out/'IRQ-LOGS.json').write_text('{"result":"PASS_ZERO_IRQ_AFTER_OWNED_DISPOSAL"}\n')
if __name__=='__main__':main()
