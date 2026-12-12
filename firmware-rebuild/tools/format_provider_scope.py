"""Proven char-pointer and legacy word formatter endpoints are distinct in C."""
PRIMARY='native_runtime_sprintf'
WORDS='native_format_sprintf_words'
CORE='native_format_core'
FACTORY=0x20962b4
FACTORY_CORE=0x20962e6

def actual_format_contract(lookup,index):
    present=[name in lookup for name in (PRIMARY,WORDS,CORE)]
    if not any(present):return None
    if not all(present):raise ValueError('partial recovered formatter namespace')
    p,w,c=(lookup[n]for n in (PRIMARY,WORDS,CORE))
    if not all(type(v)is int and v>0 for v in (p,w,c)):raise ValueError('invalid formatter code endpoint')
    if index==0:
        if (p,w,c)!=(FACTORY,FACTORY,FACTORY_CORE):raise ValueError('formatter factory owner projection differs')
    else:
        if len({p,w,c})!=3 or p==FACTORY or w==FACTORY or c==FACTORY_CORE:
            raise ValueError('restored formatter must use distinct actual C primary, word adapter and core')
    for alias,expected in (('time_backend_format',p),('resource_backend_format',p),('settings_backend_sprintf',w),('native_launcher_backend_format',w)):
        if alias in lookup and lookup[alias]!=expected:raise ValueError('formatter callsite alias has the wrong C type role: '+alias)
    return {'primary':p,'words':w,'core':c,'formatter_result_fixture':False,
            'primary_source_contract':'int(char *,const char *,...)',
            'word_adapter_source_contract':'int(unsigned,unsigned,...)',
            'factory_words_are_projected_to_the_original_owner_only':index==0}

def remove_old_format_fixture(handlers,contract):
    if contract is None:return False
    handlers.pop(FACTORY,None)
    if {contract[n]for n in ('primary','words','core')}&handlers.keys():
        raise ValueError('formatter C body would still be replaced by a result fixture')
    return True

def entry_observation(remote,registers):
    """Read-only entry diagnostic; existing observer executes the real instruction."""
    return {'entry':hex(registers[16]),'instruction_bytes':remote.read(registers[16],8).hex(),
            'raw21':list(registers),'entry_stack12':remote.read(registers[18],12).hex()}
