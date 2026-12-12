"""Private GUI harness: real C heap/ROS/window/desktop/regions/messages.

Font lifecycle, TextOutLen and FillBox execute their actual providers.
Only the explicitly named remaining renderer/hardware/control boundaries have fixtures. Observers execute their original instructions.
"""
import collections,json,random,struct,sys
from pathlib import Path
import time_settings_gui_fixture as F
from test_c_recovery import STACK,STOP
from test_system_c import RET
SELECT=F.BASE+0x6700
EXTERNAL_LIST=F.FAKE+0x200;EXTERNAL_EDIT=F.FAKE+0x210
METHODS=('SliderDispose','SliderGetLineSize','SliderSetLineSize','SliderGetPageSize','SliderSetPageSize',
 'SliderGetRangeMax','SliderGetRangeMin','SliderGetRange','SliderSetRangeMin','SliderSetRangeMax',
 'SliderSetRange','SliderGetSelection','SliderSetSelection','SliderGetChannelRect','SliderGetThumbRect',
 'SliderGetPos','SliderSetPos','SliderGetNumTics','SliderGetTicArray',
 'SliderGetTic','SliderGetTicPos','SliderSetTic','SliderSetTicFreq',
 'SliderGetBuddy','SliderSetBuddy','SliderClearSelection','SliderVerifyPos',
 'SliderClearTics','SliderEnable','SliderDisable')

def run_actual(g,address,args,handlers=None,observers=None,*,stack=STACK,stop=STOP):
    r=g.remote;v=[0x13579bdf^i*0x01010101 for i in range(21)]
    v[6:10]=list(args[:4])+[0]*(4-len(args[:4]));v[15]=0;v[16]=address;v[17]=0;v[18]=stack
    r.write(stack,F.w(stop)+b''.join(F.w(x)for x in args[4:]));r.write(RET,bytes.fromhex('4006'));r.setregs(v)
    if stop!=STOP:assert r.command(f'Z0,{stop:x},2')=='OK'
    handlers=handlers or {};observers=observers or {};guards=set(getattr(g,'old_guard_entries',()));stops=set(handlers)|set(observers)|(set()if getattr(g,'persistent_guards',False)else guards);events=[]
    for pc in stops:assert r.command(f'Z0,{pc:x},2')=='OK'
    try:
        for _ in range(20000):
            reply=r.command('c');assert reply.startswith(('T05','S05')),reply
            a=r.regs();pc=a[16]
            if pc==stop:break
            assert pc not in guards,('old recovered provider executed',hex(pc),[hex(x) for x in a],r.read(a[18],32).hex())
            if pc in observers:
                assert r.command(f'z0,{pc:x},2')=='OK'
                events.append(observers[pc](r,a))
                reply=r.command('s');assert reply.startswith(('T05','S05')),reply
                for target in stops:
                    if not hasattr(r,'active')or target not in r.active:assert r.command(f'Z0,{target:x},2')=='OK'
                if r.regs()[16]==stop:break
                continue
            assert pc in handlers,('unexpected CPU stop',hex(pc))
            value,event=handlers[pc](r,a);events.append(event)
            a[4]=value&0xffffffff;a[16]=RET;r.setregs(a)
        else:raise AssertionError('GUI stop budget exhausted')
        a=r.regs();assert a[16]==stop
        assert a[:4]==v[:4]and a[15]==0 and a[18]==stack+4,('ABI',hex(address),a,v)
        return None if address in g.void_entries else a[4],events
    except TimeoutError:
        # Preserve an actual stuck native/C PC; interruption is diagnostic,
        # never a substitute result or accepted return.
        r.sock.sendall(b'\x03')
        while r.recv_exact(1)!=b'$':pass
        payload=bytearray()
        while True:
            byte=r.recv_exact(1)
            if byte==b'#':break
            payload.extend(byte)
        assert int(r.recv_exact(2),16)==sum(payload)&255;r.sock.sendall(b'+')
        paused=r.regs();g.timeout_observation={'reply':payload.decode(),'registers':paused,'stack':r.read(paused[18],160).hex(),'events':events}
        raise
    finally:
        for pc in stops:
            if not hasattr(r,'active')or pc in r.active:assert r.command(f'z0,{pc:x},2')=='OK'
        if stop!=STOP:assert r.command(f'z0,{stop:x},2')=='OK'

