"""Exact frozen machine-frame and synchronous DMA lifetime helpers.
Caller owns guests, loaded modules and transport. No private input loaders.
"""
import json,struct
from audit_c_stack import own_frame
from test_c_recovery import STACK,STOP
SOLID='native_gui_packed2_SolidRow';BLIT='native_gui_packed2_BlitRow';HLINE='native_gui_fb2_DrawHLine';FILL='native_gui_gc_FillRect'
STATE=0x229376c;DMA=0x48230;HW=0x2005332
def word(v):return struct.pack('<I',v&0xffffffff)

def read32(remote,at):return struct.unpack('<I',remote.read(at,4))[0]

def frame_contract(memory,lookup):
    result={}
    for name in [SOLID,HLINE,FILL]:
        start=lookup[name];flow=memory.trace(start);end=max(i.end for i in flow['instructions'].values())
        result[name]={'entry':hex(start),'end':hex(end),**own_frame(memory,start,end)}
    start=lookup[SOLID];flow=memory.trace(start)
    calls=flow['calls'].get(lookup[BLIT],[]);assert len(calls)==1
    call=memory.decode(int(calls[0]['address'],16))
    store=max((i for i in flow['instructions'].values()if i.address<call.address and i.word&0xfff0==0x5c00 and not i.ext),key=lambda i:i.address)
    assert store.word&0xfff0==0x5c00 and not store.ext,'fifth argument source pointer must be stored in stack arg0'
    register=store.word&15;add=memory.decode(store.address-2);load=memory.decode(store.address-4)
    assert load.word==0xa410+register and not load.ext
    assert add.word&0xfc0f==0x6000+register and not add.ext
    offset=(add.word>>4)&63;frame=result[SOLID]['machine_own_frame_max_bytes']
    first=memory.decode(start);assert first.word&0xfff0==0x0200 and not first.ext
    saved=(1+(first.word&15))*4
    assert 0<=offset and offset+62<=frame-saved
    result[SOLID].update({'pattern_offset_from_postprologue_SP':offset,'pattern_bytes':62,'saved_register_bytes':saved,
        'actual_pattern_constructor':[hex(load.address),hex(add.address),hex(store.address)],'call_to_BlitRow':hex(call.address)})
    return result

def expected_pattern(contract,root,entry_sp=STACK):
    solid_sp=entry_sp
    if root==FILL:solid_sp-=contract[FILL]['machine_own_frame_max_bytes']+4
    if root in [HLINE,FILL]:solid_sp-=contract[HLINE]['machine_own_frame_max_bytes']+4
    assert root in [SOLID,HLINE,FILL]
    frame=contract[SOLID]
    first=solid_sp-frame['machine_own_frame_max_bytes'];pattern=first+frame['pattern_offset_from_postprologue_SP']
    assert pattern+62<=solid_sp-frame['saved_register_bytes']
    return {'SolidRow_entry_SP':solid_sp,'frame_first':first,'frame_end':solid_sp,'pattern':pattern,'pattern_end':pattern+62}

