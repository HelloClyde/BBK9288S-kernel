"""Special integer ABI oracle support; public tools only, caller-owned guests.

Special entries compare all 21 registers; compiler expression wrappers retain
ordinary C ABI checks. Do not reinterpret the helpers as an R4/R5 result pair.
"""
from pathlib import Path
import collections,contextlib,hashlib,json,random,struct
from test_c_recovery import ROOT,config,STACK,STOP
from test_system_c import OracleGuest
ROWS = [('native_runtime_map_divide', 34181006, 34181044, True), ('native_runtime_signed_divide', 34181044, 34181074, False), ('native_runtime_signed_remainder', 34181074, 34181112, True), ('native_runtime_unsigned_remainder', 34181112, 34181142, False)]
CANARY=0x2740000
OLD={start:name for name,start,end,signed in ROWS}

class IntegerGuest(OracleGuest):

    def run(self, *args, handlers=None, **kwargs):
        if getattr(self, 'reject_original_integer', False):

            def forbidden(r, v):
                raise AssertionError('original integer helper fallback: ' + hex(v[16]))
            handlers = {**{at: forbidden for at in OLD}, **(handlers or {})}
        return super().run(*args, handlers=handlers, **kwargs)

def invoke(g, address, args, values, redirect=None):
    r = g.remote
    before = list(values)
    before[6:6 + len(args)] = [x & 4294967295 for x in args]
    before[15] = 0
    before[16] = address
    before[18] = STACK
    r.write(STACK - 768, b'\xa5' * 1024)
    r.write(STACK, struct.pack('<I', STOP))
    r.write(CANARY, b'Z' * 256)
    r.setregs(before)
    events = []
    stops = set(OLD) if redirect is not None else set(OLD) if g.reject_original_integer else set()
    for at in stops:
        assert r.command(f'Z0,{at:x},2') == 'OK'
    try:
        for step in range(40):
            response = r.command('c')
            assert response.startswith(('T05', 'S05')), response
            after = r.regs()
            pc = after[16]
            if pc == STOP:
                break
            assert pc in OLD, ('unexpected stop', hex(pc))
            assert redirect is not None, ('retained original helper executed', hex(pc))
            events.append({'callee': OLD[pc], 'args': after[6:8]})
            if redirect:
                after[16] = redirect[OLD[pc]]
                r.setregs(after)
            else:
                assert r.command(f'z0,{pc:x},2') == 'OK'
                assert r.command('s').startswith(('T05', 'S05'))
                assert r.regs()[16] == pc + 2
                assert r.command(f'Z0,{pc:x},2') == 'OK'
        else:
            raise AssertionError('integer caller event budget')
    finally:
        for at in stops:
            assert r.command(f'z0,{at:x},2') == 'OK'
    assert after[16] == STOP and after[18] == STACK + 4
    assert r.read(STACK + 4, 252) == b'\xa5' * 252, 'caller stack clobbered'
    assert r.read(STACK - 768, 512) == b'\xa5' * 512, 'callee frame crossed 256-byte scratch bound'
    assert r.read(CANARY, 256) == b'Z' * 256, 'independent RAM canary clobbered'
    return {'registers': after, 'events': events, 'active_stack': r.read(STACK, 256).hex(), 'canary': r.read(CANARY, 256).hex()}

def golden(name, a, b, before):
    a &= 4294967295
    b &= 4294967295
    signed = name in ('native_runtime_map_divide', 'native_runtime_signed_remainder')
    want_rem = name in ('native_runtime_signed_remainder', 'native_runtime_unsigned_remainder')
    if signed:
        sa = a - (1 << 32) if a >> 31 else a
        sb = b - (1 << 32) if b >> 31 else b
        ma, mb = (abs(sa), abs(sb))
        q = ma // mb if mb else 4294967295
        rem = ma % mb if mb else ma
        if (sa < 0) != (sb < 0):
            q = -q
        if sa < 0:
            rem = -rem
        psr = before[17] & ~65 | a >> 31 << 6 | b >> 31
    else:
        q = a // b if b else 4294967295
        rem = a % b if b else a
        psr = before[17] & ~79 | 2
    out = list(before)
    out[4] = (rem if want_rem else q) & 4294967295
    out[6] = a
    out[7] = b
    out[8] = 0
    if signed:
        out[9] = psr
    out[15] = 0
    out[16] = STOP
    out[17] = psr
    out[18] = STACK + 4
    out[19] = q & 4294967295
    out[20] = rem & 4294967295
    return out

@contextlib.contextmanager
def integer_entry_guards(guests,all_C=False):
    """Adapt caller-owned OracleGuest without imposing ordinary ABI on raw entries."""
    saved=[]
    try:
        for index,g in enumerate(guests):
            saved.append((g,'reject_original_integer'in g.__dict__,getattr(g,'reject_original_integer',None),'run'in g.__dict__,g.run))
            g.reject_original_integer=all_C or index>0
            if all_C or index:
                original=g.run
                def guarded(*args,_original=original,**kwargs):
                    handlers=kwargs.pop('handlers',None)or{}
                    if set(handlers)&set(OLD):raise AssertionError('integer entry fixture would hide fallback')
                    def forbidden(r,v):raise AssertionError('original integer helper fallback: '+hex(v[16]))
                    kwargs['handlers']={**{at:forbidden for at in OLD},**handlers}
                    return _original(*args,**kwargs)
                g.run=guarded
        yield
    finally:
        for g,hadflag,flag,hadrun,run in reversed(saved):
            if hadflag:g.reject_original_integer=flag
            else:del g.reject_original_integer
            if hadrun:g.run=run
            elif 'run'in g.__dict__:del g.run

def finish(result,expected,scope):
    result['case_count']=len(result['cases']);result['function_calls']=sum(result['per_function'].values())
    assert result['case_count']==result['function_calls']==expected
    result.setdefault('scope',{}).update(scope)
    return result
