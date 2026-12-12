"""Original/linked/relocated audio conversion and full normal ring domains."""
import collections,hashlib,json,random,struct
import messagebox_integration_harness as D
from test_messagebox_natural import NaturalRemote
from initialized_data_state import run_initialized_data
from timeout_observer import install
BASE=0x2319a34;SIZE=0xa4;HEAD=0x1c;TAIL=0x20;RECORDS=0x24

def vectors():
    rng=random.Random(9288418);rows=[]
    def ring(head,length):
        raw=bytearray(rng.getrandbits(8)for _ in range(SIZE));tail=(head+length)%16
        struct.pack_into('<II',raw,HEAD,head,tail)
        for slot in range(16):struct.pack_into('<II',raw,RECORDS+slot*8,0x80000000+slot,rng.getrandbits(32))
        return raw
    for head in range(16):
        for length in range(16):
            raw=ring(head,length)
            rows.append(dict(function='native_audio_QueueRegister',label=f'append-head{head}-length{length}',args=[0xfeedbeef,0xa5000000+head*16+length],initial=bytes(raw)))
            if length:
                at=(head+length//2)%16
                rows.append(dict(function='native_audio_QueueRegister',label=f'update-head{head}-length{length}',args=[0x80000000+at,0xf0010000+head*16+length],initial=bytes(raw)))
            if length>=2:
                first=head;last=(head+length-1)%16
                struct.pack_into('<I',raw,RECORDS+first*8,0x12345678);struct.pack_into('<I',raw,RECORDS+last*8,0x12345678)
                rows.append(dict(function='native_audio_QueueRegister',label=f'first-duplicate-head{head}-length{length}',args=[0x12345678,0xffffffff],initial=bytes(raw)))
    numbers=sorted(set([*range(101),0x80000000,0xffffffff,0xffffff9c,101,127,255,256,0x7fffffff]))
    for value in numbers:
        for head,length,match in ((0,0,False),(13,5,False),(6,15,True),(14,4,True)):
            raw=ring(head,length)
            if match:struct.pack_into('<I',raw,RECORDS+((head+1)%16)*8,11)
            rows.append(dict(function='native_audio_DriverSetVolume',label=f'volume-raw{value:x}-head{head}-length{length}-match{match}',args=[value],initial=bytes(raw)))
    return rows

def exercise(gs,ns,out,spec):
    cases=vectors();all_values=[];traces=[]
    modules=[None,json.loads((D.F/'build/system-linked/C/C-probe.json').read_text()),json.loads((out/'moved/C-probe.json').read_text())]
    (out/'input-vectors.json').write_text(json.dumps([{**c,'initial':c['initial'].hex()}for c in cases],indent=2)+'\n')
    for i,g in enumerate(gs):
        remote=g.remote;watch=NaturalRemote(remote);watch.failure=out/('old-entry-'+str(i)+'.json');g.remote=watch
        observer=install(g,out/'timeout-state',str(i),implementation=i,context=lambda:dict(implementation=i,completed=len(values)))
        values=[]
        try:
            for name in ('native_audio_DriverSetVolume','native_audio_QueueRegister','native_runtime_signed_divide'):
                watch.positive[ns[i][name]]=name;watch.add(ns[i][name])
            if i:watch.guards({int(f['start'],0)for f in spec['functions']})
            run_initialized_data(g,ns[i],spec,modules[i],i)
            for c in cases:
                watch.write(BASE,c['initial']);ret,events=g.run(ns[i][c['function']],c['args']);assert not events
                values.append(dict(return_value=ret,audio_state=watch.read(BASE,SIZE).hex()))
                if len(values)%200==0:print('AUDIO_QUEUE',i,len(values),'PASS_EXECUTION',flush=True)
            all_values.append(values);traces.append(dict(collections.Counter(e['function']for e in watch.real_entries)))
            (out/('implementation-'+str(i)+'.json')).write_text(json.dumps(values,indent=2)+'\n')
        finally:
            (out/('trace-'+str(i)+'.json')).write_text(json.dumps(watch.real_entries,indent=2)+'\n')
            for at in tuple(watch.owned):watch.unown(at)
            observer.close();g.remote=remote
    if all_values[1:]!=all_values[:1]*2:
        for number,values in enumerate(zip(*all_values)):
            if values[1:]!=values[:1]*2:
                (out/'first-difference.json').write_text(json.dumps(dict(number=number,input={**cases[number],'initial':cases[number]['initial'].hex()},values=values),indent=2)+'\n');break
        raise AssertionError('software volume conversion or register queue differs')
    assert traces[0]==traces[1]==traces[2]
    records=[dict(function=c['function'],label=c['label'],sha256=hashlib.sha256(json.dumps(v,sort_keys=True).encode()).hexdigest())for c,v in zip(cases,all_values[0])]
    report=dict(result='PASS_AUDIO_VOLUME2_NORMAL_RING_AND_RAW_PERCENT_THREE_WAY',case_count=len(records),per_function=dict(collections.Counter(c['function']for c in cases)),entry_counts=traces[0],all16_ring_heads_and_lengths_tested=True,full_queue_rejects_updates_preserved=True,raw_word_register_values_compared=True,modeled_function_returns=False,whole_system_C_complete=False,physical_device_tested=False)
    (out/'audio-volume-validation.json').write_text(json.dumps(report,indent=2)+'\n');(out/'cases.json').write_text(json.dumps(records,indent=2)+'\n');return records

if __name__=='__main__':D.exercise=exercise;D.main()