def initialize(guests,lookup):
    F.make_fixture(guests,lookup,normal=(F.PARENT,),style=0x08000000)
    for i,g in enumerate(guests):
        r=g.remote;r.write(0x22f8554,r.read(0x221099c,28));r.write(0x22f8574,bytes(0x100))
        r.write(0x238f138,bytes(0x40));r.write(SELECT,F.w(0))
        r.write(0x238f0dc,bytes(44));r.write(0x238f108,bytes(44));r.write(0x22f863c,b'\x00\x08\x3a');r.write(0x22932ec,F.w(0));r.write(STACK-4096,bytes(4096))
        sem=0x2319ec4+48;r.write(sem,F.w(sem)+F.w(sem)+b'\x01\x01\0\0');r.write(0x2319e00,b'\0\0')
        value,_=g.run(lookup[i]['native_heap_init'],[F.BASE+0x8000,F.BASE+0xf000]);assert value==0
        from gui_actual_font_input import initialize as initialize_actual_font
        initialize_actual_font(g,lookup[i],F,run_actual)

def make_handlers(g,lookup,*,confirm=6,mutate=None):
    r=g.remote;events=[];counter=collections.Counter();created_objects=[];created_windows=[];class_records=[]
    owned=set(lookup.values())
    def args(v,n):return list(v[6:6+min(n,4)])+list(struct.unpack('<'+'I'*max(n-4,0),r.read(v[18]+4,max(n-4,0)*4)))
    primitives={0x200cf54:('Draw3DControlFrame',7),0x20209c8:('Rectangle',5),0x2020bd0:('FocusRect',5),
      0x202608a:('DrawIcon',6),
      0x2022c3c:('PutImageArea',6),0x2022e50:('PutSubImageArea',8),0x2038a9c:('Draw3DDownFrame',6),
      0x2038d22:('Draw3DBorder',5),0x2038996:('Draw3DUpFrame',6),
      0x2007124:('MemToScreen',4),0x202d254:('final-input-cleanup',4),0x2037284:('TerminateGUI',0),0x209716e:('exit',1)}
    def primitive(remote,v):
        label,n=primitives[v[16]];a=args(v,n);event={'backend':label,'args':a,'instant':F.u32(r,F.INSTANT)}
        if label=='TextOutLen':event['text']=r.read(a[3],40).hex()
        if label=='DrawTextEx':
            event['rect']=r.read(a[3],16).hex();event['args'][3]='rectangle'
            if a[5]&0x400:
                x,y,_,_=struct.unpack('<4i',r.read(a[3],16));r.write(a[3],F.rect((x,y,x+32,y+12)))
            return 12,event
        return 0,event
    def callback(remote,v):
        a=args(v,4)
        # SDK MSG_SIZECHANGING / MSG_CHANGESIZE use real default geometry.
        # The old MoveWindow fixture never consumed the missing output rect.
        if a[1]in(0x22,0x25):
            value,trace=run_actual(g,lookup['native_gui_default_20_5f'],a,handlers,{},stack=0x27ed000,stop=0x27ff060)
            r.setregs(v)
            assert value==0
        event={'backend':'external-host-callback','args':a}
        if a[1]in(0xb0,0xb2)and a[3]:event['args'][3]=r.read(a[3],16).hex()
        if a[1]in(0x25,0x26):
            if a[2]:event['args'][2]=r.read(a[2],16).hex()
            if a[3]:event['args'][3]=r.read(a[3],16).hex()
        if a[1]==0x22 and a[2]:event['args'][2]=r.read(a[2],16).hex()
        return 0,event
    def constant(label,value,argument_count=1):
        def invoke(remote,v):return value,{'backend':label,'args':args(v,argument_count)}
        return invoke
    handlers={pc:primitive for pc in primitives}
    handlers.update({F.FAKE+i*16:callback for i in range(5)})
    handlers.update({F.FAKE+0x90:constant('GAL-width',160),F.FAKE+0xa0:constant('GAL-height',240),
      F.FAKE+0x100:constant('hardware-x',11,0),F.FAKE+0x110:constant('hardware-y',22,0),
      F.FAKE+0x130:constant('GAL-property0',1),F.FAKE+0x140:constant('GAL-property1',2),F.FAKE+0x150:constant('GAL-property2',4),
      0x202fdec:constant('resource-metric',5),0x2032ecc:constant('desktop-bitmap-name',F.TEXT,0),
      0x20330b6:constant('font-width',8,0),0x20330d2:constant('font-height',16,0),
      0x208ae00:constant('secondary-volume-hardware',0),0x20092ca:constant('unrestored-screen-action-0092CA',0,0)})
    def gc_alloc(remote,v):
        from gui_actual_font_input import allocate_component_gc
        a=args(v,4);allocate_component_gc(g,lookup,F,a,F.u32(r,v[18]+4))
        return 0,{'backend':'component-GAL-AllocateGC','args':a}
    handlers[F.FAKE+0x180]=gc_alloc;handlers[F.FAKE+0x190]=constant('GAL-FreeGC',0)
    def save(remote,v):
        buffer=F.u32(r,v[18]+4);size=v[8]*v[9]*F.u32(r,F.GAL+4);assert size<=4096
        r.write(buffer,bytes(size));return 0,{'backend':'SaveScreenBox','args':args(v,4),'size':size}
    handlers[0x2026f1a]=save
    handlers[0x201dae4]=constant('PutSavedBox',0);handlers[0x2026f8a]=constant('PutSavedScreen',0)
    def message_box(remote,v):
        if mutate:mutate(remote,v)
        return confirm,{'backend':'MessageBox','args':args(v,4),'reply':confirm}
    handlers[0x202a60a]=message_box
    def help_backend(remote,v):return 0,{'backend':'Help','args':args(v,2)}
    handlers[0x2038ff0]=help_backend
    list_count=0;list_selection=0
    def list_callback(remote,v):
        nonlocal list_count,list_selection
        a=args(v,4);event={'backend':'external-listbox-callback','args':a}
        if a[1]in(0x25,0x26):
            if a[2]:event['args'][2]=r.read(a[2],16).hex()
            if a[3]and a[1]==0x26:event['args'][3]=r.read(a[3],16).hex()
        if a[1]in(0xb0,0xb2)and a[3]:event['args'][3]=r.read(a[3],16).hex()
        if a[1]==0xf180:
            # Proven original ADDSTRING consumer reads offsets4/8/12 only.
            # InsPos offset0 is intentionally not an input to this contract.
            text,flag,icon=struct.unpack('<3I',r.read(a[3]+4,12))
            event['args'][3]={'text':r.read(text,12).hex(),'flag':flag,'icon':icon}
            value=list_count;list_count+=1;return value,event
        if a[1]==0xf19e:list_selection=a[2]
        if a[1]==0xf19f:return list_selection,event
        if a[1]==0xf18b:return list_count,event
        return 0,event
    def edit_callback(remote,v):
        a=args(v,4)
        if a[1]==0x60:r.write(a[0]+108,F.w(F.BASE+0x6b00))
        if a[1]in(0x25,0x26):
            if a[2]:a[2]=r.read(a[2],16).hex()
            if a[3]and a[1]==0x26:a[3]=r.read(a[3],16).hex()
        if a[1]in(0xb0,0xb2)and a[3]:a[3]=r.read(a[3],16).hex()
        return 0,{'backend':'external-edit-callback','args':a}
    handlers[EXTERNAL_LIST]=list_callback;handlers[EXTERNAL_EDIT]=edit_callback
    handlers.update(getattr(g,'boundary_handlers',{}))
    actual_observers={}
    from gui_actual_frame_input import observe_actual_entries
    observe_actual_entries(g,lookup,F,primitives,handlers,actual_observers,args)
    from gui_actual_font_input import observe_system_metrics
    observe_system_metrics(g,lookup,handlers,actual_observers,args)
    for pc in handlers:assert pc not in owned,('fixture would replace actual C provider',hex(pc))
    def observe_release(remote,v):return {'observe':'ReleaseDC','dc':v[6],'instant':F.u32(r,F.INSTANT)}
    def observe_quit(remote,v):return {'observe':'PostQuitMessage','window':v[6]}
    observers={lookup['native_gui_ReleaseDC']:observe_release,lookup['native_gui_PostQuitMessage']:observe_quit}
    observers.update(actual_observers)
    return handlers,observers

