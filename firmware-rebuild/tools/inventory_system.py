"""Evidence-based whole-kernel recovery ledger, not a decompilation percentage.

Seed reset/vector/builtin/API entries, follow known calls/candidate callbacks,
and keep linear-scan-only call targets explicitly unverified. Native function
boundaries and unknown data/code are never declared recovered by counting.
"""
from pathlib import Path
import argparse,collections,gzip,json,struct,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
import config
from c33_assembly import sha
from native_flow import Image

def build(out):
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
    base_spec=json.loads((ROOT/'firmware-rebuild/profiles/9288s-20060802.json').read_text(encoding='utf-8'))
    spec=json.loads((ROOT/'firmware-rebuild/profiles/subsystems-9288s.json').read_text(encoding='utf-8'))
    c_path=ROOT/'firmware-rebuild/profiles/system-c-recovery-9288s.json';c_spec=json.loads(c_path.read_text())
    if sha(config.SOURCE)!=spec['source_sha256']:raise ValueError('different original kernel')
    image=config.SOURCE.read_bytes();base=int(base_spec['base'],16);body=image[64:]
    with gzip.open(ROOT/'firmware-rebuild/build/subsystems/opcode-map.json.gz','rt',encoding='utf-8')as f:op=json.load(f)['entries']
    memory=Image(body,base,int(base_spec['candidate_instruction_start'],16),int(base_spec['candidate_instruction_end'],16),op)
    memory.code_end=int(spec['executable_end'],16)
    evidence=collections.defaultdict(list);names=collections.defaultdict(set);owners=collections.defaultdict(set)
    def seed(at,kind,detail,name=None,owner=None):
        if memory.inside(at):
            evidence[at].append({'kind':kind,'detail':detail})
            if name:names[at].add(name)
            if owner:owners[at].add(owner)
    for module,data in spec['modules'].items():
        for name,at in data['roots'].items():seed(int(at,16),'catalog_root',module,name,module)
    for record in base_spec['registry']['records']:
        seed(int(record['entry'],16),'builtin_registry',record['caption'],record['symbol'],'builtin_apps')
    seed(struct.unpack_from('<I',body)[0],'reset_vector','first KNL body word','native_reset','boot_hardware')
    for off in range(4,0x200,4):
        seed(struct.unpack_from('<I',body,off)[0],'vector_candidate',hex(base+off),owner='boot_hardware')
    for name,value in c_spec.get('imports',{}).items():seed(int(value,16),'C_native_import',name,name)
    for f in c_spec['functions']:seed(int(f['start'],16),'C_recovery_entry',f['name'],f['name'])
    pending=sorted(evidence,reverse=True);procedures={};instruction_owners=collections.defaultdict(set);switch_ranges=[]
    while pending:
        at=pending.pop()
        if at in procedures or any(a<=at<b for a,b in switch_ranges):continue
        p=memory.trace(at);procedures[at]=p
        switch_ranges.extend((t['address'],t['address']+t['count']*4)for t in p['switch_tables'])
        for target,sites in p['calls'].items():
            if memory.inside(target):
                evidence[target].append({'kind':'traced_call','from':hex(at),'sites':sites})
                if target not in procedures:pending.append(target)
        for target,sites in p['callback_candidates'].items():
            if memory.inside(target):
                evidence[target].append({'kind':'stored_code_pointer_candidate','from':hex(at),'sites':sites})
                if target not in procedures:pending.append(target)
    c_entries={int(f['start'],16):f for f in c_spec['functions']}
    receipt_path=ROOT/'firmware-rebuild/build/system-c-validation/system-C-differential-validation.json'
    receipt=json.loads(receipt_path.read_text())if receipt_path.exists()else{}
    accepted=receipt.get('result')=='PASS'and receipt.get('profile_sha256')==sha(c_path)
    accepted=accepted and receipt.get('C_sources_sha256')=={n:sha(ROOT/'firmware-rebuild/src'/n)for n in sorted({f['source']for f in c_spec['functions']})}
    accepted=accepted and receipt.get('C_headers_sha256')=={p.name:sha(p)for p in sorted((ROOT/'firmware-rebuild/src').glob('*.h'))}
    accepted=accepted and receipt.get('C_data_sources_sha256',{})==({'native_runtime_table.c':sha(ROOT/'firmware-rebuild/src/native_runtime_table.c')}if c_spec.get('runtime_table')else{})
    build_path=ROOT/'firmware-rebuild/build/system-linked/system-C-build-validation.json'
    build_receipt=json.loads(build_path.read_text())if build_path.exists()else{}
    accepted=accepted and receipt.get('C_kernel_sha256')==build_receipt.get('output_sha256')
    covered=receipt.get('per_function',{})if accepted else{}
    rows=[];all_words=set();unresolved=collections.Counter();external=collections.defaultdict(list)
    for at,p in sorted(procedures.items()):
        low_level=[]
        for ins in p['instructions'].values():
            all_words.update(range(ins.address,ins.end,2));instruction_owners[ins.address].add(at)
            if ins.base in ('reti','halt','slp','sleep')or'%psr'in ins.text:
                low_level.append({'address':hex(ins.address),'instruction':ins.text})
        for edge in p['unresolved']:unresolved[edge['kind']]+=1
        for target,sites in p['calls'].items():
            if not memory.inside(target):external[target].extend(sites)
        for edge in p['external_transfers']:
            if 'target'in edge:external[int(edge['target'],16)].append(edge)
        c=c_entries.get(at);state='native_assembly_analysis'
        if c:state='C_differentially_verified'if covered.get(c['name'],0)>0 else'C_implemented_pending_validation'
        rows.append({'entry':hex(at),'names':sorted(names[at]),'root_owners':sorted(owners[at]),'state':state,
            'C_source':c['source']if c else None,'CPU_boundary':c.get('cpu_boundary')if c else None,'evidence':evidence[at],
            'instruction_starts':len(p['instructions']),'observed_max_end':hex(max(i.end for i in p['instructions'].values())),
            'extent_is_a_proven_function_boundary':False,'calls':{hex(a):s for a,s in p['calls'].items()},
            'unresolved':p['unresolved'],'special_machine_operations':low_level,
            'data_references_observed':[hex(a)for a in p['memory']],
            'callback_candidates':{hex(a):s for a,s in p['callback_candidates'].items()}})
    weak=collections.defaultdict(list);address=memory.start
    while address<memory.code_end:
        try:ins=memory.decode(address)
        except ValueError:address+=2;continue
        if ins.relative and ins.base=='call'and memory.inside(ins.target)and ins.target not in procedures:
            weak[ins.target].append(hex(ins.address))
        address=ins.end
    with gzip.open(out/'functions.json.gz','wt',encoding='utf-8')as f:json.dump(rows,f,ensure_ascii=False)
    (out/'unverified-linear-call-targets.json').write_text(json.dumps({hex(a):s for a,s in sorted(weak.items())},indent=2)+'\n',encoding='utf-8',newline='\n')
    (out/'external-calls.json').write_text(json.dumps({hex(a):s for a,s in sorted(external.items())},indent=2)+'\n',encoding='utf-8',newline='\n')
    total_words=(memory.code_end-memory.start)//2
    report={'original_sha256':sha(config.SOURCE),'C_profile_sha256':sha(c_path),'known_entry_candidates':len(rows),
        'linear_scan_only_candidates_unverified':len(weak),'unique_instruction_bytes_traced':2*len(all_words),
        'candidate_code_bytes_not_traced':2*(total_words-len(all_words)),
        'C_functions_implemented':len(c_entries),'C_functions_differentially_verified':sum(r['state']=='C_differentially_verified'for r in rows),
        'C_entries_with_required_CPU_assembly_boundary':{f['name']:f['cpu_boundary']for f in c_entries.values()if f.get('cpu_boundary')},
        'CPU_support':c_spec.get('cpu_support',[]),
        'unresolved_edge_observations_by_kind':dict(unresolved),'external_target_addresses':len(external),
        'total_native_function_count':None,'C_recovery_percentage':None,'whole_system_C_recovery_complete':False,
        'scope':'pinned original kernel, builtins, reset/vectors, GUI/FS/ROS/USB and transitive calls; external BDA programs excluded',
        'limits':'candidate entries may share tails; callback inference and linear code/data separation remain incomplete; no recovery percentage claimed'}
    (out/'system-recovery-status.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    return report
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,default=ROOT/'firmware-rebuild/build/system-inventory');a=p.parse_args()
    print(json.dumps(build(a.out),indent=2))
if __name__=='__main__':main()
