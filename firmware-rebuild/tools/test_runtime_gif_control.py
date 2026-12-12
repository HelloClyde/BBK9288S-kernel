"""Actual GIF8 original/main/moved entry tests on caller-owned disposed guests.

Only input bytes, quiescent stack bytes and valid GUI arguments are supplied.
No callback return, PC, output image, decoder table or module is backfilled.
"""
from contextlib import ExitStack
from pathlib import Path
import collections,gzip,hashlib,io,json,struct
from PIL import Image
from test_c_recovery import STOP,STACK
from gui_lifecycle_scope import owned_scope
from gui_lifecycle_cases import initialize,snapshot,INPUT,OUTPUT,HEAP,U,W
from gui_lifecycle_natural import active_gui
from gui_bitmap_trace import BitmapGuest
from test_gui_fillbox import frame_contracts
from run_progressbar_actual import stop_observer
from oracle_module_ownership import _require,validate_live_module_pair

FAMILY_FUNCTIONS=('native_gui_gif_ReadPalette','native_gui_gif_ReadBlock',
 'native_gui_gif_ReadExtension','native_gui_gif_GetCode','native_gui_gif_LZWByte',
 'native_gui_gif_ReadImage','native_gui_gif_PaintNextFrame','native_gui_gif_proc')
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
VOID_CONTRACTS=()
EXTRA_EXERCISES=()
REQUIRED_FRESH_HARDWARE_GUESTS=True
DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True
GUEST_INPUT_CONTEXT='gif_control_inputs'
DECODER=0x22938f8
DECODER_SIZE=66124
CURSOR=INPUT+0x100
STREAM=INPUT+0x400
STATE=INPUT+0x1800
MY=INPUT+0x200
PALETTE=OUTPUT+0x100
PLANES=OUTPUT+0x500

def pack_codes(codes):
    value=bits=0;out=bytearray()
    for code,width in codes:
        assert 0<=code<(1<<width)
        value|=code<<bits;bits+=width
        while bits>=8:out.append(value&255);value>>=8;bits-=8
    if bits:out.append(value&255)
    return bytes(out)

def blocks(data,chunk=255):
    assert 1<=chunk<=255
    return b''.join(bytes([len(data[i:i+chunk])])+data[i:i+chunk]for i in range(0,len(data),chunk))+b'\0'

def literal_image(width,height,chunk=255,interlace=0,version=b'89a',gce=False,local=False):
    pixels=bytes((x*17+y*31)&255 for y in range(height)for x in range(width))
    codes=[(256,9)]+[(value,9)for value in pixels]+[(257,9)]
    compressed=blocks(pack_codes(codes),chunk)
    palette=bytes(v for i in range(256)for v in(i,(i*3)&255,(i*7)&255))
    header=b'GIF'+version+struct.pack('<HHBBB',width,height,0xf7,0,0)+palette
    extension=b'!\xf9\x04\x09\x03\x00\x02\x00'if gce else b''
    image=b','+struct.pack('<HHHHB',0,0,width,height,(0x40 if interlace else 0)|(0x87 if local else 0))
    full=header+extension+image+(palette if local else b'')+b'\x08'+compressed+b';'
    with Image.open(io.BytesIO(full))as reference:
        assert reference.size==(width,height)
        decoded=bytes(reference.getdata())
    return full,compressed,pixels,decoded

LZW_STREAMS=(
    ([(4,3),(0,3),(1,3),(2,3),(3,4),(6,4),(5,4)],bytes([0,1,2,3,0,1])),
    ([(4,3),(1,3),(6,3),(5,3)],bytes([1,1,1])),
    ([(4,3),(0,3),(1,3),(4,3),(2,3),(3,3),(5,3)],bytes([0,1,2,3])))

