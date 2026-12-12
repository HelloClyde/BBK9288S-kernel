"""Execute the unchanged complete1805 support inputs through the real frontdoor.

This separate development runner does not skip or accept the other required
Settings exercises. Their complete-family integration remains outstanding.
"""
import json
import messagebox_integration_harness as D
import test_runtime_system_settings as family
from test_c_recovery import STOP
from initialized_data_state import run_initialized_data

def exercise(gs,ns,out,spec):
    modules=[None,json.loads((D.F/'build/system-linked/C/C-probe.json').read_text()),json.loads((out/'moved/C-probe.json').read_text())]
    saved=[]
    try:
        for i,g in enumerate(gs):
            assert not hasattr(g,'text_rendering_inputs')and not hasattr(g,'fillbox_inputs');saved.append(g)
            g.text_rendering_inputs=dict(profile=spec,module=modules[i],breakpoints={STOP})
            g.fillbox_inputs=dict(profile=spec,module=modules[i])
            run_initialized_data(g,ns[i],spec,modules[i],i)
        result=family.exercise(gs,ns,out);assert result['case_count']==result['function_calls']==1805
        (out/'standard-support1805-validation.json').write_text(json.dumps({k:v for k,v in result.items()if k!='cases'},indent=2)+'\n');return result['cases']
    finally:
        for g in saved:del g.text_rendering_inputs;del g.fillbox_inputs

if __name__=='__main__':D.exercise=exercise;D.main()
