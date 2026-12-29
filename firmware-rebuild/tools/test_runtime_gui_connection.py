"""Caller-owned USB connection closure, real GUI/ROS and physical-block IO."""
from contextlib import ExitStack
from pathlib import Path
import collections,hashlib,json,struct
from test_c_recovery import STOP,config
from test_system_c import RET
from gui_lifecycle_scope import owned_scope
from oracle_module_ownership import _require,validate_live_module_pair
from gui_connection_cases import FAMILY,ACCESS,MMIO,exercise as actual_cases
from gui_bitmap_trace import BitmapRemote,BitmapGuest
from test_gui_fillbox import frame_contracts
from fs_stream_oracle_common import REQUIRED_GUEST_QEMU_ARGS
import alarm_service_fs_fixture as FS
from native_flow import Image
from audit_c_stack import own_frame
FAMILY_FUNCTIONS=FAMILY+ACCESS+('native_gui_ial_WaitEvent',)
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
VOID_CONTRACTS=FAMILY+ACCESS[1:]
REQUIRED_C_PROVIDERS=('native_runtime_initialize_data','native_gui_InitGUI','native_gui_DefaultMainWinProc','native_time_BuildWindow','native_gui_CreateMainWindow','native_gui_internal_PollMessage','native_gui_DispatchMessage','native_gui_PostMessage','native_fs_refresh_cache','native_fs_abs_read','native_fs_read_cluster','native_fs_dma_copy','native_launcher_scan_downloaded','native_fs_findfirst','native_ros_snd_msg','native_ros_trcv_msg','native_ros_twai_flg','native_ros_set_flg','native_usb_system_notify')
EXTRA_EXERCISES=()
EXPECTED_COUNTS={'exercise':{'cases':91,'function_calls':91}}
REQUIRED_FRESH_HARDWARE_GUESTS=True
DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True
GUEST_INPUT_CONTEXT='gui_connection_inputs'
LABEL='GUI_connection18'
CONTRACTS=((FAMILY[0],0x2062d26,0x2062dee),(FAMILY[1],0x20083b0,0x20083ce),(FAMILY[2],0x20083ce,0x2008412),(FAMILY[3],0x2009038,0x2009048),(FAMILY[4],0x203f766,0x203f770),(FAMILY[5],0x203f770,0x203f780))
ACCESS_RANGES=((0x204c998,0x204ca44),(0x204ca4c,0x204ca8a),(0x204397c,0x20439ea),(0x2057fb8,0x2058026),(0x2077e18,0x2077e86),(0x2058314,0x2058382),(0x2058670,0x20586de),(0x2077abc,0x2077b2a),(0x2059208,0x2059276),(0x2059564,0x20595d2),(0x20598c0,0x205992e),(0x2059c1c,0x2059c8a))
EXTRA_RAM=((FS.BASE,0x10000),(FS.HEAP,FS.HEAP_SIZE),(FS.GLOBALS,FS.GLOBALS_SIZE),(0x2391878,20),(FS.THRESHOLDS,6),(0x22a4368,10320),(0x22a6de8,246040))+tuple((a,522)for a in FS.CWD)

