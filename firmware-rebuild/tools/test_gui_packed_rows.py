"""Raster6 portable frontdoor:1119 ordinary+32 lifetime+96 alias records.

Caller owns three stopped OracleGuests, loaded original/linked/moved images
and transport. Real row/pixel bodies and native PSR/MMIO DMA leaf execute.
Only five proved GC callback slots and three exact62-byte automatic-pattern
address identities are normalized, after ownership/lifetime assertions.
All external RAM-source bytes/state/MMIO remain strict. Reserve2740000..2748000,
229376C..22937F8,22932EC,226809C,23806D4,48230..48240 and oracle STACK.
No physical device,NAND,GUI or asynchronous DMA-lifetime acceptance claimed.
"""
from pathlib import Path
import collections,gzip,json
from test_c_recovery import ROOT,config,STOP
from test_system_c import OracleGuest
from native_flow import Image
from gui_row_lifetime_oracle import frame_contract
import gui_packed_rows_oracle as rows

FAMILY_FUNCTIONS=tuple('native_gui_'+name for name,first,last,returns in rows.ROWS)
VOID_CONTRACTS=FAMILY_FUNCTIONS
SOURCE_GROUP=('gui_packed_rows.c',)
SUPPORT=('native_gui_gc_ClipPoint','native_gui_fb2_DrawPixel')
POSITIVE=FAMILY_FUNCTIONS+SUPPORT
EXTRA_EXERCISES=('exercise_lifetime_sequences','exercise_source_aliases')
EXPECTED_COUNTS={'exercise':{'cases':1119,'function_calls':1119},
    'exercise_lifetime_sequences':{'cases':32,'function_calls':32},
    'exercise_source_aliases':{'cases':96,'function_calls':96}}
HARDWARE_LEAF=0x2005332

class ReservedRemote:
    """Own only this adapter's breakpoints; leave caller STOP installed."""
    def __init__(self,remote):self.remote=remote;self.active=set()
    def __getattr__(self,name):return getattr(self.remote,name)
    def command(self,text):
        result=self.remote.command(text)
        if result=='OK'and text.startswith(('Z0,','z0,')):
            at=int(text.split(',')[1],16)
            assert at!=STOP,'caller STOP must not be owned by the raster adapter'
            if text.startswith('Z0,'):self.active.add(at)
            else:self.active.discard(at)
        return result
    def close(self):
        for at in tuple(self.active):
            assert self.remote.command(f'z0,{at:x},2')=='OK';self.active.remove(at)

class RasterGuestAdapter(OracleGuest):
    """Local receiver; caller guest/class/void set/remote are never mutated."""
    def __init__(self,guest,negative,void_entries):
        self.remote=ReservedRemote(guest.remote)
        self.void_entries=set(getattr(guest,'void_entries',set()))|set(void_entries)
        try:
            for at in negative:assert self.remote.command(f'Z0,{at:x},2')=='OK'
        except Exception:self.remote.close();raise
    def close(self):self.remote.close()

def positive_lookup(lookup,guests=None):
    selected=[]
    assert len(lookup)==3
    for i,table in enumerate(lookup):
        assert set(POSITIVE)<=table.keys(),'raster6 and real pixel/clip providers required'
        actual={name:table[name]for name in POSITIVE}
        assert len(set(actual.values()))==len(actual),'positive trace names must be unique real entries'
        from hw_copy_provider_contract import actual_HW_entry
        actual['native_gui_hw_CopyBytes']=actual_HW_entry(guests[i]if guests is not None else None,table,i)
        for name,first,last,returns in rows.ROWS:
            if i==0:assert actual['native_gui_'+name]==first,'original row entry differs'
            else:assert 0x2396000<=actual['native_gui_'+name]<0x27e0000,'row entry is not actual linked/moved C'
        selected.append(actual)
    return selected

def actual_frame_contracts(guests,lookup):
    """Derive frame/pattern ownership from actual guest bytes, not old files."""
    path=ROOT/'firmware-rebuild/build/system-linked/native/opcode-map.json.gz'
    with gzip.open(path,'rt')as stream:op=json.load(stream)['entries']
    raw=config.SOURCE.read_bytes()[64:]
    native=Image(raw,0x2000000,0x2000e54,0x2099016,op);contracts=[]
    for index,(guest,table)in enumerate(zip(guests,lookup)):
        if index==0:memory=native
        else:
            first=min(table[name]for name in FAMILY_FUNCTIONS)
            last=max(table[name]for name in FAMILY_FUNCTIONS)+4096
            assert(0x2396000<=first<last<=0x2400000)or(0x2700000<=first<last<=0x27e0000),'actual row code window exceeds allowed RAM'
            data=guest.remote.read(first,last-first);assert len(data)==last-first
            memory=Image(data,first,first,last,op)
        contract=frame_contract(memory,table)
        for name,row in contract.items():
            first,last=int(row['entry'],16),int(row['end'],16)
            assert guest.remote.read(first,last-first)==memory.body[first-memory.base:last-memory.base],'actual body bytes differ from frame proof'
        contracts.append(contract)
    return contracts

