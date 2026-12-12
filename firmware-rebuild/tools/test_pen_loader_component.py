"""Actual PEN C loader/FAT/heap/parser, only physical block return is fixture."""
from pathlib import Path
import os,sys,json,hashlib,struct,collections,gzip
S=Path(os.environ.get('BBK_MSGBOX_TEST_SOURCE')or Path(__file__).resolve().parents[2]);F=S/'firmware-rebuild';R=S;A=Path(os.environ.get('BBK_MSGBOX_PROOF_ROOT')or F/'build/ime-proof');A.mkdir(parents=True,exist_ok=True);os.environ['BBK_MSGBOX_TEST_SOURCE']=str(S);
import messagebox_integration_harness as D
from messagebox_integration_harness import W,U
from gui_lifecycle_cases import initialize
from pen_fs_component import *
MODEL=Path(os.environ['BBK9288S_IME_PEN_INPUT']);EXPECTED='0353efe4d6bd12a875ef71f5fb69c8600b1ef94c578b37790d6cd028dd209402'
BUILD=sys.argv[sys.argv.index('--build')+1]if'--build'in sys.argv else'Ime-GUI-WIP-v2'
def exercise(gs,ns,out,spec):
    model=MODEL.read_bytes();assert hashlib.sha256(model).hexdigest()==EXPECTED
    primary=json.loads((F/'build'/BUILD/'C/C-probe.json').read_text());moved=json.loads((out/'moved/C-probe.json').read_text());values=[];counts=[]
    for at in(BLOCK_READ,BLOCK_WRITE):assert all(not int(f['start'],0)<=at<int(f['end'],0)for f in spec['functions'])
    subjects=['native_pen_LoadFile','native_pen_UnloadFile','native_pen_ReleaseContext','native_gui_ime_LoadDefaultPen','native_pen_ParseModel','native_pen_SetModelQuality','native_pen_SetWord5fc0','native_pen_ContextSetWord1648']
    for i,g in enumerate(gs):
        g.initialized_data_module=(None,primary,moved)[i];n=ns[i];initialize(g,n,spec,i)
        original=g.remote;r=ComponentRemote(original);g.remote=r;r.failure=out/('old-entry-'+str(i)+'.json')
        for name in subjects+['native_fs_fopen','native_fs_fread','native_fs_fseek','native_fs_ftell','native_fs_fclose','native_fs_dma_copy']:
            if name in n:r.positive[n[name]]=name;r.add(n[name])
        for name,word in spec['imports'].items():
            at=int(word,0)
            if 0x2000e54<=at<0x2099016 and at not in(BLOCK_READ,BLOCK_WRITE)and at not in r.positive:r.positive[at]='native-import:'+name;r.add(at)
        r.negative={0x14,0x74,0x1584}|({int(f['start'],0)for f in spec['functions']}if i else set());rows=[]
        for at in(0x14,0x74,0x1584):r.add(at)
        def shot():
            pointer=U(r,0x23067c4);length=len(model)if pointer else 0
            loaded=r.read(pointer,length)if pointer else b''
            if pointer:assert loaded==model,'actual fopen/fread result differs from immutable PEN input'
            return{'ready':U(r,0x2305f70),'buffer_pointer':pointer,'loaded_bytes':length,'loaded_sha256':hashlib.sha256(loaded).hexdigest(),
              'context2048_sha256':hashlib.sha256(r.read(0x2305fc4,2048)).hexdigest(),'heap20':r.read(0x231a790,20).hex(),
              'FS_globals':r.read(GLOBALS,GLOBALS_SIZE).hex(),'disk_digest':disk_digest(r.medium.model['disk']),
              'block_events':r.medium.events.copy(),'PEN_status':U(r,0x2380730)}
        def run(name,args=(),label=''):
            value,events=g.run(n[name],[x&0xffffffff for x in args]);assert not events
            rows.append({'function':name,'label':label,'return':value,'state':shot()});(out/('partial-'+str(i)+'.json')).write_text(json.dumps(rows,indent=2)+'\n');print('PEN LOADER COMPONENT',i,len(rows),label,flush=True);return value
        try:
            volume=disk_image(model);mount(g,n,volume);g.run(n['native_gui_InitIme'],[])
            assert run('native_gui_ime_LoadDefaultPen',label='real ROM path actual FOpen/FSeek/FRead/Parse')==0
            assert U(r,0x2305f70)==1;pointer=U(r,0x23067c4);assert pointer
            assert run('native_pen_LoadFile',[0x21cd704],label='actual ready guard does not reopen')==0xffffffff
            assert run('native_pen_ReleaseContext',[0x2305fc4],label='actual documented native two-instruction no-op contract')==0
            for value in(512,1,0xffff):run('native_pen_SetWord5fc0',[value],label='actual ready context mask '+str(value))
            for quality in(0,1,5,10,999):run('native_pen_SetModelQuality',[quality,0x2305fc4],label='model quality '+str(quality))
            run('native_pen_UnloadFile',label='real context release and heap free');assert not U(r,0x2305f70)and not U(r,0x23067c4)
            assert run('native_gui_ime_LoadDefaultPen',label='actual reload with same immutable file')==0
            run('native_pen_UnloadFile',label='final real model free')
            counter=dict(collections.Counter(x['function']for x in r.real_entries));assert not{k:v for k,v in counter.items()if k.startswith('native-import:')},counter
            assert all(counter.get(x,0)>0 for x in subjects)
            values.append(rows);counts.append(counter)
            (out/('implementation-'+str(i)+'.json')).write_text(json.dumps(rows,indent=2)+'\n')
            with gzip.open(out/('entry-trace-'+str(i)+'.json.gz'),'wt')as f:json.dump(r.real_entries,f)
        finally:
            for at in tuple(r.owned):
                try:r.unown(at)
                except BaseException:break
            g.remote=original
    for step,xs in enumerate(zip(*values)):
        if not xs[0]==xs[1]==xs[2]:(out/'first-difference.json').write_text(json.dumps({'step':step,'rows':xs},indent=2)+'\n');raise AssertionError(('PEN loader component differs',step))
    assert MODEL.read_bytes()==model
    report={'result':'PASS_PEN_LOADER_FS_PARSER_COMPONENT_ONLY','three_way_steps':len(values[0]),'per_implementation_entries':counts,
      'model_payload_not_archived':True,'physical_block_RETURN_and_RET_are_explicit_fixture':True,'physical_block_entries':[hex(BLOCK_READ),hex(BLOCK_WRITE)],
      'selected_C_provider_return_or_body_substituted':False,'cross_implementation_factory_output_copy':False,'NAND_MMIO_driver_validated':False,'whole_IME_or_system_complete':False}
    (out/'PEN-loader-component-validation.json').write_text(json.dumps(report,indent=2)+'\n');return values[0]
D.A=A;D.exercise=exercise
if __name__=='__main__':D.main()
