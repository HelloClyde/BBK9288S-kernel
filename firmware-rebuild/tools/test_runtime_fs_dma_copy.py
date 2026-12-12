"""Caller-owned original/linked/moved private copy helper, actual QEMU DMA.

RAM contents and stopped controller state are input fixtures. No return,
post-call buffer, CPU PC or DMA completion/result is backfilled by the host.
Each family owns fresh guests and disposes their irreversible MMIO state.
"""
from contextlib import ExitStack
from pathlib import Path
import collections,gzip,hashlib,json,struct
from test_c_recovery import STACK,STOP
from test_system_c import RET
from gui_combo_edit_scope import _Guest,_Remote
from test_runtime_bitmap_expand import Entries
from oracle_module_ownership import _require,validate_live_module_pair
from oracle_provider_aliases import original_provider_symbols,selected_C_provider_symbols,expand_provider_aliases
from link_c_module import validate_provider_imports

SUBJECT='native_fs_dma_copy'
FAMILY_FUNCTIONS=(SUBJECT,)
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
VOID_CONTRACTS=()
EXTRA_EXERCISES=()
SIZES=(0,1,2,3,4,5,7,8,15,31,63,127,255,508,509,510,511,512,513,514,515,516,1023,1024,1025,2048)
SELF_SIZES=(0,1,3,4,511,512,513,1024)
CASE_COUNT=16*len(SIZES)+4*len(SELF_SIZES)
EXPECTED_COUNTS={'exercise':{'cases':CASE_COUNT,'function_calls':CASE_COUNT}}
REQUIRED_FRESH_HARDWARE_GUESTS=True
DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True
GUEST_INPUT_CONTEXT='fs_dma_copy_inputs'
LABEL='FS_DMA_copy'
BASE=0x2740000;SIZE=0x6000;SRC=BASE+0x100;DST=BASE+0x3100
RAM=((BASE,SIZE),(STACK-4096,4608),(RET,2))
MMIO=0x48240

def run_copy(guest,entry,args,initial_IE):
    """Ordinary C33 call with an explicit initial IE input, no result fixture.

    CCR is caller-clobbered by ordinary C. The interrupt-enable bit must be
    restored across the actual PSR/MMIO path, for both initial IE states.
    """
    r=guest.remote;before=[0x13579bdf^i*0x01010101 for i in range(21)]
    before[6:10]=[*args,0];before[15]=0;before[16]=entry
    before[17]=initial_IE;before[18]=STACK
    r.write(STACK,struct.pack('<I',STOP));r.write(RET,bytes.fromhex('4006'));r.setregs(before)
    response=r.command('c');assert response.startswith(('T05','S05')),response
    after=r.regs();assert after[16]==STOP,'unexpected call stop'
    assert after[:4]==before[:4]and after[15]==0 and after[18]==STACK+4,'copy callee-save/SP mismatch'
    assert after[17]&0x10==initial_IE,'copy failed to restore actual PSR.IE'
    return after[4],after[17]&0x10

def validate(guests,lookup):
    if len(guests)!=3 or len(lookup)!=3:raise ValueError('private copy requires three owned guests')
    contexts=[getattr(g,GUEST_INPUT_CONTEXT,None)for g in guests]
    spec=None
    for i,(g,c)in enumerate(zip(guests,contexts)):
        if not isinstance(c,dict)or set(c)!={'profile','module','kernel','breakpoints','fresh_hardware_family'}:raise ValueError('precise copy caller context required')
        if c['fresh_hardware_family']!=LABEL or set(c['breakpoints'])!={STOP}:raise ValueError('dedicated copy family/STOP differs')
        if spec is None:spec=c['profile']
        elif c['profile']is not spec:raise ValueError('copy profile identity differs')
        if _require(g,c['module'],lookup[i]).index!=i:raise ValueError('copy guest owner order differs')
        table=original_provider_symbols(spec)if c['module']is None else selected_C_provider_symbols(spec,{**c['module']['symbols'],**c['module'].get('CPU_labels',{}),**c['module'].get('C_support',{})})
        if lookup[i]!=expand_provider_aliases(spec,table):raise ValueError('foreign copy symbol namespace')
        if c['module']:
            base=int(c['module']['address'],0);end=base+c['module']['bytes']
            if any(base<a+n and a<end for a,n in RAM):raise ValueError('copy fixture overlaps module')
        if g.remote.read(MMIO+12,1)[0]&1:raise ValueError('copy DMA controller must be quiescent')
    functions={f['name']:f for f in spec['functions']};f=functions.get(SUBJECT)
    if f is None or (int(f['start'],0),int(f['end'],0),f['source'],f['return'])!=(0x20830b4,0x2083264,'fs_dma_copy.c','unsigned'):raise ValueError('private copy exact range/ABI differs')
    if SUBJECT in spec['imports']:raise ValueError('copy remains a numeric native import')
    validate_provider_imports(spec)
    validate_live_module_pair(guests[1:],[c['module']for c in contexts[1:]],lookup[1:])
    return spec,contexts

