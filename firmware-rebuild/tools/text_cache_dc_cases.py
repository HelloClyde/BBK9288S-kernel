"""Valid cached DCs and owned ClipState/BlockHeap objects; actual refresh body."""
from pathlib import Path
import collections,hashlib,json,struct
from text_rendering_cases import setup,snapshot,DC,TEXT,FRONT,SHADOW,PIXELS,W
from text_rendering_scope import owned_scope

WIN=0x2706100;HOST=0x2706200;STATE=0x2706300;HEAP=0x2706380;ARENA=0x2706400
STATE_NODE=ARENA+4;EFFECTIVE_NODE=ARENA+24+4;LOGICAL_NODE=ARENA+48+4
CACHE_CLOSURE=('native_gui_internal_RefreshDCClip','native_gui_EmptyClipRgn','native_gui_ClipRgnCopy',
 'native_gui_IntersectRect','native_gui_IntersectClipRect','native_gui_AddClipRect',
 'native_gui_internal_ControlByKind','native_gui_internal_ClipDCToParents',
 'native_gui_block_alloc','native_gui_block_free','native_runtime_signed_divide',
 'native_gui_SetRectEmpty','native_gui_internal_RecomputeClipBound','native_gui_IsRectEmpty',
 'native_gui_NormalizeRect')

class EntryProbe:
    """Observe one real entry, single-step its actual first instruction, continue."""
    def __init__(self,remote,target):self.remote=remote;self.target=target;self.entries=[]
    def __getattr__(self,name):return getattr(self.remote,name)
    def command(self,command):
        response=self.remote.command(command)
        if command!='c':return response
        while response.startswith(('T05','S05')):
            before=list(self.remote.regs())
            if before[16]!=self.target:break
            assert before[6]==DC and before[7]==0,('refresh argument mismatch',before)
            instruction=self.remote.read(self.target,8).hex()
            assert self.remote.command(f'z0,{self.target:x},2')=='OK'
            step=self.remote.command('s');assert step.startswith(('T05','S05')),step
            after=list(self.remote.regs());assert after[16]!=before[16]
            self.entries.append({'before_registers':before,'entry_instruction_bytes':instruction,
                                 'after_actual_step_registers':after,'step_response':step,
                                 'PC_or_result_injection':False})
            assert self.remote.command(f'Z0,{self.target:x},2')=='OK'
            response=self.remote.command('c')
        return response

def prepare(g,lookup,spec,mode,text,length):
    r=g.remote;setup(g,lookup,spec,text=text,shadow=int(length!=-1))
    def region(at,bound,head):r.write(at,W(*bound,head,head,HEAP))
    # Eight valid 24-byte block slots, four tag bytes before each 20-byte node.
    r.write(ARENA,bytes(8*24))
    r.write(ARENA,W(2,*[0,0,160,240],0))
    r.write(ARENA+24,W(2,*[0,0,160,240],0))
    logical=mode=='stale-logical';empty=mode=='stale-empty'
    cursor=2
    if logical:r.write(ARENA+48,W(2,*[10,5,50,30],0));cursor=3
    if empty:r.write(ARENA,W(0));cursor=0
    r.write(HEAP,W(24,8,cursor,ARENA))
    region(STATE,(0,0,0,0)if empty else(0,0,160,240),0 if empty else STATE_NODE)
    r.write(STATE+28,W(7))
    region(DC+148,(10,5,50,30)if logical else(0,0,0,0),LOGICAL_NODE if logical else 0)
    region(DC+176,(0,0,160,240),EFFECTIVE_NODE)
    r.write(WIN,bytes(256));r.write(HOST,bytes(256))
    r.write(WIN,W(1|((18 if mode=='hidden-host' else 17)<<16)))
    r.write(HOST,W(1|(17<<16)))
    for window in (WIN,HOST):
        r.write(window+4,W(0,0,160,240));r.write(window+20,W(0,0,160,240))
        r.write(window+36,W(0x08000000));r.write(window+40,W(0x40000000))
        r.write(window+96,W(STATE));r.write(window+184,W(window))
    if mode=='hidden-window':r.write(WIN+36,W(0))
    if mode=='hidden-host':r.write(WIN+184,W(HOST));r.write(WIN+188,W(HOST));r.write(HOST+36,W(0))
    r.write(DC+4,W(0x82));r.write(DC+12,W(WIN));r.write(DC+60,W(1))
    r.write(DC+204,W(STATE,6 if mode.startswith('stale-')else 7))
    return {'front':r.read(FRONT,PIXELS+64),'shadow':r.read(SHADOW,PIXELS+64)}

