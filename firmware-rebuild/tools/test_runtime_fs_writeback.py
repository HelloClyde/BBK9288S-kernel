"""Complete cache/writeback13, unchanged231 actual-call records."""
from fs_attributes_cache_common import run_component,REQUIRED_GUEST_QEMU_ARGS
from fs_stream_registry import REQUIRED_C_PROVIDERS
import fs_cache_oracle as oracle
FAMILY_FUNCTIONS=oracle.FAMILY
VOID_CONTRACTS=()
SOURCE_GROUP=('fs_cache_writeback.c',)
EXTRA_EXERCISES=()
EXPECTED_COUNTS={'exercise':{'cases':231,'function_calls':231}}

def exercise(guests,lookup,out):
    return run_component(guests,lookup,out,oracle._exercise,231)