def case_specs():
    rows=[]
    def add(subject,label,kind,args,calls=1):rows.append((FAMILY_FUNCTIONS[subject],label,kind,args,calls))
    for count in(0,1,2,16,256):add(0,'palette-'+str(count),'palette',(count,))
    for count in(0,1,2,17,255):add(1,'block-'+str(count),'block',(count,))
    for label in(0xf9,0xfe,0xff):
        for flags in(0,1,6,31):add(2,f'extension-{label}-{flags}','extension',(label,flags))
    for bits in(1,3,8,12):
        for chunk in(1,3,255):add(3,f'codes-{bits}-{chunk}','codes',(bits,chunk),21)
    for stream,(codes,pixels)in enumerate(LZW_STREAMS):
        for chunk in(1,2,255):add(4,f'lzw-{stream}-{chunk}','lzw',(stream,chunk),len(pixels)+2)
    for width,height in((1,1),(3,2),(9,9)):
        for interlace in(0,1):
            for chunk in(1,255):add(5,f'image-{width}-{height}-{interlace}-{chunk}','image',(width,height,interlace,chunk,0))
    add(5,'image-ignore','image',(3,2,0,1,1))
    add(5,'image-allocation-failure','image-allocation-failure',())
    for mode in('bad-magic','bad-version','trailer','87a','89a','local-extension'):
        add(6,'frame-'+mode,'frame',(mode,),2 if mode in('87a','89a','local-extension')else 1)
    for mode,calls in(('unmatched-timer',1),('default-message',1),('timer-once',1),('timer-loop',5)):
        add(7,'control-'+mode,'control',(mode,),calls)
    return tuple(rows)

CASES=case_specs()
EXPECTED_COUNTS={'exercise':{'cases':len(CASES),'function_calls':sum(row[4]for row in CASES)}}