def sector_frames(adapters,lookup,contexts):
    result=[]
    for i,g in enumerate(adapters):
        spec=contexts[i]['profile'];row=next(f for f in spec['functions']if f['name']=='native_fs_abs_read')
        if(row['start'],row['end'],row['source'],row['return'])!=('0x207dc1e','0x207de32','fs_position_read.c','unsigned'):raise ValueError('exact selected absolute-read ABI differs')
        if i:
            m=contexts[i]['module'];base=int(m['address'],0);data=g.remote.read(base,m['bytes']);assert hashlib.sha256(data).hexdigest()==m['sha256'];im=Image(data,base,base,base+len(data),g.lifecycle_opcodes)
        else:
            data=config.SOURCE.read_bytes();assert hashlib.sha256(data).hexdigest()==spec['source_sha256'];im=Image(data[64:],0x2000000,0x2000e54,0x2099016,g.lifecycle_opcodes)
        wait=im.trace(lookup[i]['native_gui_ial_WaitEvent'])
        reads=wait['calls'].get(lookup[i]['native_ros_trcv_msg'],[])
        packets=wait['calls'].get(lookup[i][FAMILY[0]],[])
        if len(reads)!=1 or len(packets)!=1 or int(reads[0]['address'],0)>=int(packets[0]['address'],0):
            raise ValueError('expected the mailbox read followed by direct ProcessPacket')
        entry=lookup[i]['native_fs_abs_read'];flow=im.trace(entry);end=max(v.end for v in flow['instructions'].values());frame=own_frame(im,entry,end);sites=flow['calls'][FS.BLOCK_READ];assert len(sites)==1
        call=int(sites[0]['address'],0);first=im.decode(entry);assert first.word==0x0203 and not first.ext
        assert len(frame['stack_operations'])==4,'sector object needs the exact fixed prologue/epilogue only'
        if i:
            load=im.decode(call-14);add=im.decode(call-6);assert load.word==0xa419 and not load.ext and add.word==0x6349 and not add.ext
            assert frame['machine_own_frame_max_bytes']==580;offset=52
            producer={'load_SP':hex(load.address),'add_unsigned_52':hex(add.address),'block_call':hex(call)}
        else:
            load=im.decode(call-2);assert load.word==0xa419 and not load.ext;assert frame['machine_own_frame_max_bytes']==560;offset=0;producer={'load_SP':hex(load.address),'block_call':hex(call)}
        frame.update(entry=hex(entry),end=hex(end),saved_register_bytes=16,object_bytes=512,object_from_frame_first=offset,exact_pointer_producer=producer)
        assert offset+512<=frame['machine_own_frame_max_bytes']-16
        result.append(frame)
    return result

def scan_frames(adapters,lookup,contexts):
    result=[]
    for i,g in enumerate(adapters):
        spec=contexts[i]['profile'];row=next(f for f in spec['functions']if f['name']=='native_launcher_scan_downloaded')
        assert(row['start'],row['end'],row['source'],row['return'])==('0x203fb08','0x203fed6','launcher_downloads.c','void')
        if i:
            m=contexts[i]['module'];base=int(m['address'],0);data=g.remote.read(base,m['bytes']);assert hashlib.sha256(data).hexdigest()==m['sha256'];im=Image(data,base,base,base+len(data),g.lifecycle_opcodes)
        else:im=Image(config.SOURCE.read_bytes()[64:],0x2000000,0x2000e54,0x2099016,g.lifecycle_opcodes)
        entry=lookup[i]['native_launcher_scan_downloaded'];flow=im.trace(entry);end=max(v.end for v in flow['instructions'].values());frame=own_frame(im,entry,end);sites=flow['calls'][lookup[i]['native_fs_read_cluster']];assert len(sites)==1
        call=im.decode(int(sites[0]['address'],0));assert im.decode(entry).word==0x0203 and len(frame['stack_operations'])==4
        if i:
            load=im.decode(call.address-32);add=im.decode(call.address-30);move=im.decode(call.address-2)
            assert(load.word,load.ext,add.word,add.ext,move.word,move.ext)==(0xa411,(),0x62c1,(),0x2e19,())
            assert frame['machine_own_frame_max_bytes']==2744 and not call.delayed;offset=44;return_pc=call.end;producer={'load_SP':hex(load.address),'add_unsigned44':hex(add.address),'argument_R9':hex(move.address)}
        else:
            load=im.decode(call.address-18);add8=im.decode(call.address-16);move=im.decode(call.address-14);add624=im.decode(call.address-12);arg=im.decode(call.end)
            assert(load.word,load.ext,add8.word,add8.ext,move.word,move.ext,add624.word,add624.ext,arg.word,arg.ext)==(0xa410,(),0x6080,(),0x2e01,(),0x6301,(9,),0x2e19,())
            assert frame['machine_own_frame_max_bytes']==2760 and call.delayed;offset=632;return_pc=arg.end;producer={'load_SP':hex(load.address),'add8':hex(add8.address),'add624':hex(add624.address),'argument_R9_delay_slot':hex(arg.address)}
        frame.update(entry=hex(entry),end=hex(end),saved_register_bytes=16,object_bytes=2048,object_from_frame_first=offset,cluster_call=hex(call.address),cluster_return_PC=return_pc,exact_pointer_producer=producer);assert offset+2048<=frame['machine_own_frame_max_bytes']-16;result.append(frame)
    return result

