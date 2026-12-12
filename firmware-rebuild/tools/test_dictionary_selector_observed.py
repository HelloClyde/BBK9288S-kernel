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

class _PackedObserverR1(CopyRemote):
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

class _SelectorTraceR1(NaturalRemote):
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

def _capture_r1(g,n,spec,fields,watch,app,window,phase):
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

TRACKED_WORDS=(0x229376c,0x22937f0)
R1_SHA='0adf71a1abcc2f6b5b859c529160d46002fc34043f74809d3293c6e35eeaba2d'

def packed_store_sites(n,spec,image,module):
    """Read-only instruction plans, not an instruction interpreter.

    Only real register-address word stores in the packed writer call closure
    get breakpoints. Unknown forms/indirect edges remain explicit gaps. Every
    accepted site is later executed by the CPU, including its actual EXT words.
    """
    from native_flow import Image
    with gzip.open(D.F/'build/system-linked/native/opcode-map.json.gz','rt')as f:ops=json.load(f)['entries']
    raw=image.read_bytes()[64:]
    start=0x2000e54 if module is None else int(module['address'],0)
    end=0x2099016 if module is None else start+module['bytes']
    im=Image(raw,0x2000000,start,end,ops)
    pending=[n['native_gui_packed2_BlitRow'],n['native_gui_packed2_CopyRow']]
    stop={n['native_gui_hw_CopyBytes']};seen=set();sites={};procedures=[];gaps=[]
    while pending:
        at=pending.pop()
        if at in seen or at in stop:continue
        if len(seen)>=32:raise AssertionError('bounded packed store closure exceeded32 procedures')
        if not im.inside(at):gaps.append(dict(kind='outside-packed-code-window',entry=hex(at)));continue
        seen.add(at);flow=im.trace(at)
        procedures.append(dict(entry=hex(at),instructions=len(flow['instructions']),calls=[hex(x)for x in flow['calls']],unresolved=flow['unresolved']))
        gaps+=flow['unresolved']
        pending.extend(x for x in flow['calls']if x not in stop)
        for ins in flow['instructions'].values():
            if not ins.text.startswith('ld.w ['):continue
            if ins.word&0xff00!=0x3c00:
                if ins.word&0xfc00!=0x5c00:gaps.append(dict(kind='unprobed-store-form',PC=hex(ins.address),text=ins.text))
                continue
            offset=0 if not ins.ext else ins.ext[0]if len(ins.ext)==1 else(ins.ext[0]<<13)|ins.ext[1]
            sites[ins.address]=dict(address=ins.address,target_word_PC=ins.pc,end=ins.end,word=ins.word,EXT=list(ins.ext),text=ins.text,
                base_register=(ins.word>>4)&15,value_register=ins.word&15,byte_offset=offset,procedure_entry=at)
    assert sites,'no decoded packed register-store sites'
    return sites,dict(procedures=procedures,site_count=len(sites),gaps=gaps,
        coverage='only decoded packed writer closure; arbitrary external/same-value writers are not proved absent',
        global_last_writer_proved=False)