def trace_rows(g,address,args,lookup,contract,expected_external_source=None,retired_ranges=()):
    """Execute each body, observing real SolidRow and DMA entry/return PCs."""
    remote=g.remote;initial=[0x13579bdf^i*0x01010101 for i in range(21)]
    initial[6:10]=list(args[:4])+[0]*(4-len(args[:4]));initial[15]=0
    initial[16]=address;initial[17]=0;initial[18]=STACK
    remote.write(STACK,word(STOP)+b''.join(word(v)for v in args[4:]));remote.setregs(initial)
    reverse={at:name for name,at in lookup.items()};owned=set();returns={};active=[];events=[];hw=[];raw=[]
    initial_source=read32(remote,STATE+132);source_overwrites=[]
    def add(at):
        if at!=STOP and at not in owned:assert remote.command(f'Z0,{at:x},2')=='OK';owned.add(at)
    def remove(at):
        if at in owned:assert remote.command(f'z0,{at:x},2')=='OK';owned.remove(at)
    def watch(at,kind,row):returns.setdefault(at,[]).append((kind,row));add(at)
    for at in reverse:add(at)
    try:
        for _ in range(10000):
            response=remote.command('c');assert response.startswith(('T05','S05')),response
            after=remote.regs();pc=after[16]
            was_return=pc in returns
            if was_return:
                for kind,row in returns.pop(pc):
                    if kind=='DMA':
                        assert read32(remote,DMA+12)&1==0,'DMA still active at real hardware-leaf return'
                        actual=remote.read(row['destination'],row['bytes'])
                        assert actual.hex()==row['input_bytes'],'real DMA destination does not match submitted bytes'
                        row['completed_before_return']=True;row['output_bytes']=actual.hex()
                        if row.get('owner')is not None:row['owner']['active_DMA']-=1
                    else:
                        assert active and active[-1]is row and row['active_DMA']==0
                        assert after[18]==row['entry_SP']+4,'SolidRow did not restore its actual caller stack'
                        row['retired_after_all_DMA_completed']=True;active.pop()
                if pc not in reverse:remove(pc)
            if pc==STOP:break
            if was_return and pc not in reverse:continue
            assert pc in reverse,('unexpected PC / original-entry guard',hex(pc))
            name=reverse[pc];events.append(name);sp=after[18]
            if name==SOLID:
                f=contract[SOLID];first=sp-f['machine_own_frame_max_bytes'];pattern=first+f['pattern_offset_from_postprologue_SP']
                frame={'entry_SP':sp,'frame_first':first,'pattern':pattern,'pattern_end':pattern+62,
                    'color':read32(remote,sp+4)&3,'active_DMA':0,'pattern_initialized':False,'retired_after_all_DMA_completed':False}
                active.append(frame);raw.append({'kind':'SolidRow','data':frame});watch(read32(remote,sp),'SolidRow',frame)
            elif name==BLIT and active:
                frame=active[-1];source=read32(remote,sp+4)
                assert source==frame['pattern'],'BlitRow fifth argument is outside actual SolidRow buffer'
                pattern=remote.read(source,62);assert pattern==bytes([frame['color']*85])*62
                frame['pattern_initialized']=True;frame['pattern_bytes']=pattern.hex()
            elif name=='native_gui_packed2_CopyRow'and expected_external_source is not None:
                source=read32(remote,STATE+132);assert source==expected_external_source
                source_overwrites.append({'previous_source_raw':hex(initial_source),'engine_source_raw':hex(source),
                    'overwritten_before_engine_body':True})
            elif name=='native_gui_hw_CopyBytes':
                source,destination,size,flags=after[6:10];assert size<=64
                identity=hex(source);owner=None
                if active and active[-1]['pattern']<=source<active[-1]['pattern_end']:
                    owner=active[-1];assert owner['pattern_initialized']and source+size<=owner['pattern_end']
                    identity='SolidRow.pattern+'+str(source-owner['pattern']);owner['active_DMA']+=1
                if owner is None:
                    for first,last in retired_ranges:
                        assert source+size<=first or source>=last,'DMA read from an inactive old pattern object'
                row={'source_raw':hex(source),'source_identity':identity,'destination':destination,'bytes':size,'flags':flags,
                    'entry_SP':sp,'return_PC':hex(read32(remote,sp)),'input_bytes':remote.read(source,size).hex(),'owner':owner}
                hw.append(row);watch(read32(remote,sp),'DMA',row)
            remove(pc);response=remote.command('s');assert response.startswith(('T05','S05')),response
            assert remote.regs()[16]!=pc,'real entry instruction was not executed';add(pc)
        else:raise AssertionError('row lifetime trace did not return')
        assert not active and not returns,'unfinished SolidRow/DMA lifetime'
        assert after[:4]==initial[:4]and after[15]==0 and after[18]==STACK+4,'C33 preserved registers/SP mismatch'
        for row in hw:row.pop('owner')
        logical=[{k:r[k]for k in ['source_identity','destination','bytes','flags','input_bytes','output_bytes','completed_before_return']}for r in hw]
        if expected_external_source is not None:assert source_overwrites,'expected actual CopyRow entry was never executed'
        return None if address in g.void_entries else after[4],events,{'hardware_logical':logical,'hardware_raw':hw,
            'solid_frames_raw':raw,'source_overwrites_before_engine':source_overwrites}
    finally:
        for at in list(owned):remove(at)