class ConnectionRemote(BitmapRemote):
    def __init__(self,*args):
        super().__init__(*args);self.owner=None;self.leaf=None;self.leaf_transitions=[];self.leaf_instruction_traces=[];self.fs_active=[];self.fs_retired=[];self.fs_returns={};self.fs_event_owners={};self.scan_active=[];self.scan_retired=[];self.scan_returns={};self.cluster_active=[];self.cluster_returns={};self.scan_event_owners={}
    def begin_medium_case(self):
        assert not self.fs_active and not self.fs_returns and not self.scan_active and not self.scan_returns and not self.cluster_active and not self.cluster_returns;self.fs_event_owners={};self.scan_event_owners={}
    def entry(self,name,v):
        super().entry(name,v)
        if name=='native_fs_abs_read':
            assert not self.fs_active and v[7:9]==[0,128],'this domain is only actual header reads0/128'
            f=self.frame[name];sp=v[18];row={'id':len(self.fs_retired),'entry_SP':sp,'frame_first':sp-f['machine_own_frame_max_bytes'],'frame_end':sp-16,'destination':v[6],'buffer':sp-f['machine_own_frame_max_bytes']+f['object_from_frame_first'],'return_PC':int.from_bytes(self.remote.read(sp,4),'little'),'blocks':[],'actual_copy_entries':0,'complete_before_return':False}
            self.fs_active.append(row);assert row['return_PC']not in self.fs_returns;self.fs_returns[row['return_PC']]=row;self.add(row['return_PC'])
        elif name=='native_fs_dma_copy'and self.fs_active:
            row=self.fs_active[-1];assert row['blocks']and(v[6],v[7],v[8])==(row['destination'],row['buffer'],128),'actual128-byte header consumer differs';row['actual_copy_entries']+=1
        elif name=='native_launcher_scan_downloaded':
            assert not self.scan_active;f=self.frame[name];sp=v[18];row={'id':len(self.scan_retired),'entry_SP':sp,'frame_first':sp-f['machine_own_frame_max_bytes'],'frame_end':sp-16,'buffer':sp-f['machine_own_frame_max_bytes']+f['object_from_frame_first'],'return_PC':int.from_bytes(self.remote.read(sp,4),'little'),'reads':[],'complete_before_return':False};self.scan_active.append(row);assert row['return_PC']not in self.scan_returns;self.scan_returns[row['return_PC']]=row;self.add(row['return_PC'])
        elif name=='native_fs_read_cluster'and self.scan_active:
            owner=self.scan_active[-1];ret=int.from_bytes(self.remote.read(v[18],4),'little')
            assert not self.cluster_active and ret==self.frame['native_launcher_scan_downloaded']['cluster_return_PC']and v[6]==0 and v[8]==4 and v[9]==owner['buffer']
            row={'owner':owner,'entry_SP':v[18],'return_PC':ret,'buffer':v[9],'physical_blocks':[],'complete_before_return':False};self.cluster_active.append(row);assert ret not in self.cluster_returns;self.cluster_returns[ret]=row;self.add(ret)
    def qualified_physical_events(self):
        assert not self.fs_active and not self.fs_returns and not self.scan_active and not self.scan_returns and not self.cluster_active and not self.cluster_returns
        rows=[dict(v)for v in self.owner.last_block_events]
        for index,owner in self.fs_event_owners.items():
            assert owner['complete_before_return']and owner['actual_copy_entries']==1
            assert rows[index]['buffer']==hex(owner['buffer'])
            rows[index]['buffer']='native_fs_abs_read:automatic512#'+str(owner['id'])
        for index,read in self.scan_event_owners.items():
            assert read['complete_before_return']and read['owner']['complete_before_return']
            assert rows[index]['buffer']==hex(read['buffer'])
            rows[index]['buffer']='native_launcher_scan_downloaded:automatic2048#'+str(read['owner']['id'])
        return rows
    def command(self,text):
        if text=='c'and self.leaf is not None:
            entry,name=self.leaf;v=self.remote.regs();assert v[16]==entry,'leaf observation must start at actual subject entry'
            self.entry(name,v);before=[self.remote.read(a,1)for a in MMIO];trace=[]
            assert self.remote.command(f'z0,{entry:x},2')=='OK'
            try:
                for _ in range(256):
                    v=self.remote.regs();pc=v[16];assert pc not in self.negative,('old C body during leaf',hex(pc))
                    if pc==STOP:
                        self.leaf_instruction_traces.append({'subject':name,'actual_instruction_PCs':trace,'ordered_changed_bytes':self.leaf_transitions});return response
                    trace.append(pc);response=self.remote.command('s');assert response.startswith(('T05','S05')),response
                    after=[self.remote.read(a,1)for a in MMIO]
                    changes=[{'address':hex(a),'before':x.hex(),'after':y.hex()}for a,x,y in zip(MMIO,before,after)if x!=y]
                    if changes:self.leaf_transitions.append(changes)
                    before=after
                raise AssertionError('bounded leaf actual instruction trace exceeded')
            finally:assert self.remote.command(f'Z0,{entry:x},2')=='OK'
        result=super().command(text)
        if text!='c':return result
        for _ in range(10000):
            assert result.startswith(('T05','S05')),result
            v=self.remote.regs();pc=v[16]
            if pc in self.cluster_returns:
                row=self.cluster_returns.pop(pc);assert self.cluster_active and self.cluster_active[-1]is row and v[18]==row['entry_SP']+4 and v[4]==0
                assert len(row['physical_blocks'])==1 and self.remote.read(row['buffer'],2048).hex()==row['physical_blocks'][0]['actual_buffer_hex']
                row['complete_before_return']=True;self.cluster_active.pop();row['owner']['reads'].append({k:v for k,v in row.items()if k!='owner'})
                if pc not in self.positive and pc not in self.watches:self.unown(pc)
                result=super().command('c');continue
            if pc in self.scan_returns:
                row=self.scan_returns.pop(pc);assert self.scan_active and self.scan_active[-1]is row and not self.cluster_active and v[18]==row['entry_SP']+4
                assert row['reads']and all(r['complete_before_return']for r in row['reads']);row['complete_before_return']=True;self.scan_retired.append(self.scan_active.pop())
                if pc not in self.positive and pc not in self.watches:self.unown(pc)
                result=super().command('c');continue
            if pc in self.fs_returns:
                row=self.fs_returns.pop(pc);assert self.fs_active and self.fs_active[-1]is row and v[18]==row['entry_SP']+4 and v[4]==128
                assert len(row['blocks'])==1 and row['actual_copy_entries']==1
                assert self.remote.read(row['destination'],128).hex()==row['blocks'][0]['actual_buffer_hex'][:256],'real absolute-read consumer data differs'
                row['complete_before_return']=True;row['actual_return_R4']=v[4];row['actual_return_SP']=v[18];self.fs_retired.append(self.fs_active.pop())
                if pc not in self.positive and pc not in self.watches:self.unown(pc)
                result=super().command('c');continue
            if pc not in(FS.BLOCK_READ,FS.BLOCK_WRITE):return result
            assert self.owner.model is not None,'physical medium accessed before fixture mount'
            start=len(self.owner.events);value=FS.CacheGuestAdapter.block(self.owner,v)
            for event in self.owner.events[start:]:
                actual=dict(event,actual_buffer_hex=self.remote.read(v[9],v[8]*512).hex());index=len(self.owner.last_block_events);self.owner.last_block_events.append(actual)
                if self.fs_active:
                    row=self.fs_active[-1]
                    if row['frame_first']<=v[9]<row['frame_end']:
                        assert pc==FS.BLOCK_READ and v[9]==row['buffer']and v[8]==1 and v[9]+512<=row['frame_end']
                        assert actual['status']==0 and actual['completed_sectors']==1
                        row['blocks'].append({'event_index':index,**actual});self.fs_event_owners[index]=row
                if self.cluster_active:
                    read=self.cluster_active[-1];owner=read['owner']
                    assert pc==FS.BLOCK_READ and v[8]==4 and v[9]==read['buffer']and owner['frame_first']<=v[9]and v[9]+2048<=owner['frame_end']
                    assert actual['status']==0 and actual['completed_sectors']==4;read['physical_blocks'].append({'event_index':index,**actual});self.scan_event_owners[index]=read
            # Explicit physical block boundary only, not a selected C provider.
            v[4]=value&0xffffffff;v[16]=RET;self.remote.setregs(v)
            result=super().command('c')
        raise AssertionError('bounded physical block trace exceeded')

