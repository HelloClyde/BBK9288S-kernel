"""Real SDK callers through all three complete original/main/moved images."""
from pathlib import Path
import argparse,collections,hashlib,json,struct,sys
import messagebox_integration_harness as D
from test_messagebox_natural import NaturalRemote
from oracle_provider_aliases import original_provider_symbols,selected_C_provider_symbols,expand_provider_aliases
from initialized_data_state import typed_fields,source_image,canonicalize,ROM,RAM,SIZE
from launcher_flow_oracle_common import REQUIRED_GUEST_QEMU_ARGS
from guest_cleanup import cleanup_resources,finish_cleanup
from timeout_observer import install
from audio_api_probe import probe,CODE
from test_audio_control_actual import prepare,PORTS,ROOTS,OUT,W
SLOTS=((0x200023c,'native_audio_CloseAll'),(0x2000260,'native_audio_GetStatus'),(0x2000274,'native_audio_DriverSetVolume'))
def digest(raw):return hashlib.sha256(raw).hexdigest()
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--build',default='system-linked');parser.add_argument('--out',default='audio-api');args=parser.parse_args()
    out=D.A/args.out;out.mkdir();F=D.F
    spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text())
    images=[D.config.SOURCE,F/'build'/args.build/'kernel-system-C.bin',F/'build/system-moved/kernel-system-C.bin']
    modules=[None,*[json.loads(p.parent.joinpath('C/C-probe.json').read_text()) for p in images[1:]]]
    ns=[original_provider_symbols(spec),*[selected_C_provider_symbols(spec,{**m['symbols'],**m.get('CPU_labels',{}),**m.get('C_support',{})}) for m in modules[1:]]]
    ns=[expand_provider_aliases(spec,n)for n in ns]
    raw,application=probe(out/'SDK-consumer');guests=[];observers=[];watches=[];ownership=[];all_values=[]
    cases=[dict(name=ROOTS[0],args=[0,OUT],slot=slot,label=f'global-presence-{slot}')for slot in(-1,*range(10))]
    cases += [dict(name=ROOTS[0],args=[handle,OUT],label=f'absent-or-invalid-{handle:x}') for handle in(11,12,0xffffffff,0x80000000,0x7fffffff,*range(1,11))]
    cases += [dict(name=ROOTS[1],args=[],initial=value,label=f'close-empty-{value:x}')for value in(0,0x55,0xff)]
    cases += [dict(name='native_audio_DriverSetVolume',args=[value],label=f'volume-{value:x}')for value in(0,1,49,50,99,100,101,0xffffffff,0x80000000,0x7fffffff)]
    (out/'inputs.json').write_text(json.dumps(cases,indent=2)+'\n')
    try:
        peers=set();pids=set()
        for i,(image,module,n) in enumerate(zip(images,modules,ns)):
            g=D.OracleGuest(image,out,('original','linked','moved')[i],qemu_args=(*REQUIRED_GUEST_QEMU_ARGS,'-d','int','-D',str(out/f'IRQ-{i}.log')));guests.append(g);g.remote.sock.settimeout(60)
            body=image.read_bytes()[64:];assert g.remote.read(0x2000000,len(body))==body
            peer=g.remote.sock.getpeername();assert peer not in peers and g.process.pid not in pids;peers.add(peer);pids.add(g.process.pid)
            assert g.process.args.count('-kernel')==1 and Path(g.process.args[g.process.args.index('-kernel')+1]).resolve()==image.resolve()
            if module:
                assert int(module['address'],0)==(0x2396000 if i==1 else 0x2397000)
                assert digest(image.read_bytes())==json.loads(image.with_suffix('.json').read_text())['output_sha256']
                start=int(module['address'],0)-0x2000000;assert digest(body[start:start+module['bytes']])==module['sha256']
            else:assert digest(image.read_bytes())==spec['source_sha256']
            ownership.append(dict(role=i,PID=g.process.pid,kernel=str(image),kernel_sha256=digest(image.read_bytes()),QEMU_sha256=digest(D.config.QEMU.read_bytes()),RSP_peer=list(peer),module_address=module['address']if module else None,complete_initial_loaded_image_equal=True,ROM_or_module_rewritten=False))
            watch=NaturalRemote(g.remote);watch.failure=out/f'old-entry-{i}.json';g.remote=watch;watches.append(watch)
            if i:watch.guards({int(f['start'],0)for f in spec['functions']})
            for pc in(0x200947a,0x20046f0,0x2009d00,0x14,0x74,0x1584):watch.negative.add(pc);watch.add(pc)
            for name in(*ROOTS,'native_audio_DriverSetVolume','native_audio_QueueRegister'):
                watch.positive[n[name]]=name;watch.add(n[name])
            g.void_entries={n[f['name']]for f in spec['functions']if f['return']=='void'}|{application['audio_application_set_volume']}
            observers.append(install(g,out/'timeout-state',str(i),implementation=i))
            fields=typed_fields(spec);expected=source_image(spec,n,fields);assert watch.read(ROM,SIZE)==expected
            _,events=g.run(n['native_runtime_initialize_data'],[]);assert not events and watch.read(RAM,SIZE)==expected;canonicalize(watch.read(RAM,SIZE),n,fields)
            assert int.from_bytes(watch.read(0x200020c,4),'little')==0x2000234
            for at,name in SLOTS:assert int.from_bytes(watch.read(at,4),'little')==n[name]
            watch.write(CODE,raw)
            result,events=g.run(application['audio_application_table'],[]);assert result==0x2000234 and not events
            values=[]
            for serial,case in enumerate(cases):
                prepare(g,n,case)
                if case['name']=='native_audio_DriverSetVolume':watch.write(0x2319a50,W(0,0));watch.write(0x2319a58,bytes(128))
                entry={'native_audio_GetStatus':'audio_application_status','native_audio_CloseAll':'audio_application_close_all','native_audio_DriverSetVolume':'audio_application_set_volume'}[case['name']]
                before=collections.Counter(v['function']for v in watch.real_entries)
                result,events=g.run(application[entry],case['args']);assert not events
                after=collections.Counter(v['function']for v in watch.real_entries);assert after[case['name']]>before[case['name']]
                values.append(dict(result=result,status=watch.read(OUT,24).hex(),state=watch.read(0x2319a34,0x40).hex(),ports=[watch.read(a,b).hex()for a,b in PORTS],streams=watch.read(0x231962c,640).hex(),queue=watch.read(0x2319a50,136).hex()if case['name']=='native_audio_DriverSetVolume'else None))
                (out/f'implementation-{i}.json').write_text(json.dumps(values,indent=2)+'\n')
                print('AUDIO_API',i,serial+1,case['label'],'EXECUTED',flush=True)
            all_values.append(values)
            original_extent=images[0].stat().st_size-64;assert watch.read(0x2000000,original_extent)==body[:original_extent]
            if module:assert digest(watch.read(int(module['address'],0),module['bytes']))==module['sha256']
            for at,name in SLOTS:assert int.from_bytes(watch.read(at,4),'little')==n[name]
            (out/f'entries-{i}.json').write_text(json.dumps(watch.real_entries,indent=2)+'\n')
        if all_values[0]!=all_values[1]or all_values[0]!=all_values[2]:
            serial=next(k for k,row in enumerate(zip(*all_values))if row[1:]!=row[:1]*2)
            (out/'first-difference.json').write_text(json.dumps(dict(serial=serial,input=cases[serial],outputs=[v[serial]for v in all_values]),indent=2)+'\n');raise AssertionError('actual SDK Audio API consumer differs')
        (out/'ownership.json').write_text(json.dumps(ownership,indent=2)+'\n')
        report=dict(result='PASS_SCOPED_GENUINE_SDK_AUDIO_API_THREE_FULL_IMAGES',case_count=len(cases),API_root='0x200020c',table='0x2000234',SDK_macro_consumers=True,implementation_symbol_bindings=False,actual_C_provider_entries_observed=True,entire_moved_image_relinked=True,ROM_API_data_written_by_test=False,active_codec_AudioTask_and_USB_host_session_verified=False,whole_system_C_complete=False)
        (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
    finally:
        # Disposal is always by the exact Popen owned by this invocation.
        for observer in reversed(observers):observer.close()
        finish_cleanup(cleanup_resources(guests=guests),sys.exc_info()[1])
    assert all((out/f'IRQ-{i}.log').read_bytes()==b''for i in range(3))
    (out/'IRQ-LOGS.json').write_text(json.dumps(dict(result='PASS_ZERO_IRQ_AFTER_OWNED_PROCESS_CLEANUP'),indent=2)+'\n')
if __name__=='__main__':main()
