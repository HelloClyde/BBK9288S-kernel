"""Remaining GAL/physical2bpp C family on fresh disposed DMA guests."""
from contextlib import contextmanager
from pathlib import Path
from test_c_recovery import STOP
from fs_stream_oracle_common import REQUIRED_GUEST_QEMU_ARGS
from gui_gal_remaining_sdk import build as build_SDK
from guest_cleanup import finish_cleanup
from oracle_module_ownership import _require
import test_gui_gal_remaining as cases

FAMILY_FUNCTIONS=cases.FAMILY_FUNCTIONS
REQUIRED_SUBJECT_COVERAGE=FAMILY_FUNCTIONS
VOID_CONTRACTS=cases.VOID_CONTRACTS
EXTRA_EXERCISES=()
EXPECTED_COUNTS={'exercise':{'cases':568,'function_calls':568,'intentional_differences':0}}
REQUIRED_FRESH_HARDWARE_GUESTS=True
DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True
GUEST_INPUT_CONTEXT='gal_remaining_inputs'
REQUIRES_QEMU_ARGS=(*REQUIRED_GUEST_QEMU_ARGS,'-cpu','c33l05,exit-on-halt=off')

@contextmanager
def inputs(guests,lookup,out):
    saved=[];primary=None
    for i,g in enumerate(guests):
        c=getattr(g,GUEST_INPUT_CONTEXT,None)
        if not isinstance(c,dict)or set(c)!={'profile','module','kernel','breakpoints','fresh_hardware_family'}:raise ValueError('precise dedicated GAL transfer context required')
        if c['fresh_hardware_family']!='GAL_transfers19'or set(c['breakpoints'])!={STOP}:raise ValueError('dedicated GAL transfer family/STOP differs')
        if _require(g,c['module'],lookup[i]).index!=i:raise ValueError('GAL transfer implementation order differs')
    sdk=build_SDK(Path(out)/'actual-SDK-callers')
    try:
        for g in guests:
            c=g.gal_remaining_inputs;saved.append((g,c))
            g.gal_remaining_inputs={'profile':c['profile'],'module':c['module'],'existing_breakpoints':c['breakpoints'],'SDK':sdk}
        yield
    except BaseException as error:primary=error;raise
    finally:
        errors=[]
        for g,c in reversed(saved):
            try:g.gal_remaining_inputs=c
            except BaseException as error:errors.append({'kind':'GAL-transfer-input-lease','index':None,'error':repr(error)})
        finish_cleanup(errors,primary)

def exercise(guests,lookup,out):
    with inputs(guests,lookup,out):return cases.exercise(guests,lookup,out)