def validate(guests,lookup):
    if len(guests)!=3 or len(lookup)!=3:raise ValueError('connection requires exact three owners')
    contexts=[getattr(g,GUEST_INPUT_CONTEXT,None)for g in guests]
    for i,(g,c)in enumerate(zip(guests,contexts)):
        if not isinstance(c,dict)or set(c)!={'profile','module','kernel','breakpoints','fresh_hardware_family'}:raise ValueError('precise connection context required')
        if c['fresh_hardware_family']!=LABEL or set(c['breakpoints'])!={STOP}:raise ValueError('dedicated connection family/STOP differs')
        if _require(g,c['module'],lookup[i]).index!=i:raise ValueError('connection owner order differs')
        if not all(a in g.process.args for a in REQUIRED_GUEST_QEMU_ARGS):raise ValueError('physical medium QEMU mapping missing')
    spec=contexts[0]['profile']
    if any(c['profile']is not spec for c in contexts):raise ValueError('connection profile identity differs')
    table={f['name']:f for f in spec['functions']}
    for name,start,end in CONTRACTS:
        f=table.get(name)
        if f is None or(int(f['start'],0),int(f['end'],0),f['source'],f['return'])!=(start,end,'gui_connection.c','void'):raise ValueError('connection exact source/ABI differs '+name)
    alias='native_gui_event_backend_62D26'
    if alias in spec['imports'] or alias in spec['bindings'] or alias in table:
        raise ValueError('obsolete connection receiver alias '+alias)
    alias='launcher_flow_backend_connection_action'
    if alias in spec['imports'] or alias in spec['bindings'] or alias in table:
        raise ValueError('stale connection alias '+alias)
    if FAMILY[3]!='native_gui_connection_MaskTouchTransition' or any(FAMILY[3] not in m or alias in m for m in lookup):
        raise ValueError('direct C touch-transition provider required')
    alias='native_launcher_backend_access_mask'
    if alias in spec['imports'] or alias in spec['bindings'] or alias in table or ACCESS[0]!='native_launcher_RefreshBuiltinAccess':
        raise ValueError('obsolete resource-cache provider alias')
    if any(alias in m or ACCESS[0] not in m for m in lookup):
        raise ValueError('direct C resource-cache provider required')
    for name,(start,end)in zip(ACCESS,ACCESS_RANGES):
        row=table.get(name)
        if row is None or(int(row['start'],0),int(row['end'],0),row['source'],row['return'])!=(start,end,'launcher_resource_access.c','unsigned'if name==ACCESS[0]else'void'):raise ValueError('resource-cache private ABI differs '+name)
    if not set(REQUIRED_C_PROVIDERS)<=table.keys():raise ValueError('actual connection providers incomplete')
    for at in(FS.BLOCK_READ,FS.BLOCK_WRITE):
        if any(int(f['start'],0)<=at<int(f['end'],0)for f in spec['functions']):raise ValueError('physical boundary bypasses selected C')
    validate_live_module_pair(guests[1:],[c['module']for c in contexts[1:]],lookup[1:]);return spec,contexts

