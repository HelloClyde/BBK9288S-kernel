"""Original/linked/moved encoded-image format checks, without renderer stubs."""
import collections,json,struct
import messagebox_integration_harness as D
from test_messagebox_natural import NaturalRemote
from initialized_data_state import run_initialized_data
IMAGE=0x270d000

def vectors():
    cases=[]
    for depth in range(256):
        for tested in(depth,depth^1):cases.append((depth,32,64,32,64,tested,0))
    for width,height in((0,0),(16,32),(32,64),(160,240),(32768,65535),(65535,32768)):
        for w,h,b in((width,height,2),(width+1,height,2),(width,height+1,2),(width,height,258),(65536,height,2),(width,65536,2),(0xffffffff,height,2),(width,0x80000000,2)):
            for alignment in(0,2):cases.append((2,width,height,w,h,b,alignment))
    return cases

def exercise(gs,ns,out,spec):
    cases=vectors();results=[];counts=[];modules=[None,json.loads((D.F/'build/system-linked/C/C-probe.json').read_text()),json.loads((out/'moved/C-probe.json').read_text())]
    for i,g in enumerate(gs):
        old=g.remote;watch=NaturalRemote(old);watch.failure=out/('old-entry-'+str(i)+'.json');g.remote=watch;values=[]
        try:
            name='native_gui_image_CheckFormat';watch.positive[ns[i][name]]=name;watch.add(ns[i][name])
            if i:watch.guards({int(f['start'],0)for f in spec['functions']})
            run_initialized_data(g,ns[i],spec,modules[i],i)
            for depth,width,height,w,h,b,alignment in cases:
                raw=bytearray(16);raw[5]=depth;struct.pack_into('<HH',raw,8,width,height);address=IMAGE+alignment;watch.write(address,raw)
                value,events=g.run(ns[i][name],[address,w&0xffffffff,h&0xffffffff,b&0xffffffff]);assert not events and value in(0,1);assert watch.read(address,16)==raw;values.append(value)
            results.append(values);counts.append(dict(collections.Counter(r['function']for r in watch.real_entries)));print('IMAGE_FORMAT',i,len(values),'PASS_EXECUTION',flush=True)
            (out/('implementation-'+str(i)+'.json')).write_text(json.dumps(values)+'\n')
        finally:
            (out/('trace-'+str(i)+'.json')).write_text(json.dumps(watch.real_entries,indent=2)+'\n')
            for at in tuple(watch.owned):watch.unown(at)
            g.remote=old
    if results[1:]!=results[:1]*2:
        at=next(k for k,v in enumerate(zip(*results))if len(set(v))>1);(out/'first-difference.json').write_text(json.dumps(dict(input=cases[at],values=[r[at]for r in results]),indent=2)+'\n');raise AssertionError('native encoded-image format check differs')
    report=dict(result='PASS_IMAGE_FORMAT1_ORIGINAL_LINKED_MOVED',case_count=len(cases),all256_header_depths_tested=True,raw_argument_high_words_not_truncated=True,halfword_aligned_inputs=True,bytes_not_modified=True,entry_counts=counts,public_SDK_slot_claimed=False,whole_system_C_complete=False)
    records=[dict(function='native_gui_image_CheckFormat',label=str(c),value=v)for c,v in zip(cases,results[0])];(out/'image-format-validation.json').write_text(json.dumps(report,indent=2)+'\n');(out/'cases.json').write_text(json.dumps(records,indent=2)+'\n');return records

if __name__=='__main__':D.exercise=exercise;D.main()