class ChronologyRemote:
    """Innermost read-only chronology observer. Never writes CPU registers.

    Source fields use real instruction-before/store-after observations, not a
    data-watchpoint stop-PC guess. The same underlying CPU executes every EXT
    and store. Existing SDK input writes are forwarded unchanged and labelled.
    """
    def __init__(self,r,n,spec,image,module,role):
        self.remote=r;self.n=n;self.spec=spec;self.role=role;self.packed=None;self.watch=None
        self.seq=0;self.events=[];self.checkpoints=[];self.latest={};self.last_values={a:U(r,a)for a in TRACKED_WORDS};self.body_counts=collections.Counter()
        self.owned_completed=0;self.external_completed=0;self.owned_dma_index={};self.external_dma_index={}
        self.allocator_hints={};self.gaps_by_field={a:[]for a in TRACKED_WORDS}
        self.return_sites={};self.active_blits=[];self.windows={};self.window_history=[];self.previous_counts={}
        self.sites,self.coverage=packed_store_sites(n,spec,image,module)
        self.owned_sites=set();self.external={STOP}
        self.life_entries={n[k]:k for k in('native_gui_CreateMainWindow','native_gui_DestroyMainWindow','native_gui_MainWindowCleanup')}
        for pc in self.sites:self._own(pc)
    def __getattr__(self,name):return getattr(self.remote,name)
    def _own(self,pc):
        if pc not in self.owned_sites:
            assert self.remote.command(f'Z0,{pc:x},2')=='OK';self.owned_sites.add(pc)
    def _release(self,pc):
        if pc in self.owned_sites and pc not in self.sites and pc not in self.return_sites:
            if pc not in self.external:assert self.remote.command(f'z0,{pc:x},2')=='OK'
            self.owned_sites.remove(pc)
    def stamp(self,kind,**payload):
        self.seq+=1
        row=dict(seq=self.seq,kind=kind,role=self.role,case=dict(self.watch.current)if self.watch is not None else {},**payload)
        self.events.append(row);return row
    def counts(self):
        p=self.packed
        if p is None:return {}
        return dict(retired=len(p.retired),owned_DMA=len(p.dmas),owned_DMA_completed=self.owned_completed,
            external_DMA=len(p.external_dmas),external_DMA_completed=self.external_completed,
            external_blit=len(p.external_blits),internal_blit=len(p.rows),CopyRow_entries=self.body_counts['native_gui_packed2_CopyRow'],
            BlitRow_entries=self.body_counts['native_gui_packed2_BlitRow'],active_frames=len(p.active),active_blit_spans=len(self.active_blits))
    def allocator_record(self,address):
        if not HEAP<=address<HEAP+HEAP_BYTES:return dict(address=address,status='outside_fixture_heap',record=None)
        controls=list(struct.unpack('<5I',self.remote.read(0x231a790,20)))
        result=dict(address=address,allocator_controls=controls,record=None)
        first,high,end,low,count=controls
        if count>HEAP_BYTES//8 or not HEAP<=high<=HEAP+HEAP_BYTES:return {**result,'status':'untrusted_allocator_bounds'}
        hint=self.allocator_hints.get(address)
        addresses=([hint]if hint is not None and high-8*count<=hint<=high-8 else[])
        addresses+=(high-8*(j+1)for j in range(count)if high-8*(j+1)!=hint)
        for at in addresses:
            j=(high-at)//8-1
            if not HEAP<=at<=HEAP+HEAP_BYTES-8:return {**result,'status':'allocator_record_outside_heap'}
            base,size=struct.unpack('<2I',self.remote.read(at,8));length=size&~1
            if base<=address<base+length:
                self.allocator_hints[address]=at
                return {**result,'status':'record_found','record_read_at_this_observation':True,'hint_is_not_cached_ownership':True,
                    'record':dict(index=j,table_address=at,data=base,size_flags=size,bytes=length,allocated=bool(size&1),exact_base=base==address)}
        return {**result,'status':'no_containing_record'}
    def note_values(self,where):
        for address in TRACKED_WORDS:
            now=U(self.remote,address)
            if now!=self.last_values[address]:
                gap=self.stamp('UNATTRIBUTED_FIELD_TRANSITION',field=address,before=self.last_values[address],after=now,observed_at=where,
                    instruction_writer_proved=False);self.gaps_by_field[address].append(gap['seq'])
                self.last_values[address]=now
    def source_context(self,value):
        p=self.packed;owners=[]
        if p is not None:
            for owner in p.active:
                if owner['frame_first']<=value<owner['frame_end']:
                    owners.append(dict(id=owner['id'],owner_function=owner['owner_function'],entry_SP=owner['entry_SP'],frame_first=owner['frame_first'],frame_end=owner['frame_end'],temporary_bytes=owner['temporary_bytes'],actual_Blit_sources=list(owner['sources']),value_is_actual_Blit_source=value in owner['sources']))
        return dict(active_frame_matches=owners,active_blit_span_ids=[x['seq']for x in self.active_blits],
                    allocator=self.allocator_record(value),persistent_row_scratch=0x22937a4<=value<0x22937e4)
    def _pending_return(self,pc,kind,v,**payload):
        row=self.stamp(kind,entry_PC=v[16],entry_SP=v[18],return_PC=pc,**payload)
        self.return_sites.setdefault(pc,[]).append(row);self._own(pc);return row
    def life_entry(self,v):
        name=self.life_entries[v[16]];ret=U(self.remote,v[18]);h=v[6]
        if name=='native_gui_CreateMainWindow':
            raw=self.remote.read(h,52)
            self._pending_return(ret,'MAIN_CREATE_ENTRY',v,descriptor=h,descriptor52=raw.hex(),callback24=struct.unpack_from('<I',raw,24)[0])
        else:
            callback=U(self.remote,h+116)if HEAP<=h<=HEAP+HEAP_BYTES-120 else None
            self._pending_return(ret,'MAIN_DESTROY_ENTRY'if name=='native_gui_DestroyMainWindow'else'MAIN_CLEANUP_ENTRY',v,
                window=h,callback116=callback,allocator=self.allocator_record(h),generation=self.windows.get(h,{}).get('generation'))
    def handle_returns(self,pc,v):
        rows=[x for x in self.return_sites.get(pc,[])if v[18]==x['entry_SP']+4]
        if not rows:return False
        self.return_sites[pc]=[x for x in self.return_sites[pc]if x not in rows]
        if not self.return_sites[pc]:del self.return_sites[pc]
        for source in rows:
            kind=source['kind'];ret=self.stamp(kind.replace('_ENTRY','_RETURN'),entry_event=source['seq'],PC=pc,SP=v[18],raw_R4=v[4])
            if kind=='MAIN_CREATE_ENTRY':
                h=v[4]
                if h not in(0,0xffffffff)and HEAP<=h<=HEAP+HEAP_BYTES-120:
                    actual=U(self.remote,h+116)
                    live=dict(generation=source['seq'],window=h,create_entry_seq=source['seq'],create_return_seq=ret['seq'],expected_callback24=source['callback24'],actual_callback116_at_return=actual,
                              callback_producer_verified=actual==source['callback24'],status='created_live',last_event=ret['seq'])
                    if h in self.windows and self.windows[h]['status']=='created_live':live['unclosed_previous_generation']=self.windows[h]['generation']
                    self.windows[h]=live;self.window_history.append(live)
                    ret.update(window=h,callback116=actual,callback_producer_verified=actual==source['callback24'],allocator=self.allocator_record(h))
                else:ret.update(create_failed_or_unclassified=True,handle=h)
            elif kind in('MAIN_DESTROY_ENTRY','MAIN_CLEANUP_ENTRY'):
                h=source['window'];live=self.windows.get(h)
                if live is not None and live['generation']==source.get('generation'):
                    if kind=='MAIN_DESTROY_ENTRY'and v[4]==1:live['status']='destroyed_not_cleaned'
                    if kind=='MAIN_CLEANUP_ENTRY':live['status']='cleanup_returned'
                    live['last_event']=ret['seq']
                ret.update(window=h,allocator=self.allocator_record(h),R4_consumed_as_result=kind=='MAIN_DESTROY_ENTRY')
            elif kind=='BLIT_ENTRY':
                self.active_blits=[x for x in self.active_blits if x['seq']!=source['seq']]
        self._release(pc);return True
    def blit_entry(self,v):
        span=self._pending_return(U(self.remote,v[18]),'BLIT_ENTRY',v,source_argument=U(self.remote,v[18]+4),args=v[6:10],
                                  active_owner_ids=[x['id']for x in self.packed.active])
        self.active_blits.append(span)
    def write(self,address,data):
        affected=[a for a in TRACKED_WORDS if address<a+4 and a<address+len(data)]
        before={a:U(self.remote,a)for a in affected};result=self.remote.write(address,data)
        for a in affected:
            now=U(self.remote,a);event=self.stamp('EXISTING_HOST_INPUT_WRITE',field=a,write_range=[address,len(data)],before=before[a],after=now,
                fixture_not_instruction_writer=True,forwarded_without_change=True)
            self.latest[a]=event;self.last_values[a]=now
        return result
    def execute_store(self,site,v):
        address=(v[site['base_register']]+site['byte_offset'])&0xffffffff
        affected=[a for a in TRACKED_WORDS if address<a+4 and a<address+4]
        if not affected:
            # Still execute the real first opcode, exactly as the base entry
            # observer does. No writer claim is made for an irrelevant site.
            assert self.remote.command(f'z0,{site["address"]:x},2')=='OK'
            reply=self.remote.command('s');assert reply.startswith(('T05','S05'))
            assert self.remote.command(f'Z0,{site["address"]:x},2')=='OK';return reply
        self.note_values('before-instrumented-store')
        before={a:U(self.remote,a)for a in affected};value=v[site['value_register']]&0xffffffff
        event=self.stamp('PACKED_STORE_BEFORE',instruction=site,effective_address=address,value=value,registers21=v,
                         fields_before=before,source_context=self.source_context(value))
        assert self.remote.command(f'z0,{site["address"]:x},2')=='OK'
        steps=[]
        for index in range(len(site['EXT'])+1):
            current=self.remote.regs();expected=site['address']+2*index
            if current[16]!=expected:raise AssertionError(('FAIL_OBSERVATION_EXT_POSITION',event['seq'],current[16],expected))
            reply=self.remote.command('s');assert reply.startswith(('T05','S05')),reply
            after=self.remote.regs();steps.append(dict(before_PC=expected,after_PC=after[16],raw_stop=reply))
            if after[16]in(0x14,0x74,0x1584):raise AssertionError(('FAIL_OBSERVATION_LOW_PC_AFTER_REAL_STORE',event['seq'],after))
        assert self.remote.command(f'Z0,{site["address"]:x},2')=='OK'
        for a in affected:
            actual=U(self.remote,a);old=bytearray(W(before[a]));payload=W(value)
            for j in range(4):
                if a<=address+j<a+4:old[address+j-a]=payload[j]
            expected=int.from_bytes(old,'little')
            written=self.stamp('PACKED_STORE_AFTER',before_event=event['seq'],field=a,before=before[a],after=actual,expected_store_value=expected,
                instruction=site,actual_CPU_steps=steps,actual_store_verified=actual==expected,source_context=event['source_context'],
                writer_coverage=self.coverage['coverage'],global_last_writer_proved=False)
            if actual!=expected:raise AssertionError(('FAIL_OBSERVATION_STORE_VALUE',written))
            self.latest[a]=written;self.last_values[a]=actual
        return steps[-1]['raw_stop']
    def command(self,text):
        if text.startswith(('Z0,','z0,')):
            pc=int(text.split(',')[1],16)
            if text.startswith('Z0,'):self.external.add(pc)
            else:self.external.discard(pc)
            if pc in self.owned_sites:
                return 'OK'
        if text=='s':
            current=self.remote.regs();pc=current[16]
            if pc in self.sites:return self.execute_store(self.sites[pc],current)
            if pc in self.owned_sites:
                assert self.remote.command(f'z0,{pc:x},2')=='OK'
                reply=self.remote.command('s')
                assert self.remote.command(f'Z0,{pc:x},2')=='OK';return reply
        reply=self.remote.command(text)
        if text!='c':return reply
        for _ in range(1000000):
            v=self.remote.regs();pc=v[16]
            if pc in self.life_entries:self.life_entry(v)
            returned=self.handle_returns(pc,v)
            if pc in self.external:return reply
            if pc in self.sites:
                self.execute_store(self.sites[pc],v);reply=self.remote.command('c');continue
            if returned:
                reply=self.remote.command('c');continue
            return reply
        raise AssertionError('FAIL_OBSERVATION_BOUNDED_EVENT_LOOP')
    def checkpoint(self,window,phase):
        self.note_values('checkpoint');counts=self.counts()
        cp=self.stamp('CHECKPOINT',window=window,phase=phase,counts=counts)
        latest=[]
        for a in TRACKED_WORDS:
            event=self.latest.get(a);now=U(self.remote,a)
            if event is not None:assert event['seq']<cp['seq']
            latest.append(dict(field=a,value=now,last_observed_write_event=None if event is None else event['seq'],
                last_observed_write=event,value_matches=None if event is None else event['after']==now,
                unattributed_transitions_since_write=[s for s in self.gaps_by_field[a]if event is None or s>event['seq']],
                provenance_scope='strictly earlier observed instruction/input write, never global-final address match',global_last_writer_proved=False))
        live=[]
        for h,row in self.windows.items():
            if row['status']=='cleanup_returned':continue
            live.append(dict(row,current_callback116=U(self.remote,h+116),allocator=self.allocator_record(h),active_window=h==window))
        result=dict(checkpoint_seq=cp['seq'],counts=counts,delta_since_previous_checkpoint={k:v-self.previous_counts.get(k,0)for k,v in counts.items()},
            source_words=latest,live_or_destroyed_not_cleaned_main_windows=live,
            active_owner_frames=json.loads(json.dumps(self.packed.active)),
            coverage=self.coverage,raw_fields_unchanged=True,new_projection_or_mask=False)
        self.previous_counts=counts;self.checkpoints.append(result);return result
    def delivery(self):
        return dict(events=self.events,checkpoints=self.checkpoints,store_site_plan=self.coverage,store_sites=list(self.sites.values()),
            window_history=self.window_history,pending_return_spans=[x for rows in self.return_sites.values()for x in rows],
            active_blit_spans=self.active_blits,no_register_or_PC_or_result_backfill=True,new_projection_or_mask=False,
            global_last_writer_proved=False,data_watchpoint_stop_semantics_assumed=False)
    def close(self):
        for pc in tuple(self.owned_sites):
            if pc not in self.external:assert self.remote.command(f'z0,{pc:x},2')=='OK'
        self.owned_sites.clear()

