"""Targeted basic-control/USB validation of the actual full candidate image."""
import source_tree
from pathlib import Path
import argparse,collections,copy,gzip,hashlib,importlib,json,time
from test_c_recovery import ROOT,config
from test_system_c import OracleGuest,validate_candidate
from oracle_provider_aliases import expand_provider_aliases

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def normalize(spec):
    value=copy.deepcopy(spec)
    for f in value['functions']:f['source']=Path(f['source']).name
    for f in value.get('cpu_support',[]):f['source']=Path(f['source']).name
    return value

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kernel',type=Path,default=ROOT/'firmware-rebuild/build/system-linked/kernel-system-C.bin')
    parser.add_argument('--moved',type=Path,required=True)
    parser.add_argument('--equivalent-profile',type=Path,required=True)
    parser.add_argument('--groups',nargs='+',choices=['basic','usb'],default=['basic','usb'])
    parser.add_argument('--out',type=Path,required=True);args=parser.parse_args()
    out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    profile=ROOT/'firmware-rebuild/profiles/system-c-recovery-9288s.json';spec=read(profile)
    stage=read(args.equivalent_profile)
    assert normalize(stage)==normalize(spec),'RAM module must differ only in source file locations'
    for f in stage['functions']:
        assert sha(Path(f['source']))==sha(source_tree.sources(ROOT/'firmware-rebuild/src').file(Path(f['source']).name))
    initial={'kernel':sha(args.kernel),'profile':sha(profile),
        'sources':{n:sha(source_tree.sources(ROOT/'firmware-rebuild/src').file(n))for n in {f['source']for f in spec['functions']}},
        'headers':{p.name:sha(p)for p in sorted((ROOT/'firmware-rebuild/src').rglob('*.h'))},
        'data_sources':{'native_runtime_table.c':sha(source_tree.sources(ROOT/'firmware-rebuild/src').file('native_runtime_table.c'))}}
    metadata=validate_candidate(args.kernel,spec,initial)
    moved=read(args.moved/'C-probe.json');assert sha(args.moved/'C-probe.bin')==moved['sha256']
    assert moved['profile_sha256']==sha(args.equivalent_profile)
    look=[{f['name']:int(f['start'],16)for f in spec['functions']},
        {n:int(v,16)for n,v in metadata['symbols'].items()},
        {n:int(v,16)for n,v in moved['symbols'].items()}]
    look=[expand_provider_aliases(spec,values)for values in look]
    registry={'basic':'test_gui_basic_controls','usb':'test_runtime_usb_transport'}
    groups={};started=time.perf_counter()
    for group in args.groups:
        module=importlib.import_module(registry[group]);folder=out/group;folder.mkdir(exist_ok=True)
        guests=[];counts=collections.Counter();case_total=0;observations=[]
        try:
            guests=[OracleGuest(config.SOURCE,folder,'original'),OracleGuest(args.kernel,folder,'candidate'),OracleGuest(config.SOURCE,folder,'moved')]
            guests[2].remote.write(int(moved['address'],16),(args.moved/'C-probe.bin').read_bytes())
            for index,g in enumerate(guests):
                g.void_entries={look[index][f['name']]for f in spec['functions']if f['return']=='void'}
                g.desktop_entry=look[index]['native_gui_desktop_proc']
                if index:
                    for at in set(look[0].values()):assert g.remote.command(f'Z0,{at:x},2')=='OK'
            for name in ('exercise',*module.EXTRA_EXERCISES):
                destination=folder/name;destination.mkdir(exist_ok=True)
                result=getattr(module,name)(guests,look,destination);expected=module.EXPECTED_COUNTS[name]
                assert result['case_count']==len(result['cases'])==expected['cases']
                assert result['function_calls']==sum(result['per_function'].values())==expected['function_calls']
                assert len(result.get('intentional_differences',[]))==expected.get('intentional_differences',0)
                with gzip.open(destination/'cases.json.gz','wt',encoding='utf-8')as stream:json.dump(result['cases'],stream)
                (destination/'validation.json').write_text(json.dumps({k:v for k,v in result.items()if k not in ['cases','per_function']},indent=2)+'\n',encoding='utf-8')
                counts.update(result['per_function']);case_total+=len(result['cases']);observations.extend(result.get('intentional_differences',[]))
                print(group,name,len(result['cases']),result['function_calls'],'PASS',flush=True)
            assert set(module.FAMILY_FUNCTIONS)<=counts.keys()and counts.keys()<=look[0].keys()
            groups[group]={'case_records':case_total,'normal_subject_calls':sum(counts.values()),'per_function':dict(counts),
                'input_domain_observations':len(observations),'old_C_entries_guarded':len(set(look[0].values()))}
        finally:
            for g in guests:g.close()
    assert sha(args.kernel)==initial['kernel']and sha(profile)==initial['profile']
    result={'result':'PASS_TARGETED_CANDIDATE_CONTROL_AND_USB_FAMILIES','kernel_sha256':initial['kernel'],
        'profile_sha256':initial['profile'],'moved_module_sha256':moved['sha256'],
        'moved_profile_equivalence':'all fields identical after source-location normalization; each C source byte-identical',
        'groups':groups,'elapsed_seconds':time.perf_counter()-started,'scope':'targeted original/full-candidate/independent-RAM-module; not whole-system acceptance',
        'NAND_opened':False,'physical_device':False}
    (out/'validation.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items()if k!='groups'},indent=2))

if __name__=='__main__':main()