def exercise(guests,lookup,out):
    if len(guests)!=3 or len(lookup)!=3:raise ValueError('GIF8 requires original/main/moved owners')
    contexts=[getattr(g,GUEST_INPUT_CONTEXT,None)for g in guests]
    for index,(g,c)in enumerate(zip(guests,contexts)):
        if not isinstance(c,dict)or set(c)!={'profile','module','kernel','breakpoints','fresh_hardware_family'}:raise ValueError('exact GIF8 caller context required')
        if c['fresh_hardware_family']!='GIF_control8'or set(c['breakpoints'])!={STOP}:raise ValueError('GIF8 dedicated hardware/STOP contract differs')
        if _require(g,c['module'],lookup[index]).index!=index:raise ValueError('GIF8 actual ownership order differs')
    spec=contexts[0]['profile']
    if any(c['profile']is not spec for c in contexts):raise ValueError('GIF8 profile object identity differs')
    validate_live_module_pair(guests[1:],[c['module']for c in contexts[1:]],lookup[1:])
    assert spec['bindings']['native_gui_gif_decoder']=='0x22938f8'
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    saved=[];records=[];counts=collections.Counter();traces=[];primary=None
    try:
        for g,c in zip(guests,contexts):
            if hasattr(g,'gui_lifecycle_inputs')or hasattr(g,'fillbox_inputs'):raise ValueError('ambiguous existing GUI input context')
            saved.append((g,dict(vars(g)),g.remote.read(DECODER,DECODER_SIZE)))
            g.gui_lifecycle_inputs={**c,'fresh_hardware_family':'GUI_lifecycle58'}
            g.fillbox_inputs={'profile':c['profile'],'module':c['module']}
        with owned_scope(guests,lookup,out)as(adapters,spec,_),ExitStack()as cleanup,gzip.open(out/'raw-three-way.jsonl.gz','wt',encoding='utf8')as raw:
            frames=frame_contracts(guests,lookup)
            owners=adapters;adapters=[]
            for i,owner in enumerate(owners):
                a=BitmapGuest(owner,lookup[i],frames[i],{STOP});a.initialized_data_module=contexts[i]['module'];a.lifecycle_opcodes=owner.lifecycle_opcodes
                observed=FAMILY_FUNCTIONS+('native_runtime_malloc','native_runtime_free','native_gui_gal_Colors','native_gui_SetTimer','native_gui_KillTimer','native_gui_desk_ResetTimer')
                for name in observed:
                    a.remote.positive[lookup[i][name]]=name;a.remote.add(lookup[i][name])
                if i:a.remote.guards({lookup[0][f['name']]for f in spec['functions']})
                adapters.append(a);traces.append(a.remote);cleanup.callback(stop_observer,a)
            cleanup.callback(lambda:(out/'actual-packed-frame-DMA-lifetime.json').write_text(json.dumps([{'frame':t.frame,'retired':t.retired,'DMA':t.dmas,'exact_pointer_identity_normalizations':t.raw_normalizations}for t in traces],indent=2)+'\n'))
            for subject,label,kind,args,expected_calls in CASES:
                values=[];logs=[]
                for index,g in enumerate(adapters):
                    n=lookup[index];initialize(g,n,spec,index)
                    g.remote.write(DECODER,bytes(DECODER_SIZE));g.remote.write(0x23806e8,W(0,0))
                    g.remote.write(OUTPUT,b'\xa5'*0x1000)
                    assert g.run(n['native_gui_gal_InitOutput'],[])[0]==1
                    calls=[];windows=[];start=len(traces[index].real_entries)
                    def invoke(name,arguments):
                        result,events=g.run(n[name],[a&0xffffffff for a in arguments]);assert not events
                        calls.append(name);return result
                    def stream(data):
                        assert len(data)<0x1000
                        g.remote.write(STREAM,data);g.remote.write(CURSOR,W(STREAM))
                    if kind=='palette':
                        count,=args;stream(bytes((i*23+7)&255 for i in range(count*3)))
                        result=invoke(subject,[CURSOR,count,OUTPUT,OUTPUT+0xf00]);assert result==0
                    elif kind=='block':
                        count,=args;stream(bytes([count])+bytes((i*19)&255 for i in range(count)))
                        result=invoke(subject,[CURSOR,OUTPUT]);assert result==count
                    elif kind=='extension':
                        tag,flags=args;stream(bytes([4,flags,0x34,0x12,3,2,0x51,0x52,0]))
                        g.remote.write(STATE,b'\x5a'*832);result=invoke(subject,[CURSOR,tag,STATE]);assert result==0
                    elif kind=='codes':
                        bits,chunk=args;stream(blocks(bytes((i*37+11)&255 for i in range(19)),chunk))
                        result=[invoke(subject,[CURSOR,bits,1])]
                        result += [invoke(subject,[CURSOR,bits,0])for _ in range(20)]
                    elif kind=='lzw':
                        which,chunk=args;codes,expected=LZW_STREAMS[which];stream(blocks(pack_codes(codes),chunk))
                        result=[invoke(subject,[CURSOR,1,2])]
                        result += [invoke(subject,[CURSOR,0,2])for _ in range(len(expected)+1)]
                        assert result==[0,*expected,0xfffffffe],(label,result)
                    elif kind in('image','image-allocation-failure'):
                        width,height,interlace,chunk,ignore=args if args else(3,2,0,255,0)
                        full,compressed,pixels,expected=literal_image(width,height,chunk,interlace)
                        stream(b'\x08'+compressed)
                        g.remote.write(MY,b'\x5a'*48)
                        g.remote.write(PLANES,bytes(v for plane in range(3)for v in range(256)))
                        if kind=='image-allocation-failure':width=0x100000
                        result=invoke(subject,[CURSOR,MY,PALETTE,width,height,256,PLANES,0,interlace,ignore])
                        if ignore or kind=='image-allocation-failure':assert result==0
                        else:
                            assert result==1;pointer=U(g.remote,MY+36);pitch=U(g.remote,MY+16)
                            actual=b''.join(g.remote.read(pointer+y*pitch,width)for y in range(height))
                            # The factory changes to pass1 row4 then returns
                            # immediately when the height is2 (203addc..adee).
                            # Keep full pixels in the strict three-way check;
                            # do not mislabel this as GIF format conformance.
                            if chunk==255 and not(interlace and height==2):assert actual==expected,(label,actual.hex(),expected.hex())
                            result={'return':result,'bitmap':g.remote.read(MY,48).hex(),'pixels':g.remote.read(pointer,pitch*height).hex(),
                                'independent_GIF_reference_pixels':expected.hex(),'GIF_reference_matches':actual==expected,
                                'native_small_interlace_early_return_domain':bool(interlace and height==2),
                                'native_single_byte_subblock_reference_gap_domain':chunk==1}
                            g.run(n['native_runtime_free'],[pointer])
                    elif kind=='frame':
                        mode,=args;active_gui(g,n,index,spec,out,label)
                        full=literal_image(3,2,1,version=b'87a'if mode=='87a'else b'89a',gce=mode=='local-extension',local=mode=='local-extension')[0]
                        if mode=='bad-magic':full=b'BAD'+full[3:]
                        elif mode=='bad-version':full=full[:3]+b'00z'+full[6:]
                        elif mode=='trailer':full=b';'
                        g.remote.write(STREAM,full);g.remote.write(STATE,bytes(832));g.remote.write(STATE,W(STREAM,STREAM,0,7,0 if mode=='trailer'else 1))
                        # Explicit ordinary input domain for native uninitialized
                        # local flow/size: quiescent stack bytes start at zero.
                        g.remote.write(STACK-4096,bytes(4096))
                        result=[invoke(subject,[0,4,8,0,0,STATE])]
                        if expected_calls==2:
                            assert result[0]==1;g.remote.write(STATE+16,W(0));g.remote.write(STACK-4096,bytes(4096))
                            result.append(invoke(subject,[0,4,8,0,0,STATE]));assert result[1]==0
                        g.run(n['native_gui_TerminateGUI'],[])
                    elif kind=='control':
                        mode,=args;active_gui(g,n,index,spec,out,label)
                        g.remote.write(STREAM,literal_image(3,2,1,gce=True)[0])
                        g.remote.write(INPUT,b'GIF parent\0');g.remote.write(INPUT+64,b'gifctrl\0');g.remote.write(INPUT+96,b'\0')
                        g.remote.write(INPUT+0x180,W(STREAM,0,7,99))
                        descriptor=INPUT+0x140
                        g.remote.write(descriptor,W(0x08000000,0,INPUT,0,0,0,n['native_gui_DefaultMainWinProc'],0,0,159,239,0,0))
                        parent,events=g.run(n['native_gui_CreateMainWindow'],[descriptor]);assert not events and parent not in(0,0xffffffff)
                        window,events=g.run(n['native_gui_CreateWindowEx'],[INPUT+64,INPUT+96,0x08000001,0,17,4,8,32,24,parent,INPUT+0x180]);assert not events and window not in(0,0xffffffff)
                        windows=[(parent,'native_gui_DefaultMainWinProc'),(window,FAMILY_FUNCTIONS[7])]
                        assert U(g.remote,window+116)==n[subject]
                        state=U(g.remote,window+112);assert state and U(g.remote,state)==STREAM
                        result=[]
                        for _ in range(expected_calls):
                            g.remote.write(STACK-4096,bytes(4096))
                            result.append(invoke(subject,[window,0xf00 if mode=='default-message'else 0x144,0x12345 if mode=='unmatched-timer'else 7,0]))
                        result={'returns':result,'state_before_destroy':g.remote.read(state,832).hex()}
                        assert g.run(n['native_gui_DestroyControl'],[window])[0]==1
                        assert g.run(n['native_gui_DestroyMainWindow'],[parent])[0]==1
                        g.run(n['native_gui_MainWindowCleanup'],[parent]);g.run(n['native_gui_TerminateGUI'],[])
                    else:raise AssertionError(kind)
                    assert len(calls)==expected_calls and all(name==subject for name in calls)
                    events=traces[index].real_entries[start:];assert any(e['function']==subject for e in events)
                    memory=snapshot(g,n,spec);heap=bytearray.fromhex(memory['private_heap']);identities=[]
                    for window,provider in windows:
                        actual=U(g.remote,window+116)
                        if actual==n[provider]:
                            heap[window+116-HEAP:window+120-HEAP]=W(lookup[0][provider]);identities.append({'field':hex(window+116),'provider':provider,'actual':actual})
                    memory['private_heap']=heap.hex()
                    memory['GUI_globals']=g.remote.normalize(0x2292500,bytes.fromhex(memory['GUI_globals'])).hex()
                    input_output=bytearray(g.remote.read(INPUT,0x3000));input_identities=[]
                    if windows:
                        # The fixture itself supplies CreateMainWindow's SDK
                        # int4 callback at descriptor+24. Verify that sole
                        # exact input field before canonicalizing its identity.
                        at=INPUT+0x158;actual=U(g.remote,at)
                        assert actual==n['native_gui_DefaultMainWinProc']
                        struct.pack_into('<I',input_output,0x158,lookup[0]['native_gui_DefaultMainWinProc'])
                        input_identities.append({'field':hex(at),'provider':'native_gui_DefaultMainWinProc','actual':actual,'original':lookup[0]['native_gui_DefaultMainWinProc']})
                    value={'result':result,'memory':memory,'decoder':g.remote.read(DECODER,DECODER_SIZE).hex(),
                        'input_and_output':input_output.hex(),'front_and_shadow_pixels':g.remote.read(0x3c0000,0x4b00).hex()}
                    raw.write(json.dumps({'label':label,'implementation':index,'value':value,'actual_entries':events,'verified_window_callback_identities':identities,'verified_fixture_descriptor_callback_identities':input_identities})+'\n');values.append(value);logs.append(calls)
                assert logs[1:]==[logs[0],logs[0]]
                if values[1:]!=[values[0],values[0]]:
                    (out/'first-difference.json').write_text(json.dumps({'subject':subject,'label':label,'values':values},indent=2)+'\n');raise AssertionError(label+' differs')
                counts.update(logs[0]);records.append({'function':subject,'label':label,'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest(),'explicit_calls':expected_calls})
                with gzip.open(out/'partial-cases.json.gz','wt',encoding='utf8')as stream_:json.dump(records,stream_)
                print('GIF8_PASS',len(records),label,flush=True)
            (out/'actual-entry-counts.json').write_text(json.dumps([dict(collections.Counter(e['function']for e in trace.real_entries))for trace in traces],indent=2)+'\n')
    except BaseException as error:primary=repr(error);raise
    finally:
        errors=[]
        for g,namespace,data in reversed(saved):
            try:
                g.remote.write(DECODER,data);assert g.remote.read(DECODER,DECODER_SIZE)==data
                del g.gui_lifecycle_inputs
                del g.fillbox_inputs
                assert vars(g).keys()==namespace.keys()and all(vars(g)[key]is value for key,value in namespace.items())
            except BaseException as error:errors.append(repr(error))
        (out/'decoder-and-namespace-lease.json').write_text(json.dumps({'primary_error':primary,'cleanup_errors':errors,'restored':not errors,'decoder_owned_bytes':DECODER_SIZE},indent=2)+'\n')
        if errors and primary is None:raise RuntimeError(errors)
    return {'result':'PASS','cases':records,'case_count':len(records),'function_calls':sum(counts.values()),'per_function':dict(counts),'intentional_differences':[],
        'uninitialized_native_local_domain':'quiescent zero stack before PaintNextFrame and GifProc timer calls',
        'native_file_style2_initialization_not_claimed':True,'real_GAL_heap_LZW_and_window_callbacks':True,
        'physical_device':False,'NAND_opened':False}