class PackedObserver(_PackedObserverR1):
    def __init__(self,r,n,frame,factory):
        self.chronology=r;super().__init__(r,n,frame,factory);r.packed=self
    def entry(self,name,v):
        self.chronology.note_values('packed-entry:'+name)
        old_owned=len(self.dmas);old_external=len(self.external_dmas)
        super().entry(name,v)
        for i in range(old_owned,len(self.dmas)):self.chronology.owned_dma_index[id(self.dmas[i])]=i
        for i in range(old_external,len(self.external_dmas)):self.chronology.external_dma_index[id(self.external_dmas[i])]=i
        self.chronology.body_counts[name]+=1
        event=self.chronology.stamp('PACKED_BODY_ENTRY',function=name,PC=v[16],SP=v[18],counts=self.chronology.counts())
        if name=='native_gui_packed2_BlitRow':self.chronology.blit_entry(v)
        if name=='native_gui_hw_CopyBytes':event.update(source=v[6],destination=v[7],bytes=v[8],flags=v[9])
    def returned(self,pc,v):
        before=self.chronology.counts()
        tags=list(self.watches.get(pc,[]))
        pending_owned=[row for kind,row in tags if kind=='DMA'and not row.get('complete_before_return')]
        pending_external=[row for kind,row in tags if kind=='ExternalDMA'and not row.get('complete_before_return')]
        super().returned(pc,v)
        owned_now=[self.chronology.owned_dma_index[id(row)]for row in pending_owned if row.get('complete_before_return')]
        external_now=[self.chronology.external_dma_index[id(row)]for row in pending_external if row.get('complete_before_return')]
        self.chronology.owned_completed+=len(owned_now);self.chronology.external_completed+=len(external_now)
        self.chronology.note_values('packed-return')
        self.chronology.stamp('PACKED_RETURN_OBSERVED',PC=pc,SP=v[18],counts_before=before,counts_after=self.chronology.counts(),
            retired_now=[dict(id=x['id'],owner_function=x['owner_function'],entry_SP=x['entry_SP'],frame_first=x['frame_first'],frame_end=x['frame_end'],sources=list(x['sources']))for x in self.retired[before['retired']:]],
            owned_DMA_completed_now=owned_now,external_DMA_completed_now=external_now)