def exercise(guests,lookup,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);records=[];counts=collections.Counter();entry_records=[]
    with owned_scope(guests,lookup,out)as(adapters,spec):
        functions={f['name']:f for f in spec['functions']}
        assert set(CACHE_CLOSURE)<=functions.keys()
        for index,g in enumerate(adapters):
            for name in CACHE_CLOSURE:
                assert name in lookup[index]
                if index:
                    assert lookup[index][name]!=int(functions[name]['start'],16)
                    assert g.remote.command(f'Z0,{int(functions[name]["start"],16):x},2')=='OK'
        modes=('visible-current','hidden-window','hidden-host','stale-full','stale-empty','stale-logical')
        for mode in modes:
            for text in (b'AB 12\0',b'\xd6\xd0AB\0'):
                for length in (-1,len(text)-1):
                    label=mode+'-'+text.hex()+'-'+str(length);values=[];observed=[]
                    for index,g in enumerate(adapters):
                        before=prepare(g,lookup[index],spec,mode,text,length)
                        base=g.remote;target=lookup[index]['native_gui_internal_RefreshDCClip']
                        assert base.command(f'Z0,{target:x},2')=='OK'
                        probe=EntryProbe(base,target);g.remote=probe
                        try:value,events=g.run(lookup[index]['native_gui_TextOutLen'],[DC,12,8,TEXT,length&0xffffffff])
                        finally:g.remote=base;assert base.command(f'z0,{target:x},2')=='OK'
                        assert len(probe.entries)==1,(label,index,len(probe.entries))
                        data=snapshot(g,lookup[index]);data['window_ClipState_pool']=base.read(WIN,0x400).hex()
                        suppressed=mode in ('hidden-window','hidden-host','stale-empty')
                        assert (base.read(FRONT,PIXELS+64)==before['front'])==suppressed,(label,index,'pixel suppression')
                        if suppressed:assert base.read(SHADOW,PIXELS+64)==before['shadow']
                        version=struct.unpack('<I',base.read(DC+208,4))[0];assert version==7
                        values.append({'return':value,'events':events,'memory':data})
                        observed.append({'implementation':index,'entry':hex(target),'actual_entries':probe.entries})
                    if values[1:]!=[values[0],values[0]]:
                        (out/'first-difference.json').write_text(json.dumps({'label':label,'values':values,'actual_refresh_entries':observed},indent=2)+'\n',encoding='utf8')
                        raise AssertionError(label+'; first-difference.json')
                    records.append({'function':'native_gui_TextOutLen','label':label,'values':values[0],
                                    'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
                    counts['native_gui_TextOutLen']+=1;entry_records.append({'label':label,'guests':observed})
    assert len(records)==24
    (out/'actual-refresh-entry-observations.json').write_text(json.dumps(entry_records,indent=2)+'\n',encoding='utf8')
    return {'result':'PASS','cases':records,'case_count':24,'function_calls':24,'per_function':dict(counts),
            'actual_refresh_body_entries':72,'observer_entries_are_not_added_to_ordinary_count':True,
            'all_buffers_and_windows_are_normal_allocated_objects':True,'native_callback_result_fixtures':False,
            'physical_device':False,'NAND_opened':False}
