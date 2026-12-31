"""Separate compiler-expression proof and bounded zero-normalizer observation.

The augmented expression modules are test artifacts, never firmware providers.
Report the internal-state diagnostic and the complete entry-to-return test separately.
"""
import source_tree
from pathlib import Path
import argparse,gzip,hashlib,json
from test_c_recovery import ROOT,config
from test_system_c import OracleGuest,validate_candidate
from link_c_module import build as link_C
from build_integer_builtin_probes import prepare_modules
from test_integer_builtin_expressions import exercise as expression_cases
from observe_runtime_soft_zero import observe,complete_zero

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kernel',type=Path,default=ROOT/'firmware-rebuild/build/system-linked/kernel-system-C.bin')
    parser.add_argument('--out',type=Path,default=ROOT/'firmware-rebuild/build/arithmetic-support-validation')
    args=parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    profile=ROOT/'firmware-rebuild/profiles/system-c-recovery-9288s.json'
    spec=json.loads(profile.read_text(encoding='utf-8'))
    def inputs():
        return {'kernel':sha(args.kernel),'profile':sha(profile),
            'sources':{n:sha(source_tree.sources(ROOT/'firmware-rebuild/src').file(n))for n in sorted({f['source']for f in spec['functions']})},
            'headers':{p.name:sha(p)for p in sorted((ROOT/'firmware-rebuild/src').rglob('*.h'))},
            'data_sources':{'native_runtime_table.c':sha(source_tree.sources(ROOT/'firmware-rebuild/src').file('native_runtime_table.c'))}if spec.get('runtime_table')else{}}
    initial=inputs();metadata=validate_candidate(args.kernel,spec,initial)
    linked=args.kernel.parent/'C'
    moved=link_C(out/'moved',profile=profile)
    with gzip.open(ROOT/'firmware-rebuild/build/baseline/opcode-map.json.gz','rt',encoding='utf-8')as stream:
        opcodes=json.load(stream)['entries']
    augmented=prepare_modules([{'label':'linked','directory':linked},{'label':'moved','directory':out/'moved'}],
        profile,out/'compiler-probes',opcodes)
    guests=[]
    try:
        guests=[OracleGuest(config.SOURCE,out,'expressions-'+row['label'])for row in augmented['modules']]
        for guest,row in zip(guests,augmented['modules']):guest.remote.write(row['base'],Path(row['binary']).read_bytes())
        expressions=expression_cases(guests,[row['lookup']for row in augmented['modules']],out/'expressions')
        assert expressions['case_count']==678 and expressions['scope']['not_full_image_acceptance']
        with gzip.open(out/'compiler-expression-cases.json.gz','wt',encoding='utf-8')as stream:json.dump(expressions['cases'],stream)
    finally:
        for guest in guests:guest.close()
    guests=[]
    lookup=[{f['name']:int(f['start'],16)for f in spec['functions']},
        {name:int(value,16)for name,value in metadata['symbols'].items()},
        {name:int(value,16)for name,value in moved['symbols'].items()}]
    try:
        guests=[OracleGuest(config.SOURCE,out,'zero-original'),OracleGuest(args.kernel,out,'zero-linked'),
            OracleGuest(config.SOURCE,out,'zero-moved')]
        guests[2].remote.write(int(moved['address'],16),(out/'moved/C-probe.bin').read_bytes())
        zero=observe(guests,lookup,out/'zero-observation')
        natural=complete_zero(guests,lookup)
    finally:
        for guest in guests:guest.close()
    assert inputs()==initial,'arithmetic verification inputs changed'
    result={'result':'PASS_SCOPED_ARITHMETIC_SUPPORT','kernel_sha256':initial['kernel'],'source_inputs':initial,
        'compiler_expression_cases':678,'compiler_expression_modules_are_augmented_not_firmware':True,
        'compiler_expression_scope':expressions['scope'],'normalizer_zero_observation':zero,
        'normalizer_zero_natural_return':natural,'normalizer_zero_ordinary_completed_equality_cases':1,
        'ordinary_firmware_case_count_increase':1,
        'NAND_opened':False,'physical_device':False}
    (out/'arithmetic-support-validation.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items()if k not in('source_inputs','normalizer_zero_observation')},indent=2))

if __name__=='__main__':main()
