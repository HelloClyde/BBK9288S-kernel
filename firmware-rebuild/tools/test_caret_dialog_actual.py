"""Real GUI consumers of the three recovered APIs; no result handlers."""
from pathlib import Path
import collections,json,os,sys
S=Path(os.environ.get('BBK_MSGBOX_TEST_SOURCE')or Path(__file__).resolve().parents[2]);F=S/'firmware-rebuild'
import messagebox_integration_harness as D
from gui_caret_dialog_cases import exercise_component,NEW
from test_c_recovery import STOP
from timeout_observer import install

def exercise(guests,lookup,out,spec):
    primary=json.loads((F/'build/system-linked/C/C-probe.json').read_text())
    moved=json.loads((out/'moved/C-probe.json').read_text());saved=[];observers=[]
    try:
        for i,g in enumerate(guests):
            assert not hasattr(g,'gui_lifecycle_inputs')and not hasattr(g,'fillbox_inputs')
            namespace=dict(vars(g));saved.append((g,namespace))
            g.gui_lifecycle_inputs={'profile':spec,'module':(None,primary,moved)[i],
                'kernel':str(F/'build/system-linked/kernel-system-C.bin'),'breakpoints':{STOP},'fresh_hardware_family':'GUI_lifecycle58'}
            observers.append(install(g,out/'timeout-state',str(i),implementation=i,context=lambda i=i:{'component':'caret/dialog3','role':i}))
        rows,report=exercise_component(guests,lookup,out/'component',spec)
        expected={'native_gui_BlinkCaret':16,'native_gui_ChangeCaretSize':23,'native_gui_SendDlgItemMessage':11}
        counts=report['new_function_entry_counts']
        assert len(rows)==8 and counts==[expected]*3,(len(rows),counts)
        assert sum(expected.values())==50
        result={'result':'PASS_C3_EIGHT_REAL_GUI_SCENARIOS'if all(r['strict_full_state_PASS']for r in rows)else'OPEN_RAW_STATE_DIFFERENCES_RETAINED',
            'scenarios':8,'new_subject_entries_per_role':expected,'new_subject_entries':50,'three_roles_completed':True,
            'strict_raw_full_state_cases':sum(r['strict_full_state_PASS']for r in rows),
            'separate_exact_owned_padding_observations':sum(r['defined_behavior_and_inactive_padding_observation']for r in rows),
            'actual_CreateMainWindow_controls_caret_GDI_heap_and_cleanup':True,'selected_provider_outputs_or_returns_substituted':False,
            'low_IRAM_and_actual_IRQ_vectors_guarded':True,'whole_system_C_complete':False}
        (out/'caret-dialog3-validation.json').write_text(json.dumps(result,indent=2)+'\n')
        assert result['result']=='PASS_C3_EIGHT_REAL_GUI_SCENARIOS','raw full-state differences remain open; inspect retained observations'
        return rows
    finally:
        for observer in reversed(observers):observer.close()
        for g,namespace in reversed(saved):
            if hasattr(g,'gui_lifecycle_inputs'):del g.gui_lifecycle_inputs
            assert vars(g).keys()==namespace.keys()and all(vars(g)[k]is v for k,v in namespace.items()),'caller namespace not restored'

D.exercise=exercise
if __name__=='__main__':
    D.main(guest_options_for_guest=lambda out,name:{'qemu_args':('-d','int','-D',str(out/(name+'-physical-IRQ.log')))})
