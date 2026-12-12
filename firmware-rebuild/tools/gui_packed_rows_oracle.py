"""Frozen raster6 cases: strict RAM/MMIO,62-byte owned pattern identity only.
All scenario loops and digest expressions are preserved from their source.
"""
import collections,hashlib,json,random,struct
from gui_row_lifetime_oracle import frame_contract,expected_pattern,trace_rows,word,read32
ROWS=[('packed2_CopyRow',0x203a044,0x203a4a2,'void'),('packed2_BlitRow',0x2005b1e,0x2005b4e,'void'),
 ('packed2_SolidRow',0x2006368,0x20063be,'void'),('fb2_DrawHLine',0x2007246,0x200728a,'void'),
 ('fb2_DrawVLine',0x20072e6,0x20073c2,'void'),('gc_FillRect',0x201a6e6,0x201a718,'void')]
BASE=0x2740000;SIZE=0x8000;GC=BASE+0x100;FB=BASE+0x1000;SHADOW=BASE+0x4000;SRC=BASE+0x7000
STATE=0x229376c;FLAG=0x22932ec;SPTR=0x226809c;WIDTH=0x23806d4;DMA=0x48230;HW=0x2005332
POINTERS=[(100,'native_gui_gc_ClipPoint'),(104,'native_gui_gc_FillRect'),(108,'native_gui_fb2_DrawPixel'),
    (116,'native_gui_fb2_DrawHLine'),(128,'native_gui_fb2_DrawVLine')]


def u32(v):return v&0xffffffff

def pack(values):return b''.join(word(v)for v in values)