class SelectorTrace(_SelectorTraceR1):
    def __init__(self,r):
        super().__init__(r);self.chronology=r.chronology;self.chronology.watch=self

def capture(g,n,spec,fields,watch,app,window,phase):
    result=_capture_r1(g,n,spec,fields,watch,app,window,phase)
    result['read_only_chronology']=watch.chronology.checkpoint(window,phase)
    return result

def static_observer_checks():
    import ast,copy
    root=Path(__file__).parent;old_path=root/'test_dictionary_selector_actual.py'
    assert hashlib.sha256(old_path.read_bytes()).hexdigest()==R1_SHA,'frozen r1 changed'
    old=ast.parse(old_path.read_text(encoding='utf8'));new=ast.parse(Path(__file__).read_text(encoding='utf8'))
    def definition(tree,name):return next(x for x in tree.body if isinstance(x,(ast.ClassDef,ast.FunctionDef))and x.name==name)
    pairs=[('WholeImages','WholeImages'),('scope','scope'),('capture','_capture_r1'),('PackedObserver','_PackedObserverR1'),('SelectorTrace','_SelectorTraceR1')]
    for original,observed in pairs:
        a=definition(old,original);b=copy.deepcopy(definition(new,observed));b.name=a.name
        assert ast.dump(a,include_attributes=False)==ast.dump(b,include_attributes=False),(original,observed)
    for cls in('ChronologyRemote','PackedObserver','SelectorTrace'):
        for node in ast.walk(definition(new,cls)):
            if isinstance(node,ast.Call)and isinstance(node.func,ast.Attribute):
                assert node.func.attr not in('setregs','normalize'),('observer mutates CPU or projects',cls,node.func.attr)
    assert TRACKED_WORDS==(0x229376c,0x22937f0)
    assert definition(new,'capture').body[0].value.func.id=='_capture_r1'
    for filename,want in [('dictionary_selector_actual_probe.py','f3fabc00437c8f8c53476ef8e0af2615161c3a22fc1bc8de0ace7389a2831c60'),
                          ('dictionary_selector_application.c','b9ae9f849738b5c3cf7f8167fe3a8e5e8d5c74210c11500eea702e64330148db')]:
        assert hashlib.sha256((root/filename).read_bytes()).hexdigest()==want,'frozen SDK input file changed'
    class WithoutObservations(ast.NodeTransformer):
        def visit_Assign(self,node):
            if len(node.targets)==1 and isinstance(node.targets[0],ast.Name)and node.targets[0].id=='chronology':
                assert isinstance(node.value,ast.Call)and node.value.func.id=='ChronologyRemote';return None
            return self.generic_visit(node)
        def visit_With(self,node):
            if any('chronology-'in ast.unparse(item.context_expr)for item in node.items):
                assert len(node.body)==1 and 'chronology.delivery()'in ast.unparse(node);return None
            return self.generic_visit(node)
        def visit_Call(self,node):
            if isinstance(node.func,ast.Name)and node.func.id=='PackedObserver':
                assert isinstance(node.args[0],ast.Name)and node.args[0].id=='chronology';node.args[0]=ast.Name(id='base',ctx=ast.Load())
            return self.generic_visit(node)
        def visit_Tuple(self,node):
            node.elts=[x for x in node.elts if not(isinstance(x,ast.Name)and x.id=='chronology')];return self.generic_visit(node)
        def visit_Constant(self,node):
            if node.value=='FAIL_STRICT_RAW_BYTES_WITH_NORMAL_EXECUTION':node.value='NORMAL_EXECUTION_PASS_WITH_RAW_BYTE_DIFFERENCES_OPEN'
            if node.value=='FAIL_STRICT_STATE_OR_PIXEL_EQUALITY; original raw checkpoints and observations retained':node.value='strict state/pixel differences retained; see validation/raw checkpoints'
            return node
    original=definition(old,'exercise');observed=WithoutObservations().visit(copy.deepcopy(definition(new,'exercise')))
    assert ast.dump(original,include_attributes=False)==ast.dump(observed,include_attributes=False),'exercise input/comparison/gates changed beyond declared observation hooks'
    spec=json.loads((D.F/'profiles/system-c-recovery-9288s.json').read_text(encoding='utf8'))
    images=[D.config.SOURCE,D.F/'build/system-linked/kernel-system-C.bin',D.F/'build/system-moved/kernel-system-C.bin']
    modules=[None,*[json.loads((p.parent/'C/C-probe.json').read_text(encoding='utf8'))for p in images[1:]]]
    tables=[original_provider_symbols(spec),*[selected_C_provider_symbols(spec,{**m['symbols'],**m.get('CPU_labels',{}),**m.get('C_support',{})})for m in modules[1:]]]
    plans=[]
    for index,(image,module,n)in enumerate(zip(images,modules,tables)):
        sites,plan=packed_store_sites(expand_provider_aliases(spec,n),spec,image,module)
        assert all(s['target_word_PC']==s['address']+2*len(s['EXT'])and s['end']==s['target_word_PC']+2 for s in sites.values())
        plans.append(dict(role=index,**plan))
    return dict(result='PASS_STATIC_OBSERVER_STRUCTURE_ONLY',frozen_r1_sha256=R1_SHA,unchanged_definitions=pairs,
        new_records=['monotonic seq','per-checkpoint packed counts/deltas','actual EXT/store before/after with registers','unattributed transition gaps','MainCreate/Destroy/Cleanup return spans','live allocator ownership'],
        writer_claim='last strictly preceding observed instruction writer only; arbitrary external/same-value writer coverage OPEN',
        ordinary_exercise_AST_equal_after_only_observation_hooks_removed=True,actual_store_site_plans=plans,
        new_projection_or_mask=False,CPU_register_or_PC_backfill=False,VM_started=False,runtime_semantics_not_yet_validated=True)

