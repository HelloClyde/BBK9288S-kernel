"""Audit ordinary adapter machine extents/frames independently of entry counts."""
from legacy_sources import flat_sources
from pathlib import Path
import argparse,gzip,hashlib,json,subprocess
from link_c_module import ROOT,config
from native_flow import Image
from audit_c_stack import own_frame
from typed_api_adapters import ordinary_C_support,validated_API_adapter_slots,validate_API_adapter_C_types
from typed_C_support import ordinary_C_support_targets,validate_ordinary_C_support_C_types,FORMAT
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def audit_helper_transfers(memory,entry,end,targets):
    transfers=[];at=entry
    while at<end:
        instruction=memory.decode(at)
        assert instruction.relative or instruction.text.split()[0].removesuffix('.d')not in ('call','jp'),'ordinary C helper has an unproved indirect transfer'
        if instruction.relative and not entry<=instruction.target<end:
            assert instruction.target in targets,'ordinary C helper transfers to a different implementation'
            assert instruction.text.split()[0].removesuffix('.d')in ('call','jp'),'ordinary helper has an external conditional edge'
            transfers.append({'address':hex(at),'instruction':instruction.text,'target':hex(instruction.target)})
        at=instruction.end
    assert at==end and transfers,'adapter does not naturally enter its role-specific recovered implementation'
    return transfers

def audit(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    FW=ROOT/'firmware-rebuild';B=FW/'build/system-linked'
    profile=FW/'profiles/system-c-recovery-9288s.json';spec=json.loads(profile.read_text(encoding='utf8'))
    api=json.loads((FW/'profiles/subsystems-9288s.json').read_text(encoding='utf8'))
    selections=validated_API_adapter_slots(config.SOURCE.read_bytes()[64:],0x2000000,spec,api)
    types=validate_API_adapter_C_types(spec,selections,flat_sources(FW/'src'),out/'C-types')
    metadata=json.loads((B/'C/C-probe.json').read_text(encoding='utf8'));raw=(B/'C/C-probe.bin').read_bytes()
    assert sha(B/'C/C-probe.bin')==metadata['sha256']
    with gzip.open(B/'native/opcode-map.json.gz','rt',encoding='utf8')as stream:opcodes=json.load(stream)['entries']
    base=int(metadata['address'],16);memory=Image(raw,base,base,base+len(raw),opcodes)
    text=subprocess.check_output([str(config.TOOLCHAIN/'llvm-readelf.exe'),'--symbols','--wide',str(B/'C/C-probe.elf')],text=True)
    symbols={}
    for line in text.splitlines():
        f=line.split()
        if len(f)==8 and f[0].rstrip(':').isdigit():symbols[f[7]]={'address':int(f[1],16),'size':int(f[2]),'type':f[3],'binding':f[4],'section':f[6]}
    stack=json.loads((FW/'build/c-stack-audit/C-own-stack-audit.json').read_text(encoding='utf8'))
    assert stack['profile_sha256']==sha(profile)and stack['stack_report_objects_identical_to_linked_objects']
    helpers=[]
    for name,selection in ordinary_C_support(spec).items():
        symbol=symbols[name];entry=symbol['address'];end=entry+symbol['size']
        assert symbol['type']=='FUNC'and symbol['binding']=='GLOBAL'and symbol['section']!='UND'
        assert symbol['size']>2 and base<=entry<end<=base+len(raw)
        assert entry==int(metadata['C_support'][name],16)
        permitted=ordinary_C_support_targets(spec)[name]
        targets={int(metadata['symbols'][n],16)for n in permitted}
        transfers=audit_helper_transfers(memory,entry,end,targets)
        if selection==FORMAT:
            assert len(transfers)==1 and transfers[0]['instruction'].split()[0].removesuffix('.d')=='call'
        compiler=stack['other_compiler_entries'][name]
        assert compiler['compiler_kind']=='static'
        helpers.append({'name':name,'ordinary_C_helper_not_original_entry':True,'source':selection['source'],
          'address':hex(entry),'actual_ELF_FUNC_bytes':symbol['size'],'original_ROM_owner':selection['owner'],'actual_allowed_C_implementations':sorted(permitted),'actual_role_specific_transfers':transfers,
          **compiler,**own_frame(memory,entry,end)})
    support_types=[]
    if FORMAT['name']in ordinary_C_support(spec):
        from c_type_introspection import parse_one
        cache=out/'actual-format-C-types';cache.mkdir(exist_ok=True)
        parsed=parse_one(flat_sources(FW/'src')/FORMAT['source'],cache,False)
        definitions={d['name']:d for d in parsed['declarations']if d['definition']}
        support_types=validate_ordinary_C_support_C_types(spec,definitions,[parsed])
    r={'result':'PASS' ,'kernel_sha256':sha(B/'kernel-system-C.bin'),'module_sha256':metadata['sha256'],
       'original_entries_unchanged':len(spec['functions']),'ordinary_C_helpers_audited':len(helpers),
       'actual_C_types':types,'exact_shared_core_C_types':support_types,'helpers':helpers,'complete_system_stack_bound_proven':False,
       'machine_frame_excludes_primary_call_chain_and_IRQ_frames':True}
    (out/'validation.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf8');return r
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=ROOT/'firmware-rebuild/build/API-adapter-audit');a=p.parse_args()
    print(json.dumps(audit(a.out),indent=2))