def exercise_rows(guests,lookup,original,out,contracts):
    rng=random.Random(0x9288da);records=[];traces=[];counts=collections.Counter();raw_temps=[]
    def check(short,args=(),*,width=8,x=0,y=2,phase=0,fix=(),label='',temp=False,color=2,trace=False):
        name='native_gui_'+short
        arena=bytearray(rng.getrandbits(8)for _ in range(SIZE));state=bytearray(rng.getrandbits(8)for _ in range(140))
        struct.pack_into('<18I',arena,GC-BASE,160,48,160,48,1,2,40,1920,3,0,0,0,0,160,48,4,5,FB)
        struct.pack_into('<Ihhh2xIB',state,120,FB,x,y,width,SRC,phase)
        writes=[(BASE,arena),(STATE,state),(FLAG,word(0)),(SPTR,word(SHADOW)),(WIDTH,word(160)),*fix]
        results=[];temp_info=[]
        for index,g in enumerate(guests):
            remote=g.remote
            for address,data in writes:remote.write(address,data)
            for offset,symbol in POINTERS:remote.write(GC+offset,word(lookup[index][symbol]))
            for address in range(DMA,DMA+16,4):remote.write(address,word(0))
            tracked={n:lookup[index][n]for n,_,_,_ in [('native_gui_'+n,a,b,r)for n,a,b,r in ROWS]}
            tracked.update({'native_gui_hw_CopyBytes':lookup[index]['native_gui_hw_CopyBytes'],'native_gui_fb2_DrawPixel':lookup[index]['native_gui_fb2_DrawPixel']})
            if trace:value,events,lifetime=trace_rows(g,lookup[index][name],[u32(v)for v in args],tracked,contracts[index])
            else:
                value,events=g.run(lookup[index][name],[u32(v)for v in args]);lifetime={}
            arena_result=bytearray(remote.read(BASE,SIZE));state_result=bytearray(remote.read(STATE,140));mmio=bytearray(remote.read(DMA,16))
            for offset,symbol in POINTERS:
                actual=struct.unpack_from('<I',arena_result,GC-BASE+offset)[0];assert actual==lookup[index][symbol]
                struct.pack_into('<I',arena_result,GC-BASE+offset,original[symbol])
            observed={}
            if temp:
                source=struct.unpack_from('<I',state_result,132)[0]
                frame=expected_pattern(contracts[index],name)
                assert source==frame['pattern'],('source is not the actual proved SolidRow frame buffer',label,hex(source),frame)
                pattern=remote.read(source,62);assert pattern==bytes([(color&3)*85])*62,('solid pattern byte contract',label,pattern.hex())
                control=struct.unpack_from('<I',mmio,12)[0];assert control&1==0,'DMA still active after pattern owner returned'
                observed.update({'pattern_raw':hex(source),'pattern_bytes':pattern.hex(),'actual_owner_frame':frame,
                    'DMA_control_after_owner_return':hex(control),'pattern_lifetime':'retired after synchronous call; stored integer address remains as original quirk'})
                for offset in [0,132]:
                    address=struct.unpack_from('<I',state_result,offset)[0]
                    if source<=address<source+62:
                        assert offset==132 or width>24
                        observed['row_pointer_'+str(offset)]=hex(address);struct.pack_into('<I',state_result,offset,0x7f000000+address-source)
                dma_source=struct.unpack_from('<I',mmio,4)[0];pointer=dma_source&0x0fffffff
                if source<=pointer<source+62:
                    assert width>24
                    observed['DMA_source_raw']=hex(dma_source)
                    struct.pack_into('<I',mmio,4,(dma_source&0xf0000000)|0x07f00000|(pointer-source))
            results.append({'return':value,'hardware':lifetime.get('hardware_logical',[]),'arena':arena_result.hex(),'state':state_result.hex(),'DMA':mmio.hex(),
                'global_words':[remote.read(a,4).hex()for a in [FLAG,SPTR,WIDTH]]})
            observed['actual_entry_order']=events
            if trace:observed['actual_entry_and_return_lifetime']=lifetime
            temp_info.append(observed)
        if not results[0]==results[1]==results[2]:
            (out/'first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,'width':width,'x':x,'y':y,'phase':phase,
                'fix':[(hex(a),bytes(b).hex())for a,b in fix],'temporary_sources':temp_info,'results':results},indent=2)+'\n',encoding='utf-8')
            raise AssertionError(name+' '+label+'; see first-difference.json')
        counts[name]+=1;records.append({'function':name,'label':label,'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
        if trace:traces.append({'function':name,'label':label,'per_guest_raw':temp_info})
        if temp:raw_temps.append({'function':name,'label':label,'raw_per_guest':temp_info})
        if len(records)%100==0:print('Real packed row/DMA three-way PASS',len(records),flush=True)
    # First prove the actual hardware leaf executes on a wide aligned row.
    check('packed2_BlitRow',[FB,0,2,40,SRC,0],width=40,label='actual-DMA-aligned',trace=True)
    for width in [0,1,2,3,4,5,7,15,23,24,25,26,31,32,39,40,63,127,159,160]:
        for x in range(4):
            for phase in [0,1,2,3,4,5,6,7]:
                check('packed2_BlitRow',[FB,x,2,width,SRC,phase],width=width,x=x,phase=phase,label=f'blit-{width}-{x}-{phase}')
        for x in range(4):check('packed2_CopyRow',width=width,x=x,label=f'state-engine-{width}-{x}')
    for i in range(80):
        width=rng.randrange(1,161);x=rng.randrange(4);phase=rng.randrange(8)
        check('packed2_BlitRow',[FB,x,2,width,SRC,phase],width=width,x=x,phase=phase,
            fix=[(SRC,bytes(rng.getrandbits(8)for _ in range(64)))],label=f'random-packed-{i}')
    for width in [0,1,2,3,4,5,23,24,25,40,127,159,160]:
        for x in range(4):
            for color in range(4):
                check('packed2_SolidRow',[FB,x,2,width,color],width=width,x=x,temp=True,color=color,label=f'solid-{width}-{x}-{color}',trace=width in [1,25]and x==1 and color==2)
        for shadow in [0,1]:
            check('fb2_DrawHLine',[GC,1,2,width,2],width=width,x=1,temp=True,color=2,fix=[(FLAG,word(shadow))],label=f'H-{width}-shadow{shadow}',trace=width==40)
    for height in [0,1,2,3,8,24]:
        for x in [0,1,2,3,159]:
            for shadow in [0,1]:
                check('fb2_DrawVLine',[GC,x,1,height,3],fix=[(FLAG,word(shadow))],label=f'V-{height}-{x}-{shadow}',trace=height==3 and x==1)
    for width in [1,3,24,25,40,160]:
        for height in [0,1,2,3]:
            check('gc_FillRect',[GC,1,2,width,height,2],width=width,x=1,temp=height>0,color=2,
                label=f'fill-{width}-{height}',trace=width==25 and height==2)
    return {'counts':dict(counts),'cases':records,'actual_body_and_DMA_traces':traces,'temporary_pointer_observations':raw_temps,
        'stack_pattern_ownership_contracts':contracts,'raw_external_RAM_source_fields_strict':True,
        'internal_entry_order_compared_as_diagnostic_only':'C VLine deliberately calls the frozen pixel C provider; native VLine inlines the byte operations. Hardware calls/arguments/source bytes/completion and all RAM/MMIO remain strict.'}

def exercise_lifetimes(guests,lookup,original,out,contracts):
    tracked=[{n:v for n,v in values.items()if n in ['native_gui_packed2_CopyRow','native_gui_packed2_BlitRow',
            'native_gui_packed2_SolidRow','native_gui_fb2_DrawHLine','native_gui_fb2_DrawVLine','native_gui_gc_FillRect','native_gui_fb2_DrawPixel']}
            |{'native_gui_hw_CopyBytes':values['native_gui_hw_CopyBytes']}for values in lookup]
    rng=random.Random(0x9288da62);records=[];observations=[];counts=collections.Counter()
    for sequence in range(8):
                arena=bytearray(rng.getrandbits(8)for _ in range(SIZE));state=bytes(rng.getrandbits(8)for _ in range(140))
                struct.pack_into('<18I',arena,GC-BASE,160,48,160,48,1,2,40,1920,3,0,0,0,0,160,48,4,5,FB)
                retired=[[]for _ in guests]
                for i,g in enumerate(guests):
                    for at,data in [(BASE,arena),(STATE,state),(FLAG,word(sequence&1)),(SPTR,word(SHADOW)),(WIDTH,word(160)),(DMA,bytes(16))]:g.remote.write(at,data)
                    for offset,n in POINTERS:g.remote.write(GC+offset,word(lookup[i][n]))
                operations=[('packed2_SolidRow',[FB,1,2,40,sequence&3],True),
                    ('packed2_BlitRow',[FB,sequence&3,3,40,SRC,sequence&7],False),
                    ('fb2_DrawHLine',[GC,1,4,40,(sequence+1)&3],True),
                    ('packed2_BlitRow',[FB,sequence&3,5,25,SRC,(sequence+1)&7],False)]
                for step,(short,args,temp)in enumerate(operations):
                    name='native_gui_'+short;values=[];raw=[]
                    for i,g in enumerate(guests):
                        if not temp:
                            # The row state still contains the previous retired
                            # source integer. Poison that inactive storage, then
                            # demand the real BlitRow overwrite it before CopyRow.
                            assert read32(g.remote,STATE+132)==retired[i][-1][0]
                            for first,last in retired[i]:g.remote.write(first,bytes([0x31+step])*(last-first))
                            g.remote.write(SRC,bytes((j*37+sequence*19+step)&255 for j in range(64)))
                        value,events,trace=trace_rows(g,lookup[i][name],args,tracked[i],contracts[i],
                            expected_external_source=None if temp else SRC,retired_ranges=retired[i])
                        pixels=bytearray(g.remote.read(BASE,SIZE));row=bytearray(g.remote.read(STATE,140));ports=bytearray(g.remote.read(DMA,16))
                        for offset,n in POINTERS:
                            actual=struct.unpack_from('<I',pixels,GC-BASE+offset)[0];assert actual==lookup[i][n]
                            struct.pack_into('<I',pixels,GC-BASE+offset,original[n])
                        observed={'entries':events,'lifetime':trace,'retired_ranges_before_call':retired[i].copy()}
                        if temp:
                            frame=expected_pattern(contracts[i],name);source=struct.unpack_from('<I',row,132)[0]
                            assert source==frame['pattern']and g.remote.read(source,62)==bytes([(args[-1]&3)*85])*62
                            assert struct.unpack_from('<I',ports,12)[0]&1==0
                            observed['actual_retired_pattern']=hex(source);retired[i].append((source,source+62))
                            for offset in [0,132]:
                                pointer=struct.unpack_from('<I',row,offset)[0]
                                if source<=pointer<source+62:struct.pack_into('<I',row,offset,0x7f000000+pointer-source)
                            pointer=struct.unpack_from('<I',ports,4)[0];low=pointer&0x0fffffff
                            if source<=low<source+62:struct.pack_into('<I',ports,4,(pointer&0xf0000000)|0x07f00000|(low-source))
                        else:
                            assert struct.unpack_from('<I',row,132)[0]==SRC
                            observed['ordinary_external_RAM_state_or_ports_normalized']=False
                        values.append({'return':value,'hardware':trace['hardware_logical'],'arena':pixels.hex(),'row_state':row.hex(),'DMA':ports.hex(),
                            'globals':[g.remote.read(at,4).hex()for at in [FLAG,SPTR,WIDTH]]})
                        raw.append(observed)
                    if not values[0]==values[1]==values[2]:
                        (out/'first-difference.json').write_text(json.dumps({'sequence':sequence,'step':step,'function':name,'raw':raw,'values':values},indent=2)+'\n')
                        raise AssertionError('lifetime sequence differs')
                    counts[name]+=1;records.append({'sequence':sequence,'step':step,'function':name,'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
                    observations.append({'sequence':sequence,'step':step,'per_guest_raw':raw})
    return {'cases':records,'counts':dict(counts),'raw_lifetime_observations':observations,
        'pattern_retired_poisoned_before_subsequent_call':True,
        'raw_external_RAM_source_steps_full_state_MMIO_strict':16,'native_old_source_integer_quirk_retained':True,
        'all_normal_BlitRow_calls_overwrite_source_before_actual_engine_entry':True,
        'DMA_does_not_read_retired_objects_without_fresh_initialized_owner':True}


def exercise_aliases(guests,lookup,out):
    rng=random.Random(0x9288a11a);records=[]
    sources=[FB+80+d for d in [-4,0,1,4]]+[STATE+56,STATE+57,STATE+120,STATE+132]
    for source in sources:
                for width in [4,24,25,40]:
                    for x,phase in [(0,0),(1,3),(3,7)]:
                        arena=bytes(rng.getrandbits(8)for _ in range(SIZE));glob=bytes(rng.getrandbits(8)for _ in range(256));values=[]
                        for i,g in enumerate(guests):
                            for at,data in [(BASE,arena),(STATE-16,glob),(WIDTH,word(160)),(DMA,bytes(16))]:g.remote.write(at,data)
                            value,events=g.run(lookup[i]['native_gui_packed2_BlitRow'],[FB,x,2,width,source,phase])
                            values.append({'return':value,'events':events,'arena':g.remote.read(BASE,SIZE).hex(),
                                'row_and_adjacent_globals':g.remote.read(STATE-16,256).hex(),'DMA':g.remote.read(DMA,16).hex()})
                        label=f'{source:x}-{width}-{x}-{phase}'
                        if not values[0]==values[1]==values[2]:
                            (out/'first-difference.json').write_text(json.dumps({'label':label,'source':hex(source),'width':width,'x':x,'phase':phase,'results':values},indent=2)+'\n')
                            raise AssertionError('raw-source alias '+label)
                        records.append({'function':'native_gui_packed2_BlitRow','label':label,'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
    return {'cases':records,'counts':dict(collections.Counter(r['function']for r in records)),
        'ordinary_RAM_all_bytes_strict':True,'temporary_or_pointer_normalization':False,
        'source_regions':['destination framebuffer overlap','row scratch overlap','row parameter field overlap']}

