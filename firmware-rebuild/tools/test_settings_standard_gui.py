"""Ordinary caller validates the unchanged full162 Settings input scenarios."""
import json
import messagebox_integration_harness as D
from test_c_recovery import STOP
import test_runtime_system_settings as family

def exercise(gs,ns,out,spec):
    modules=[None,json.loads((D.F/'build/system-linked/C/C-probe.json').read_text()),json.loads((out/'moved/C-probe.json').read_text())]
    images=[D.config.SOURCE,D.F/'build/system-linked/kernel-system-C.bin',D.config.SOURCE]
    saved=[]
    try:
        for i,g in enumerate(gs):
            assert not hasattr(g,'system_settings_inputs');saved.append(g)
            g.system_settings_inputs=dict(profile=spec,module=modules[i],kernel=images[i],breakpoints=frozenset({STOP}),fresh_hardware_family='system_settings')
        result=family.exercise_gui(gs,ns,out)
        assert result['case_count']==162 and result['function_calls']==1567
        (out/'standard-GUI162-validation.json').write_text(json.dumps({k:v for k,v in result.items()if k!='cases'},indent=2)+'\n');return result['cases']
    finally:
        for g in saved:del g.system_settings_inputs

if __name__=='__main__':
    from fs_stream_oracle_common import REQUIRED_GUEST_QEMU_ARGS
    D.exercise=exercise;D.main(guest_options={'qemu_args':REQUIRED_GUEST_QEMU_ARGS})
