"""Strict ordinary audio-control states, with codec suppliers left explicitly open.

Actual register storage/allocator/loops are exercised. No codec or audio-worker
result is supplied. These are component inputs, not AudioOpen provenance or
physical audio/USB application validation.
"""
import collections,hashlib,json,os,struct
import messagebox_integration_harness as D
from test_messagebox_natural import NaturalRemote
from initialized_data_state import run_initialized_data
from launcher_flow_oracle_common import REQUIRED_GUEST_QEMU_ARGS
from timeout_observer import install

W=lambda *v:struct.pack('<'+'I'*len(v),*(x&0xffffffff for x in v))
HEAP=0x2760000;HEAP_SIZE=0x4000;OUT=0x270d000
SCRATCH=(0x2319a04,0x2319a00,0x2319a14,0x2319a18,0x2319a1c,0x2319a20)
PORTS=((0x481a2,2),(0x481a6,1),(0x4014b,1),(0x300f46,1),
       (0x300022,1),(0x300020,1),(0x300046,1),(0x402dc,4))
ROOTS=('native_audio_GetStatus','native_audio_CloseAll','native_audio_ReleaseScratchBuffers',
 'native_audio_ForceHardwareIdle','native_audio_ShutdownStep','native_audio_ControlDelay','native_audio_SetHardwareMode')

def vectors():
    rows=[]
    for slot in (-1,*range(10)):
        rows.append(dict(name=ROOTS[0],args=[0,OUT],slot=slot,label=f'global-presence-{slot}'))
    for handle in (11,12,0xffffffff,0x80000000,0x7fffffff,*range(1,11)):
        rows.append(dict(name=ROOTS[0],args=[handle,OUT],label=f'invalid-or-absent-{handle:x}'))
    for units in (0,1,2,3,7,0x10000,0x10001,0x10007,0xffff0000,0xffff0002):rows.append(dict(name=ROOTS[5],args=[units],label=f'delay-{units}'))
    for count in (0,1,2,3,4,0xffffffff,0x7fffffff,0x80000000):
        for initial in (0,0x55,0xff):rows.append(dict(name=ROOTS[4],args=[],count=count,initial=initial,label=f'shutdown-{count:x}-{initial:x}'))
    for flag in (0,1,0xffffffff):
        for initial in (0,0xff):rows.append(dict(name=ROOTS[3],args=[],flag=flag,initial=initial,label=f'force-idle-{flag:x}-{initial:x}'))
    for mode in (0,1,2,3,0xffffffff,0x80000000):
        for rate in ((8000,16000,44100,48000)if mode&2 and not mode&1 else(16000,)):
            for initial in(0,0x55,0xff):rows.append(dict(name=ROOTS[6],args=[mode],rate=rate,initial=initial,label=f'mode-{mode:x}-rate{rate}-initial{initial:x}'))
    for mask in range(64):rows.append(dict(name=ROOTS[2],args=[],mask=mask,flag=1,label=f'release-mask{mask:x}'))
    rows.append(dict(name=ROOTS[2],args=[],mask=63,flag=0,label='scratch-guard-off'))
    for initial in(0,0x55,0xff):rows.append(dict(name=ROOTS[1],args=[],initial=initial,label=f'close-empty-{initial:x}'))
    return rows

def prepare(g,n,c):
    r=g.remote;initial=c.get('initial',0)
    # Timer starts disabled. We do not normalize any observed output bytes.
    for at,size in PORTS:r.write(at,bytes([initial&0xfe if at==0x481a6 else initial])*size)
    r.write(0x2319a34,bytes(0x40));r.write(0x2319a3c,W(c.get('rate',16000)))
    r.write(0x2319a4c,W(c.get('count',0)));r.write(0x2319a48,W(c.get('flag',0)))
    slots=bytearray(640)
    for index in range(10):struct.pack_into('<I',slots,index*64+4,0xffffffff)
    if c.get('slot',-1)>=0:struct.pack_into('<I',slots,c['slot']*64+4,0)
    r.write(0x231962c,slots);r.write(0x23198ac,W(0xffffffff));r.write(OUT,bytes(range(24)))
    for at in SCRATCH:r.write(at,W(0))
    r.write(0x23918f4,W(0));allocated=[]
    if c['name']==ROOTS[2]:
        sem=0x2319ef4;r.write(sem,W(sem,sem)+b'\1\1\0\0');r.write(0x2319e00,b'\0\0')
        r.write(HEAP,b'\x5a'*HEAP_SIZE);ret,events=g.run(n['native_heap_init'],[HEAP,HEAP+HEAP_SIZE]);assert ret==0 and not events
        for index,at in enumerate(SCRATCH):
            if c['mask']&(1<<index):
                ptr,events=g.run(n['native_runtime_malloc'],[36+index*4]);assert ptr and not events
                r.write(ptr,bytes([index+1])*(36+index*4));r.write(at,W(ptr));allocated.append(ptr)
        r.write(0x23918f4,W(c['flag']))
    return allocated