def exercise(guests,lookup,out):
    spec,contexts=validate(guests,lookup)
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    saved=[];records=[];traces=[];primary=None
    fixture=bytes((x*37+(x>>5)*13+0x6b)&255 for x in range(SIZE))
    cases=[(SRC+s,DST+d,n,f'align-s{s}-d{d}-n{n}')for s in range(4)for d in range(4)for n in SIZES]
    cases += [(SRC+s,SRC+s,n,f'self-a{s}-n{n}')for s in range(4)for n in SELF_SIZES]
    try:
        with ExitStack()as cleanup,gzip.open(out/'raw-three-way.jsonl.gz','wt',encoding='utf8')as raw:
            adapters=[]
            for i,g in enumerate(guests):
                namespace=dict(vars(g));regs=list(g.remote.regs());memory=[(a,g.remote.read(a,n))for a,n in RAM]
                remote=_Remote(g.remote,contexts[i]['breakpoints']);saved.append((g,remote,namespace,regs,memory))
                trace=Entries(remote,{lookup[i][SUBJECT]:SUBJECT},{lookup[0][f['name']]for f in spec['functions']}if i else set())
                traces.append(trace);cleanup.callback(trace.close)
                adapters.append(_Guest(g,trace))
                # Explicit quiescent controller input, never a copy/completion fixture.
                g.remote.write(MMIO,bytes(16));g.remote.write(0x4029a,b'\0')
            for s,d,n,label in cases:
                values=[]
                expected=bytearray(fixture);expected[d-BASE:d-BASE+n]=fixture[s-BASE:s-BASE+n]
                for i,g in enumerate(adapters):
                    g.remote.write(BASE,fixture)
                    start=len(traces[i].events)
                    initial_IE=0x10 if(n+(s&3)+(d&3))&1 else 0
                    result,final_IE=run_copy(g,lookup[i][SUBJECT],[d,s,n],initial_IE)
                    observed=g.remote.read(BASE,SIZE)
                    assert observed==bytes(expected),(label,i,'guard or payload mismatch')
                    assert len(traces[i].events)==start+1,'subject did not execute exactly once'
                    mmio=g.remote.read(MMIO,16);assert not(mmio[12]&1),'actual DMA did not complete'
                    value={'result':result,'RAM_sha256':hashlib.sha256(observed).hexdigest(),'DMA_registers':mmio.hex(),'DMA_request':g.remote.read(0x4029a,1).hex(),'initial_IE':initial_IE,'final_IE':final_IE}
                    raw.write(json.dumps({'label':label,'implementation':i,'args':[d,s,n],'value':value,'actual_entries':traces[i].events[start:]})+'\n');values.append(value)
                if values[1:]!=values[:1]*2:
                    (out/'first-difference.json').write_text(json.dumps({'label':label,'args':[d,s,n],'values':values},indent=2)+'\n')
                    raise AssertionError(label+' return/MMIO differs')
                records.append({'function':SUBJECT,'label':label,'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
                if len(records)%16==0:print('FS_DMA_COPY_PASS',len(records),label,flush=True)
            counts=[dict(collections.Counter(v['function']for v in t.events))for t in traces]
            assert counts==[{SUBJECT:CASE_COUNT}]*3
            (out/'actual-entry-counts.json').write_text(json.dumps(counts,indent=2)+'\n')
    except BaseException as e:primary=repr(e);raise
    finally:
        errors=[]
        for g,r,namespace,regs,memory in reversed(saved):
            try:
                r.cleanup()
                for a,data in reversed(memory):g.remote.write(a,data)
                g.remote.setregs(regs);assert list(g.remote.regs())==regs
                for a,data in memory:assert g.remote.read(a,len(data))==data
                assert vars(g).keys()==namespace.keys()and all(vars(g)[k]is v for k,v in namespace.items())
            except BaseException as e:errors.append(repr(e))
        (out/'caller-lease.json').write_text(json.dumps({'primary_error':primary,'errors':errors,'ordinary_RAM_registers_and_namespace_restored':not errors,'hardware_snapshot_reversible_claimed':False,'fresh_guest_disposal_required':True},indent=2)+'\n')
        if errors and primary is None:raise RuntimeError(errors)
    return {'result':'PASS','cases':records,'case_count':CASE_COUNT,'function_calls':CASE_COUNT,'per_function':{SUBJECT:CASE_COUNT},'intentional_differences':[],'actual_QEMU_DMA_engine':True,'initial_IE_states':[0,16],'PSR_IE_restoration_checked_per_call':True,'ordinary_C_CCR_not_public_return_contract':True,'host_copy_completion_or_return_fixtures':False,'actual_ROS_or_C_callback_dependencies':[],'physical_device':False,'NAND_opened':False,'unsafe_high_address_oversize_and_overlap_inputs_executed':False}
