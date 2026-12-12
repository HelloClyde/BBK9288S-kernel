"""Legal coordinate/key/timer/ring transitions with strict full state compare."""
from pathlib import Path
import collections,gzip,hashlib,json,struct
from gui_event_cases import initialize,snapshot,prepare_flag,INPUT,OUTPUT,POINT,EVENT,QUEUE,MESSAGE,U,W

def scenes(spec):
    rows=[]
    def add(name,label,action):rows.append((name,label,action))
    for xy in [(-10,-20),(200,300),(159,239)]:
        add('native_gui_ial_SetMouseXY','supported-clamping-'+str(xy),lambda g,n,i,xy=xy:g.run(n['native_gui_ial_SetMouseXY'],[v&0xffffffff for v in xy]))
    for rect in [(3,7,120,200),(0,0,158,238)]:
        add('native_gui_ial_SetMouseRange','normal-center-'+str(rect),lambda g,n,i,rect=rect:g.run(n['native_gui_ial_SetMouseRange'],list(rect)))
    for bits in (0x3d,0x3b,0x37,0x2f,0x1f,0x3f):
        add('native_gui_event_FirstClearKeyBit','six-bit-scan-'+hex(bits),lambda g,n,i,bits=bits:g.run(n['native_gui_event_FirstClearKeyBit'],[bits]))
    for raw,pressed in [(254,1),(253,1),(0x3d,0)]:
        def raw_key(g,n,i,raw=raw,pressed=pressed):
            g.remote.write(0x22681ec,bytes([raw]));g.remote.write(0x22681f4,bytes([pressed]))
            return g.run(n['native_gui_event_ReadKeyCode'],[OUTPUT])
        add('native_gui_event_ReadKeyCode','normal-IRQ-key-'+str((raw,pressed)),raw_key)
    for x,y in [(920,1120),(1079,881),(1000,1000)]:
        def calibrate(g,n,i,x=x,y=y):
            g.remote.write(0x229230e,struct.pack('<HH',x,y))
            g.remote.write(POINT,struct.pack('<5H',0,x,y,0,0))
            return g.run(n['native_gui_event_CalibrateTouch'],[POINT])
        add('native_gui_event_CalibrateTouch','valid-panel-point-'+str((x,y)),calibrate)
    def separate_destination(g,n,i):
        g.remote.write(POINT,struct.pack('<5H',0,42,57,0,0))
        return g.run(n['native_gui_event_CalibrateTouch'],[POINT])
    add('native_gui_event_CalibrateTouch','global-acquisition-ignores-destination-raw-words',separate_destination)
    def release(g,n,i):
        g.remote.write(0x2380068,b'\0');g.remote.write(0x23800a8,W(40,70))
        return g.run(n['native_gui_event_ReadTouchTransition'],[OUTPUT,OUTPUT+4,OUTPUT+8])
    add('native_gui_event_ReadTouchTransition','normal-touch-release',release)
    def edge(g,n,i):
        g.remote.write(0x229230e,struct.pack('<HH',1079,881))
        return g.run(n['native_gui_ial_UpdateMouse'],[])
    add('native_gui_ial_UpdateMouse','calibrated-edge-clamps-to-configured-range',edge)
    for flags in (4,8,16):
        add('native_gui_event_Collect','tag-'+str(flags),lambda g,n,i,flags=flags:g.run(n['native_gui_event_Collect'],[flags,EVENT]))
    for now in (10,300):
        def timeout(g,n,i,now=now):
            g.remote.write(0x2293718,W(now));g.remote.write(0x229338c,W(300))
            return g.run(n['native_gui_event_Collect'],[0,EVENT])
        add('native_gui_event_Collect','deadline-'+str(now)+'-of300',timeout)
    def repeat(g,n,i):
        g.remote.write(0x226816d,b'\1')
        assert g.run(n['native_gui_event_Collect'],[2,EVENT])[0]==1
        g.remote.write(0x2293718,W(400));g.remote.write(0x229338c,W(300))
        g.remote.write(EVENT,bytes(28))
        return g.run(n['native_gui_event_Collect'],[0,EVENT])
    add('native_gui_event_Collect','actual-cached-key-press-repeat',repeat)
    for orientation,down in [(0,False),(1,True)]:
        def key(g,n,i,orientation=orientation,down=down):
            g.remote.write(0x23806d0,W(orientation));g.remote.write(0x226816d,bytes([int(down)]))
            g.remote.write(0x2293375,bytes([int(not down)]))
            return g.run(n['native_gui_event_Collect'],[2,EVENT])
        add('native_gui_event_Collect','normal-key-'+str((orientation,down)),key)
    for previous,moved in [(4,True),(4,False),(0,True)]:
        def mouse(g,n,i,previous=previous,moved=moved):
            g.run(n['native_gui_ial_UpdateMouse'],[]);g.remote.write(0x23806a4,W(previous))
            if not moved:
                g.remote.write(0x23806a8,W(U(g.remote,0x2268150)))
                g.remote.write(0x2293370,W(U(g.remote,0x2268154)))
            return g.run(n['native_gui_event_Collect'],[1,EVENT])
        add('native_gui_event_Collect','actual-mouse-state-'+str((previous,moved)),mouse)
    for capacity,read,write in [(4,1,3),(4,0,3),(1,0,0)]:
        def ring(g,n,i,capacity=capacity,read=read,write=write):
            assert g.run(n['native_gui_internal_InitQueue'],[QUEUE,capacity])[0]==1
            g.remote.write(QUEUE+24,W(read,write))
            return g.run(n['native_gui_event_Enqueue'],[QUEUE,MESSAGE])
        add('native_gui_event_Enqueue','valid-ring-'+str((capacity,read,write)),ring)
    for pattern,tick in [(0x10,0),(0x100,0xfffffffc)]:
        def timer(g,n,i,pattern=pattern,tick=tick):
            prepare_flag(g,n,spec,pattern);g.remote.write(0x2293718,W(tick))
            return g.run(n['native_gui_event_PollTimer'],[])
        add('native_gui_event_PollTimer','normal-tick-'+str((pattern,tick)),timer)
    for pattern,is_return in [(1,1),(0x100,0),(0x100,1)]:
        def wait(g,n,i,pattern=pattern,is_return=is_return):
            prepare_flag(g,n,spec,pattern)
            return g.run(n['native_gui_ial_WaitEvent'],[is_return])
        add('native_gui_ial_WaitEvent','ready-flag-no-scheduling-'+str((pattern,is_return)),wait)
    return rows

def exercise(guests,lookup,out,spec):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);records=[];counts=collections.Counter()
    for subject,label,action in scenes(spec):
        values=[]
        for i,g in enumerate(guests):
            initialize(g,lookup[i],spec,i);result=action(g,lookup[i],i)
            values.append({'result':result,'memory':snapshot(g,lookup[i],spec)})
        if values[1:]!=[values[0],values[0]]:
            (out/'first-difference.json').write_text(json.dumps({'function':subject,'label':label,'values':values},indent=2)+'\n')
            raise AssertionError(subject+' '+label+' differs')
        counts[subject]+=1
        records.append({'function':subject,'label':label,'values':values[0],
                        'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
        with gzip.open(out/'partial-cases.json.gz','wt',encoding='utf-8')as stream:json.dump(records,stream)
        print('GUI event matrix PASS',len(records),subject,label,flush=True)
    return {'result':'PASS','cases':records,'case_count':len(records),'function_calls':len(records),'per_function':dict(counts),
            'full_private_cached_event28_compared_without_masks':True,'known_stack_correction_not_in_ordinary_cases':True}
