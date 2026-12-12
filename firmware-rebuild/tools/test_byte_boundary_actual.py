"""Actual public _IsHalfHz: all lead bytes, positions, and unaligned inputs."""
import collections,hashlib,json
import messagebox_integration_harness as D
from test_messagebox_natural import NaturalRemote
from initialized_data_state import run_initialized_data
TEXT=0x270d001

def vectors():
    rows=[]
    for lead in range(256):
        for pos in range(6):rows.append(dict(text=bytes([lead])+b'A\x81@',position=pos,alignment=0,label=f'lead{lead:02x}-offset{pos}'))
    for text in (b'',b'A',b'ABC',b'\x81',b'\x81@',b'A\x81@B',b'\xff\xffX\x80',b'AB\0\x81@'):
        for pos in [0xffffffff,0xfffffffe,0x80000000,0x7fffffff,*range(len(text)+4)]:
            for alignment in range(4):rows.append(dict(text=text,position=pos,alignment=alignment,label=f'composite-{text.hex()}-offset{pos:x}-align{alignment}'))
    return rows

def exercise(gs,ns,out,spec):
    inputs=vectors();results=[];traces=[]
    modules=[None,json.loads((D.F/'build/system-linked/C/C-probe.json').read_text()),json.loads((out/'moved/C-probe.json').read_text())]
    (out/'input-vectors.json').write_text(json.dumps([{**c,'text':c['text'].hex()}for c in inputs],indent=2)+'\n')
    for i,g in enumerate(gs):
        old=g.remote;watch=NaturalRemote(old);watch.failure=out/('old-entry-'+str(i)+'.json');g.remote=watch;values=[]
        try:
            for name in('native_gui_text_ByteBoundary','native_runtime_strlen'):watch.positive[ns[i][name]]=name;watch.add(ns[i][name])
            if i:watch.guards({int(f['start'],0)for f in spec['functions']})
            run_initialized_data(g,ns[i],spec,modules[i],i)
            for c in inputs:
                address=TEXT+c['alignment'];watch.write(TEXT,bytes(64));watch.write(address,c['text']+b'\0')
                value,events=g.run(ns[i]['native_gui_text_ByteBoundary'],[address,c['position']]);assert not events and value in(0,1,2)
                assert watch.read(address,len(c['text'])+1)==c['text']+b'\0'
                values.append(value)
            results.append(values);traces.append(dict(collections.Counter(r['function']for r in watch.real_entries)))
            (out/('implementation-'+str(i)+'.json')).write_text(json.dumps(values)+'\n');print('BYTE_BOUNDARY',i,len(values),'PASS_EXECUTION',flush=True)
        finally:
            (out/('actual-trace-'+str(i)+'.json')).write_text(json.dumps(watch.real_entries,indent=2)+'\n')
            for at in tuple(watch.owned):watch.unown(at)
            g.remote=old
    if results[1:]!=results[:1]*2:
        at=next(k for k,row in enumerate(zip(*results))if len(set(row))>1)
        (out/'first-difference.json').write_text(json.dumps(dict(index=at,input={**inputs[at],'text':inputs[at]['text'].hex()},values=[v[at]for v in results]),indent=2)+'\n');raise AssertionError('byte boundary differs')
    assert traces[0]==traces[1]==traces[2]
    records=[dict(function='native_gui_text_ByteBoundary',label=c['label'],value=v)for c,v in zip(inputs,results[0])]
    report=dict(result='PASS_PUBLIC_BYTEBOUNDARY_ORIGINAL_LINKED_MOVED',cases=len(records),all256_lead_bytes=True,unaligned_0_to_3=True,signed_negative_and_far_offsets=True,embedded_NUL_and_terminal_high_bit_lead_preserved=True,entry_counts=traces[0],native_results_or_PC_fixtured=False,whole_system_C_complete=False)
    (out/'byte-boundary-validation.json').write_text(json.dumps(report,indent=2)+'\n');(out/'cases.json').write_text(json.dumps(records,indent=2)+'\n');return records

if __name__=='__main__':D.exercise=exercise;D.main()
