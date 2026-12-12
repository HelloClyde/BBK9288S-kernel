"""Frame11 actual full-image normal oracle integration."""
from pathlib import Path
import json
from gui_frames_cases import NEW_FRAME_FUNCTIONS,plan
from gui_frames_scope import owned_scope,REQUIRED_C_PROVIDERS
import gui_frames_cases as cases
FAMILY_FUNCTIONS=NEW_FRAME_FUNCTIONS+('native_gui_GetGDCapability','native_gui_button_DrawFrame','native_gui_button_DrawCheck','native_gui_button_DrawPressed','native_gui_static_proc')
VOID_CONTRACTS=NEW_FRAME_FUNCTIONS[:-1]+('native_gui_button_DrawFrame','native_gui_button_DrawCheck','native_gui_button_DrawPressed')
EXTRA_EXERCISES=()
EXPECTED_COUNTS={'exercise':{'cases':236,'function_calls':236,'intentional_differences':0}}
# Real DMA completion changes W1C interrupt factors. Use independent guests
# rather than promising that a RAM/register lease can recreate device state.
REQUIRED_FRESH_HARDWARE_GUESTS=True
DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True
GUEST_INPUT_CONTEXT='frames_inputs'
def exercise(guests,lookup,out):
    with owned_scope(guests,lookup,out)as(adapters,spec):
        result=cases.exercise(adapters,lookup,out,spec)
        from collections import Counter
        counts=[dict(Counter(row['function']for row in a.remote.real_entries if row['function']in NEW_FRAME_FUNCTIONS))for a in adapters]
        assert counts[0]==counts[1]==counts[2]and all(counts[0].get(name,0)>0 for name in NEW_FRAME_FUNCTIONS),'actual11 entry counts differ or a recovered provider was bypassed'
        (Path(out)/'actual-packed-frame-and-DMA-lifetime.json').write_text(json.dumps([{'frames':a.remote.frame,'retired':a.remote.retired,'DMA':a.remote.dmas,'pointer_identity_proofs':a.remote.raw_normalizations}for a in adapters],indent=2)+'\n')
        (Path(out)/'actual-provider-entry-observations.json').write_text(json.dumps([a.remote.real_entries for a in adapters])+'\n')
        return result
