"""GAL12:4348 original drawing/clipping records on160x48 valid2bpp surfaces.

Caller owns original/actual-linked/moved guests, image/module loading, lookup
and transport. Twelve restored providers and the actual default C row/pixel
closure execute. Native DMA leaf02005332..02005388 remains a CPU/MMIO boundary.
Only the five exact typed GC callback fields and three proved62-byte automatic
SolidRow pattern identities are normalized after full frame/initialization/
synchronous completion assertions; raw lifetimes and retired ownership remain.
No arbitrary custom-driver, live-GUI/NAND/silicon DMA acceptance is claimed.
Reserve2740000..2748000,229376C/140B,22932EC,226809C,23806D4,48230/16B,
and oracle STACK. Pointer alias clips compare all arena bytes strictly.
"""
from pathlib import Path
import collections,gzip,json
from test_c_recovery import ROOT
from test_gui_packed_rows import RasterGuestAdapter,actual_frame_contracts
import gui_gal_drawing_oracle as drawing
import gui_gc_clipping_oracle as clips
FAMILY_FUNCTIONS=('native_gui_gc_ClipHLine', 'native_gui_gc_ClipVLine', 'native_gui_gc_ClipBox', 'native_gui_gal_FillRect', 'native_gui_gal_DrawHLine', 'native_gui_gal_DrawVLine', 'native_gui_gal_DrawLine', 'native_gui_gal_DrawRect', 'native_gui_gc_DrawRect', 'native_gui_gc_DrawLine', 'native_gui_gc_DrawHSpan', 'native_gui_gc_DrawVSpan')
VOID_CONTRACTS=('native_gui_gc_DrawRect', 'native_gui_gc_DrawLine', 'native_gui_gc_DrawHSpan', 'native_gui_gc_DrawVSpan')
SOURCE_GROUP=('gui_gal_drawing.c','gui_gc_clipping.c','gui_gc_lines.c')
EXTRA_EXERCISES=('exercise_clips',)
EXPECTED_COUNTS={'exercise':{'cases':1348,'function_calls':1348},'exercise_clips':{'cases':3000,'function_calls':3000}}
REQUIRED_C_PROVIDERS=('native_gui_gal_GetFgColor','native_gui_gal_SetFgColor','native_gui_gc_ClipPoint','native_gui_gc_FillRect','native_gui_fb2_DrawPixel','native_gui_fb2_DrawHLine','native_gui_fb2_DrawVLine','native_gui_packed2_SolidRow','native_gui_packed2_BlitRow','native_gui_packed2_CopyRow')
HARDWARE_LEAF=0x2005332

def original_records(kind,records,out):
    path=Path(__file__).resolve().parents[1]/'tests/fixtures/gui-gal-native-records.json.gz'
    with gzip.open(path,'rt',encoding='utf-8')as stream:expected=json.load(stream)[kind]
    if records!=expected:
        index=next((n for n,(a,b)in enumerate(zip(records,expected))if a!=b),min(len(records),len(expected)))
        (out/'native-record-difference.json').write_text(json.dumps({'exercise':kind,'index':index,'actual':records[index]if index<len(records)else None,'frozen':expected[index]if index<len(expected)else None},indent=2)+'\n')
        raise AssertionError('GAL12 frozen native labels/order/digests changed')

def _run(guests,lookup,out,kind):
    assert len(guests)==len(lookup)==3
    out=Path(out);out.mkdir(parents=True,exist_ok=True);adapters=[]
    required=set(FAMILY_FUNCTIONS+REQUIRED_C_PROVIDERS)
    assert all(required<=t.keys()for t in lookup),'complete GAL/default driver C closure required'
    from hw_copy_provider_contract import actual_HW_entry
    hw_entries=[actual_HW_entry(g,t,i)for i,(g,t)in enumerate(zip(guests,lookup))]
    if 'native_gui_hw_CopyBytes'in lookup[1]:required.add('native_gui_hw_CopyBytes')
    from hw_copy_provider_contract import actual_HW_entry
    hw_entries=[actual_HW_entry(g,t,i)for i,(g,t)in enumerate(zip(guests,lookup))]
    if 'native_gui_hw_CopyBytes'in lookup[1]:required.add('native_gui_hw_CopyBytes')
    for i,t in enumerate(lookup):
        assert len({t[n]for n in required})==len(required),'actual provider names must be distinct'
        if i:assert all(t[n]!=lookup[0][n]and t[n]>=0x2396000 for n in required),'stale native provider bypasses C'
        assert t.get('native_gui_hw_CopyBytes',HARDWARE_LEAF)==hw_entries[i]
    try:
        for i,g in enumerate(guests):
            negative={a for n,a in lookup[0].items()if i and n in lookup[i]and lookup[i][n]!=a and lookup[i][n]>=0x2396000}
            if i:assert {lookup[0][n]for n in required}<=negative
            void=VOID_CONTRACTS+('native_gui_packed2_CopyRow','native_gui_packed2_BlitRow','native_gui_packed2_SolidRow','native_gui_fb2_DrawHLine','native_gui_fb2_DrawVLine','native_gui_gc_FillRect','native_gui_fb2_DrawPixel')
            adapters.append(RasterGuestAdapter(g,negative,{lookup[i][n]for n in void}|{hw_entries[i]}))
        if kind=='exercise':
            contracts=actual_frame_contracts(adapters,lookup)
            (out/'actual-machine-frame-contracts.json').write_text(json.dumps(contracts,indent=2)+'\n')
            result=drawing.exercise(adapters,lookup,contracts,out)
        else:result=clips.exercise(adapters,lookup,out)
        result['function_calls']=sum(result['per_function'].values());assert result['case_count']==len(result['cases'])==EXPECTED_COUNTS[kind]['cases']
        assert result['function_calls']==EXPECTED_COUNTS[kind]['function_calls']
        original_records(kind,result['cases'],out)
        result['result']='PASS';result['scope']={'caller_owns_three_guests_images_lookup_and_transport':True,'all_fixture_algorithm_and_scenario_AST_exact':True,
            'native_records_labels_order_digests_exactly_match_frozen_asset':True,'actual_candidate_guest_bytes_bound_to_frame_contract':kind=='exercise',
            'all_old_recovered_entries_guarded_owned_and_cleaned':True,'no_guest_class_or_transport_monkeypatch':True,
            'same_proved_GC_callback_and62B_pattern_mapping_only':True,'hardware_boundary':'02005332..02005388 CPU/MMIO DMA leaf',
            'complete_default_C_driver_closure_executes':True,'surface':'160x48 synthetic valid2bpp','live_GUI_NAND_silicon_DMA_acceptance':False}
        return result
    finally:
        for adapter in adapters:adapter.close()

def exercise(guests,lookup,out):return _run(guests,lookup,out,'exercise')
def exercise_clips(guests,lookup,out):return _run(guests,lookup,out,'exercise_clips')