def exercise(guests,lookup,out):
    spec,contexts=validate(guests,lookup);out=Path(out);out.mkdir(parents=True,exist_ok=True);saved=[];traces=[];primary=None
    try:
        for g,c in zip(guests,contexts):
            if hasattr(g,'gui_lifecycle_inputs'):raise ValueError('refusing previous GUI lifecycle metadata alias')
            saved.append((g,dict(vars(g)),[(a,g.remote.read(a,n))for a,n in EXTRA_RAM]));g.gui_lifecycle_inputs={**c,'fresh_hardware_family':'GUI_lifecycle58'}
        with owned_scope(guests,lookup,out)as(adapters,spec,_),ExitStack()as cleanup:
            for i,g in enumerate(adapters):g.fillbox_inputs={'profile':spec,'module':contexts[i]['module']}
            frames=frame_contracts(adapters,lookup);sector=sector_frames(adapters,lookup,contexts);scan=scan_frames(adapters,lookup,contexts);active=[]
            for i,frame in enumerate(frames):frame['native_fs_abs_read']=sector[i];frame['native_launcher_scan_downloaded']=scan[i]
            for i,g in enumerate(adapters):
                a=BitmapGuest.__new__(BitmapGuest);a.remote=ConnectionRemote(g.remote,lookup[i],frames[i],{STOP});a.void_entries=set(g.void_entries)
                t=a.remote;t.owner=a;traces.append(t);cleanup.callback(t.close);a.lifecycle_known_classes={};a.initialized_data_module=contexts[i]['module'];a.model=None;a.events=[];a.last_block_events=[]
                for name in FAMILY_FUNCTIONS+REQUIRED_C_PROVIDERS:t.positive[lookup[i][name]]=name;t.add(lookup[i][name])
                imports=set()
                for alias,word in spec['imports'].items():
                    at=int(word,0)
                    if 0x2000e54<=at<0x2099016 and at not in t.positive:
                        t.positive[at]='native-import:'+alias;t.add(at);imports.add(at)
                t.guards(({lookup[0][f['name']]for f in spec['functions']}if i else set())|{0x14,0x74,0x1584}|(imports-{FS.BLOCK_READ,FS.BLOCK_WRITE}));a.negative=t.negative
                for at in(FS.BLOCK_READ,FS.BLOCK_WRITE):t.add(at)
                active.append(a)
            rows,counts=actual_cases(active,lookup,out,spec,traces)
            actual=[dict(collections.Counter(e['function']for e in t.real_entries))for t in traces]
            assert actual[1:]==actual[:1]*2,'actual connection/provider entry counts differ'
            assert all(not name.startswith('native-import:')for a in actual for name in a),'ordinary connection reached native import'
            assert all(actual[0].get(n,0)>0 for n in counts),'logical subject not actually entered'
            for i,t in enumerate(traces):
                (out/('actual-provider-entry-observations-'+str(i)+'.json')).write_text(json.dumps(t.real_entries)+'\n')
                (out/('actual-MMIO-leaf-instructions-'+str(i)+'.json')).write_text(json.dumps(t.leaf_instruction_traces)+'\n')
                (out/('actual-packed-frame-DMA-lifetime-'+str(i)+'.json')).write_text(json.dumps({'frames':t.frame,'retired':t.retired,'DMA':t.dmas,'exact_pointer_identities':t.raw_normalizations})+'\n')
    except BaseException as e:primary=repr(e);raise
    finally:
        errors=[]
        for i,t in enumerate(traces):
            (out/('actual-provider-entry-observations-'+str(i)+'.json')).write_text(json.dumps(t.real_entries)+'\n')
            (out/('actual-MMIO-leaf-instructions-'+str(i)+'.json')).write_text(json.dumps(t.leaf_instruction_traces)+'\n')
            (out/('actual-packed-frame-DMA-lifetime-'+str(i)+'.json')).write_text(json.dumps({'frames':t.frame,'retired':t.retired,'DMA':t.dmas,'exact_pointer_identities':t.raw_normalizations})+'\n')
            (out/('actual-FS-sector512-lifetime-'+str(i)+'.json')).write_text(json.dumps({'frame':t.frame['native_fs_abs_read'],'retired':t.fs_retired,'active_at_end':t.fs_active,'event_buffer_identity_only':True,'RAM_bytes_or_CPU_PC_results_normalized':False})+'\n')
            (out/('actual-launcher-sector2048-lifetime-'+str(i)+'.json')).write_text(json.dumps({'frame':t.frame['native_launcher_scan_downloaded'],'retired':t.scan_retired,'active_at_end':t.scan_active,'event_buffer_identity_only':True,'RAM_bytes_or_CPU_PC_results_normalized':False})+'\n')
        for g,namespace,memory in reversed(saved):
            try:
                for a,b in reversed(memory):g.remote.write(a,b)
                for a,b in memory:assert g.remote.read(a,len(b))==b
                del g.gui_lifecycle_inputs
                assert vars(g).keys()==namespace.keys()and all(vars(g)[n]is v for n,v in namespace.items())
            except BaseException as e:errors.append(repr(e))
        (out/'caller-input-lease.json').write_text(json.dumps({'primary_error':primary,'errors':errors,'extra_FS_RAM_and_namespace_restored':not errors,'hardware_guests_must_be_disposed':True},indent=2)+'\n')
        if errors and primary is None:raise RuntimeError(errors)
    return {'result':'PASS','cases':rows,'case_count':len(rows),'function_calls':sum(counts.values()),'per_function':dict(counts),'intentional_differences':[],'actual_provider_entry_counts':actual,'physical_block_boundary_only':True,'actual_ROS_USB_message_and_GUI_consumers':True,'old_bitmap_bodyguards_unchanged':True,'host_ordinary_returns_PC_rows_pixels_injected':False,'complete_power_audio_calibration_claimed':False,'physical_device':False,'NAND_opened':False}
