"""678 defined-C-domain /% expressions in two augmented C test modules.

Ordinary C callers verify R4 and preserved-register/SP ABI through g.run.
Zero divisors and INT_MIN/-1 stay in the raw special-ABI suite. No native
caller PC bridge is installed; augmented probes are not firmware providers.
"""
from integer_oracle_common import *
ALIASES={'__divsi3':'native_runtime_map_divide','__udivsi3':'native_runtime_signed_divide','__modsi3':'native_runtime_signed_remainder','__umodsi3':'native_runtime_unsigned_remainder'}
PROBES={'probe_compiler_sdiv':('__divsi3',True,False),'probe_compiler_udiv':('__udivsi3',False,False),'probe_compiler_smod':('__modsi3',True,True),'probe_compiler_umod':('__umodsi3',False,True)}
def exercise(guests,lookup,out):
    assert len(guests)==len(lookup)==2
    rng=random.Random(9288344);records=[]
    with integer_entry_guards(guests,all_C=True):
        pairs = [(a, b) for a in [0, 1, 2, 7, 2147483647, 2147483648, 4294967295] for b in [1, 2, 3, 2147483647, 2147483648, 4294967295]]
        pairs += [(rng.getrandbits(32), rng.getrandbits(32) or 1) for _ in range(128)]
        for name, (alias, signed, remainder) in PROBES.items():
            for a, b in pairs:
                if signed and a == 2147483648 and (b == 4294967295):
                    continue
                sa = a - (1 << 32) if signed and a >> 31 else a
                sb = b - (1 << 32) if signed and b >> 31 else b
                q = abs(sa) // abs(sb)
                if (sa < 0) != (sb < 0):
                    q = -q
                value = (sa - q * sb if remainder else q) & 4294967295
                results = [g.run(lookup[index][name], [a, b])[0] for index, g in enumerate(guests)]
                assert results == [value, value], (name, a, b, results, value)
                records.append({'function': name, 'a': hex(a), 'b': hex(b), 'return': hex(value)})
    assert len(records)==678
    counts=collections.Counter(row['function']for row in records)
    return finish({'per_function':dict(counts),'cases':records},678,{'acceptance_class':'defined C expressions in augmented test modules','normal_C_ABI_not_special_helper_ABI':True,'all_21_special_outputs_checked_in_primitive_suite':True,'not_full_image_acceptance':True,'no_PC_transfer_bridge':True})
