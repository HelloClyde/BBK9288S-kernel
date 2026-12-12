"""Precise caller ownership/RAM lease for actual Settings GUI consumers."""
from contextlib import contextmanager
from pathlib import Path
import json
from test_c_recovery import STOP
from gui_lifecycle_scope import owned_scope
from oracle_module_ownership import _require
from fs_stream_oracle_common import REQUIRED_GUEST_QEMU_ARGS

# GUI lifecycle leases its normal RAM/stack/framebuffer. These are additional
# Settings/FS/application buffers, not hardware snapshots. Dedicated VMs must
# be disposed by the caller after the complete ordered Settings family.
EXTRA_RAM=((0x21e875c,4),(0x22a4000,0x3000),(0x22f8500,0x300),
           (0x2308800,0x7800),(0x2700000,0xe000),(0x2740000,0x10000),
           (0x2760000,0x10000),(0x27c0000,0x3000),(0x300f40,4))

@contextmanager
def actual_gui_scope(guests,lookup,out):
    if len(guests)!=3 or len(lookup)!=3:raise ValueError('Settings requires three caller-owned guests')
    saved=[];contexts=[];primary=None
    try:
        for i,g in enumerate(guests):
            c=getattr(g,'system_settings_inputs',None)
            if not isinstance(c,dict)or set(c)!={'profile','module','kernel','breakpoints','fresh_hardware_family'}:raise ValueError('exact Settings family input context required')
            if c['fresh_hardware_family']!='system_settings'or set(c['breakpoints'])!={STOP}:raise ValueError('dedicated/disposed Settings context differs')
            if _require(g,c['module'],lookup[i]).index!=i:raise ValueError('wrong Settings guest owner order')
            if not all(arg in g.process.args for arg in REQUIRED_GUEST_QEMU_ARGS):raise ValueError('Settings needs fixed RTC/icount hardware inputs')
            if hasattr(g,'gui_lifecycle_inputs'):raise ValueError('refusing preexisting GUI lifecycle alias')
            if contexts and c['profile']is not contexts[0]['profile']:raise ValueError('Settings profile identities differ')
            namespace=dict(vars(g));memory=[(at,g.remote.read(at,size))for at,size in EXTRA_RAM]
            saved.append((g,namespace,memory));contexts.append(c)
            g.gui_lifecycle_inputs={**c,'fresh_hardware_family':'GUI_lifecycle58'}
        with owned_scope(guests,lookup,out)as(adapters,spec,_):
            yield adapters,spec,[c['module']for c in contexts]
    except BaseException as error:primary=repr(error);raise
    finally:
        errors=[]
        for g,namespace,memory in reversed(saved):
            try:
                for at,data in reversed(memory):g.remote.write(at,data)
                for at,data in memory:assert g.remote.read(at,len(data))==data
                del g.gui_lifecycle_inputs
                assert vars(g).keys()==namespace.keys()and all(vars(g)[key]is value for key,value in namespace.items())
            except BaseException as error:errors.append(repr(error))
        out=Path(out);out.mkdir(parents=True,exist_ok=True)
        (out/'settings-extra-input-lease.json').write_text(json.dumps(dict(result='PASS_RESTORED'if not errors else'RESTORATION_FAILURE',primary_error=primary,errors=errors,caller_namespace_and_extra_RAM_restored=not errors,hardware_snapshot_reversibility_claimed=False,caller_must_dispose_dedicated_guests=True),indent=2)+'\n')
        if errors and primary is None:raise RuntimeError(errors)
