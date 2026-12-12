"""Original/linked/moved statistics on actual allocated and fragmented heaps."""
import collections,hashlib,json,random,struct
import messagebox_integration_harness as D
from test_messagebox_natural import NaturalRemote
from initialized_data_state import run_initialized_data
from gui_lifecycle_cases import U,W
HEAP=0x2760000;SIZE=0x4000;META=0x231a790;STATS=0x22f8510

def exercise(gs,ns,out,spec):
    vectors=[]
    for count in range(25):
        for free in('none','even','odd','front','back','all'):
            for target in('native_heap_UpdateFreeStatistics','native_heap_GetFreeBytes'):vectors.append((count,free,target))
    modules=[None,json.loads((D.F/'build/system-linked/C/C-probe.json').read_text()),json.loads((out/'moved/C-probe.json').read_text())]
    results=[];counts=[]
    for i,g in enumerate(gs):
        old=g.remote;watch=NaturalRemote(old);watch.failure=out/('old-entry-'+str(i)+'.json');g.remote=watch;values=[]
        try:
            for name in('native_heap_UpdateFreeStatistics','native_heap_GetFreeBytes'):watch.positive[ns[i][name]]=name;watch.add(ns[i][name])
            if i:watch.guards({int(f['start'],0)for f in spec['functions']})
            run_initialized_data(g,ns[i],spec,modules[i],i)
            for count,free,target in vectors:
                watch.write(HEAP,b'\x5a'*SIZE);watch.write(STATS,W(0xaabbccdd,0x98765432));sem=0x2319ef4;watch.write(sem,W(sem,sem)+b'\x01\x01\0\0');watch.write(0x2319e00,b'\0\0')
                ret,events=g.run(ns[i]['native_heap_init'],[HEAP,HEAP+SIZE]);assert ret==0 and not events
                allocated=[]
                for k in range(count):
                    a,events=g.run(ns[i]['native_runtime_malloc'],[4+(k*37)%200]);assert a and not events;allocated.append(a)
                for k,a in enumerate(allocated):
                    if free=='all'or free=='even'and k%2==0 or free=='odd'and k%2==1 or free=='front'and k<count//2 or free=='back'and k>=count//2:
                        _,events=g.run(ns[i]['native_runtime_free'],[a]);assert not events
                before=watch.read(HEAP,SIZE);meta=watch.read(META,20)
                ret,events=g.run(ns[i][target],[]);assert not events
                assert watch.read(HEAP,SIZE)==before and watch.read(META,20)==meta
                values.append(dict(return_value=ret,heap_metadata=meta.hex(),statistics=watch.read(STATS,8).hex(),heap_sha256=hashlib.sha256(before).hexdigest()))
            results.append(values);counts.append(dict(collections.Counter(e['function']for e in watch.real_entries)))
            (out/('implementation-'+str(i)+'.json')).write_text(json.dumps(values,indent=2)+'\n');print('HEAP_STATS',i,len(values),'PASS_EXECUTION',flush=True)
        finally:
            (out/('trace-'+str(i)+'.json')).write_text(json.dumps(watch.real_entries,indent=2)+'\n')
            for at in tuple(watch.owned):watch.unown(at)
            g.remote=old
    if results[1:]!=results[:1]*2:
        at=next(k for k,row in enumerate(zip(*results))if row[1:]!=row[:1]*2)
        (out/'first-difference.json').write_text(json.dumps(dict(index=at,input=vectors[at],values=[r[at]for r in results]),indent=2)+'\n');raise AssertionError('real heap statistics differs')
    records=[dict(function=v[2],label=f'alloc{v[0]}-free{v[1]}',sha256=hashlib.sha256(json.dumps(r,sort_keys=True).encode()).hexdigest())for v,r in zip(vectors,results[0])]
    report=dict(result='PASS_HEAP_STATISTICS2_ACTUAL_ALLOCATOR_ORIGINAL_LINKED_MOVED',case_count=len(records),per_function=dict(collections.Counter(v[2]for v in vectors)),entry_counts=counts,actual_malloc_free_coalescing_and_empty_heaps=True,heap_and_descriptors_not_modified_by_query=True,normal_function_returns_not_fixtured=True,whole_system_C_complete=False)
    (out/'heap-statistics-validation.json').write_text(json.dumps(report,indent=2)+'\n');(out/'cases.json').write_text(json.dumps(records,indent=2)+'\n');return records

if __name__=='__main__':D.exercise=exercise;D.main()