def register_external(g,lookup,handlers,observers,name,callback):
    """Real C registry; terminal callback belongs to a separate native control."""
    at=F.CLASS+64;g.remote.write(at,struct.pack('<6I',name,0,0,0,callback,0))
    value,events=run_actual(g,lookup['native_gui_RegisterWindowClass'],[at],handlers,observers)
    assert value==1;return events

def callback_fields(r,lookup,windows=(),objects=(),parameters=()):
    fields=[]
    for bucket in range(26):
        node=F.u32(r,0x2292520+bucket*4);seen=set()
        while node:
            assert node not in seen and len(seen)<64;seen.add(node)
            title=r.read(node,16).split(b'\0')[0]
            if title==b'SLIDERCTRL':
                assert F.u32(r,node+24)==lookup['native_settings_SliderProc'];fields.append((node+24,'native_settings_SliderProc'))
            node=F.u32(r,node+36)
    for window,proc in windows:
        assert F.u32(r,window+116)==lookup[proc],('main/control callback retained wrong body',hex(window),proc,hex(F.u32(r,window+116)),hex(lookup[proc]))
        fields.append((window+116,proc))
    for a in objects:
        for i,short in enumerate(METHODS):
            name='native_settings_'+short;assert F.u32(r,a+108+i*4)==lookup[name],('slider method provenance',hex(a),i,name)
            fields.append((a+108+i*4,name))
        window=F.u32(r,a);assert F.u32(r,window+116)==lookup['native_settings_SliderProc'];fields.append((window+116,'native_settings_SliderProc'))
    for a,proc in parameters:
        assert F.u32(r,a+24)==lookup[proc];fields.append((a+24,proc))
    return fields

def snapshot(g,lookup,original_lookup,*,windows=(),objects=(),parameters=(),historical_fields=()):
    r=g.remote;fields=callback_fields(r,lookup,windows,objects,parameters)
    # These exact fields were asserted at their real typed producer while live.
    # After free, retain ordinary bytes if overwritten; only unchanged callback
    # words at those proven locations receive relocation normalization.
    fields+=list(historical_fields)
    regions=[(F.BASE,F.SIZE),(F.G,F.GS),(F.K,F.KS),(0x22f8554,0x100),(0x238f138,0x40),
        (0x231a790,20),(0x2319ec4+48,12),(0x2268278,4),(0x2380248,16),(0x23806d0,12),(0,256)]
    memory=[]
    for a,size in regions:
        from gui_actual_font_input import normalize as normalize_actual_font
        data=normalize_actual_font(g,lookup,original_lookup,a,r.read(a,size))
        for field,name in fields:
            if a<=field<a+size and F.u32(r,field)==lookup[name]:data[field-a:field-a+4]=F.w(original_lookup[name])
        memory.append({'address':hex(a),'bytes':data.hex()})
    from gui_actual_font_input import state as actual_font_state
    return memory+actual_font_state(g,lookup,original_lookup)