def original_records(kind,records,out):
    """Keep the frozen native subject/order/labels/digests exactly intact."""
    path=ROOT/'firmware-rebuild/tests/fixtures/gui-packed-row-native-records.json.gz'
    with gzip.open(path,'rt',encoding='utf-8')as stream:expected=json.load(stream)[kind]
    if records!=expected:
        first=next((i for i,(actual,old)in enumerate(zip(records,expected))if actual!=old),min(len(records),len(expected)))
        (out/'native-record-difference.json').write_text(json.dumps({'exercise':kind,'index':first,
            'actual':records[first]if first<len(records)else None,'frozen_native':expected[first]if first<len(expected)else None},indent=2)+'\n')
        raise AssertionError('frozen native case order/metadata/digest changed; see native-record-difference.json')

def _run(guests,lookup,out,kind):
    assert len(guests)==len(lookup)==3
    out=Path(out);out.mkdir(parents=True,exist_ok=True);selected=positive_lookup(lookup,guests);adapters=[]
    try:
        for i,guest in enumerate(guests):
            negative={old for name,old in lookup[0].items()if i and name in lookup[i]and lookup[i][name]!=old and lookup[i][name]>=0x2396000}
            if i:assert {lookup[0][name]for name in POSITIVE}<=negative,'complete recovered row/pixel/clip closure required'
            adapters.append(RasterGuestAdapter(guest,negative,{selected[i][name]for name in VOID_CONTRACTS+('native_gui_fb2_DrawPixel','native_gui_hw_CopyBytes')}))
        if kind=='exercise_source_aliases':
            result=rows.exercise_aliases(adapters,selected,out)
        else:
            contracts=actual_frame_contracts(adapters,selected)
            core=rows.exercise_rows if kind=='exercise'else rows.exercise_lifetimes
            result=core(adapters,selected,selected[0],out,contracts)
        result['per_function']=result.pop('counts');result['case_count']=len(result['cases'])
        result['function_calls']=sum(result['per_function'].values());expected=EXPECTED_COUNTS[kind]
        assert result['case_count']==expected['cases']and result['function_calls']==expected['function_calls']
        assert all(row['function']in FAMILY_FUNCTIONS and len(row['digest'])==64 for row in result['cases'])
        original_records(kind,result['cases'],out)
        if kind=='exercise_lifetime_sequences':
            for row in result['cases']:row['label']=f"sequence-{row['sequence']}-step-{row['step']}"
        result['scope']={'caller_owns_guests_loading_and_transport':True,
            'real_row_pixel_and_native_DMA_leaf_execute':True,'native_hardware_leaf':'02005332..02005388',
            'no_result_stubs_or_callee_PC_transfer':True,'old_recovered_entry_negative_guards_owned_and_cleaned':True,
            'positive_trace_lookup_only_unique_actual_providers':list(selected[0]),
            'actual_guest_body_bytes_bound_to_frame_ownership_proof':kind!='exercise_source_aliases',
            'pattern_identity_bytes':62,'pattern_scope':'Only actual live/retired SolidRow automatic62-byte pattern after frame/contents/synchronous-DMA-completion assertions.',
            'exact_address_identity_fields':['row_state+132','row_state+0 only when actually inside pattern','DMA+4 low address only when actually inside pattern'],
            'external_RAM_source_fields_bytes_and_MMIO_strict':True,
            'all_arena_globals_defined_returns_and_logical_hardware_events_strict':True,
            'internal_pixel_entry_order_diagnostic_only_preserved':True,
            'no_physical_device_NAND_GUI_or_silicon_DMA_acceptance_claimed':True}
        return result
    finally:
        for adapter in adapters:adapter.close()

def exercise(guests,lookup,out):return _run(guests,lookup,out,'exercise')
def exercise_lifetime_sequences(guests,lookup,out):return _run(guests,lookup,out,'exercise_lifetime_sequences')
def exercise_source_aliases(guests,lookup,out):return _run(guests,lookup,out,'exercise_source_aliases')