def exercise(gs,ns,modules,images,spec,out,cases):
    values=[];traces=[];fields=typed_fields(spec)
    with scope(gs,ns,modules,images,spec,out)as(adapters,spec,frames):
        for i,g in enumerate(adapters):
            n=ns[i];base=g.remote;chronology=ChronologyRemote(base,n,spec,images[i],modules[i],i);packed=PackedObserver(chronology,n,frames[i],i==0);watch=SelectorTrace(packed);g.remote=watch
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
                with gzip.open(out/f'chronology-{i}.json.gz','wt',encoding='utf8')as stream:json.dump(chronology.delivery(),stream)
                for observer in(watch,packed,chronology,timer):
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
    report=dict(result='PASS_DECLARED_STRICT_BYTES'if all(x['raw_strict_equal']for x in comparisons)else'FAIL_STRICT_RAW_BYTES_WITH_NORMAL_EXECUTION',cases=comparisons,scenario_count=len(cases),all_three_preloaded_complete_images=True,ordinary_SDK_OnIdle_input=True,actual_ROM_GUI_slot5C_called=any(n in(21,22)for n in cases),all11_encoded_ROM_images=all(n in cases for n in range(11)),normal_window_and_heap_cleanup=True,no_scratch_or_source_pointer_masks=True,physical_IRQ_or_hardware_touch_verified=False,full_dictionary_PFUN_or_lookup_verified=False,whole_system_C_complete=False)
    (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
    if not all(x['exact_callback_projection_equal']and x['pixels_equal']for x in comparisons):raise AssertionError('FAIL_STRICT_STATE_OR_PIXEL_EQUALITY; original raw checkpoints and observations retained')
    return report

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--out',default='dictionary-selector-observed-r1');parser.add_argument('--main',type=Path);parser.add_argument('--moved',type=Path);parser.add_argument('--cases');parser.add_argument('--check-observer',action='store_true',help='static record/decoder/body checks only; no guest or build');args=parser.parse_args()
    if args.check_observer:print(json.dumps(static_observer_checks(),indent=2));return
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
    finally:
        primary=sys.exc_info()[1];errors=[]
        if owner is not None:
            try:
                (out/'module-ownership-after.json').write_text(json.dumps(owner.verify(ns),indent=2)+'\n')
                (out/'whole-images-after.json').write_text(json.dumps(full_image_identity(gs,images,modules,ns,spec,initial=False),indent=2)+'\n')
            except BaseException as error:
                errors.append(dict(kind='readonly-after-image-observation',error=repr(error)))
                (out/'after-image-observation-failure.json').write_text(json.dumps(dict(primary=None if primary is None else repr(primary),error=repr(error),strict_result_not_changed=True),indent=2)+'\n')
        errors+=cleanup_resources(ownership=owner,guests=gs)
        finish_cleanup(errors,primary)
    assert all((out/f'IRQ-{i}.log').read_bytes()==b''for i in range(3))
    (out/'IRQ-LOGS.json').write_text('{"result":"PASS_ZERO_IRQ_AFTER_OWNED_DISPOSAL"}\n')
if __name__=='__main__':main()