def exercise(gs,ns,out,spec):
    cases=vectors();all_values=[]
    limit=int(os.environ.get('BBK_AUDIO_CONTROL_LIMIT','0'))
    if limit:cases=cases[:limit]
    (out/'input-vectors.json').write_text(json.dumps(cases,indent=2)+'\n')
    modules=[None,json.loads((D.F/'build/system-linked/C/C-probe.json').read_text()),json.loads((out/'moved/C-probe.json').read_text())]
    for index,g in enumerate(gs):
        # The bounded 100/200-unit ordinary-C loops execute with every old
        # recovered entry guarded. Preserve the initial five-second timeout
        # evidence; allow a declared deadline rather than replacing the delay.
        g.remote.sock.settimeout(60)
        old=g.remote;watch=NaturalRemote(old);watch.failure=out/('old-entry-'+str(index)+'.json');g.remote=watch
        values=[];observer=install(g,out/'timeout-state',str(index),implementation=index,context=lambda:dict(completed=len(values)))
        try:
            for name in ROOTS:
                watch.positive[ns[index][name]]=name;watch.add(ns[index][name])
            if index:watch.guards({int(f['start'],0)for f in spec['functions']})
            # All three physical handlers are unclosed in this component stage.
            for pc in (0x200947a,0x20046f0,0x2009d00,0x14,0x74,0x1584):watch.negative.add(pc);watch.add(pc)
            run_initialized_data(g,ns[index],spec,modules[index],index)
            for serial,c in enumerate(cases):
                allocated=prepare(g,ns[index],c)
                result,events=g.run(ns[index][c['name']],c['args']);assert not events
                value=dict(result=result,ports=[watch.read(at,size).hex()for at,size in PORTS],
                    state=watch.read(0x2319a34,0x40).hex(),scratch_flag=watch.read(0x23918f4,4).hex(),
                    scratch_pointers=[watch.read(at,4).hex()for at in SCRATCH],status=watch.read(OUT,24).hex(),
                    stream_records=watch.read(0x231962c,640).hex())
                if c['name']==ROOTS[2]:
                    value['heap_metadata']=watch.read(0x231a790,20).hex()
                    value['heap_sha256']=hashlib.sha256(watch.read(HEAP,HEAP_SIZE)).hexdigest()
                    if not c['flag']:
                        for ptr in allocated:_,events=g.run(ns[index]['native_runtime_free'],[ptr]);assert not events
                values.append(value)
                if len(values)%25==0:print('AUDIO_CONTROL',index,len(values),'PASS_EXECUTION',flush=True)
            all_values.append(values)
        finally:
            (out/('implementation-'+str(index)+'.json')).write_text(json.dumps(values,indent=2)+'\n')
            (out/('entries-'+str(index)+'.json')).write_text(json.dumps(watch.real_entries,indent=2)+'\n')
            for pc in tuple(watch.owned):watch.unown(pc)
            observer.close();g.remote=old
    if all_values[0]!=all_values[1]or all_values[0]!=all_values[2]:
        serial=next(k for k,row in enumerate(zip(*all_values))if row[1:]!=row[:1]*2)
        (out/'first-difference.json').write_text(json.dumps(dict(case=serial,input=cases[serial],values=[v[serial]for v in all_values]),indent=2)+'\n')
        raise AssertionError('audio control component state differs')
    report=dict(result='PASS_SCOPED_AUDIO_CONTROL_QUIESCENT_AND_REAL_HEAP_COMPONENTS',case_count=len(cases),
        per_function=dict(collections.Counter(c['name']for c in cases)),whole_USB_app_runtime_verified=False,
        active_codec_and_audio_worker_domain_still_unclosed=True,physical_audio_and_exact_delay_timing_verified=False,
        component_record_inputs_are_not_AudioOpen_provenance=True,whole_system_C_complete=False)
    (out/'audio-control-validation.json').write_text(json.dumps(report,indent=2)+'\n')
    return [dict(input=c,output=v)for c,v in zip(cases,all_values[0])]

if __name__=='__main__':
    D.exercise=exercise
    D.main(guest_options_for_guest=lambda out,name:dict(qemu_args=(*REQUIRED_GUEST_QEMU_ARGS,'-d','int','-D',str(out/(name+'-IRQ.log')))))
    # D.main has disposed/reaped all owned guests before these checks.
    root=D.A
    import sys
    leaf=sys.argv[sys.argv.index('--out')+1]if '--out'in sys.argv else'oracle-first'
    logs=[root/leaf/(name+'-IRQ.log')for name in('original','linked','moved')]
    assert all(p.read_bytes()==b''for p in logs),'physical IRQ/NMI dispatch invalidates quiescent component scope'
    (root/leaf/'IRQ-LOGS.json').write_text(json.dumps(dict(result='PASS_ZERO_IRQ_AFTER_OWNED_PROCESS_CLEANUP',files=[str(p)for p in logs]),indent=2)+'\n')
