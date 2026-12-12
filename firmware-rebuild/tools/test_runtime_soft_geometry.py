"""Real geometry->six soft providers. Caller owns three guests and loading."""
from soft_component_oracle_common import *
import test_gui_window_geometry_menu as geometry
FAMILY_FUNCTIONS=geometry.FAMILY_FUNCTIONS
VOID_CONTRACTS=geometry.VOID_CONTRACTS
EXTRA_EXERCISES=()
EXPECTED_COUNTS={'exercise':{'cases':446,'function_calls':446,'intentional_differences':72}}
FP={'native_soft_int_to_float':(1,1),'native_soft_float_add':(2,1),
    'native_soft_float_div':(2,1),'native_soft_float_to_double':(1,2),
    'native_soft_double_add':(4,2),'native_soft_double_to_int':(2,1)}

class LocalBreakpointRemote:
    """Track only this adapter's reserved breakpoints; transport is unchanged."""
    def __init__(self,remote):self.remote=remote;self.owned=set()
    def __getattr__(self,name):return getattr(self.remote,name)
    def command(self,text):
        result=self.remote.command(text)
        if text.startswith(('Z0,','z0,')):
            assert result=='OK'
            at=int(text.split(',')[1],16)
            if text[0]=='Z':self.owned.add(at)
            else:self.owned.discard(at)
        return result
    def close(self):
        for at in sorted(self.owned):assert self.remote.command(f'z0,{at:x},2')=='OK'
        self.owned.clear()

class GeometryTraceAdapter:
    def __init__(self,guest,lookup,originals,index):
        self.guest=guest;self.remote=LocalBreakpointRemote(guest.remote)
        self.void_entries=set(getattr(guest,'void_entries',set()))
        try:self.configure_trace(lookup,originals,index)
        except Exception:
            self.remote.close();raise
    def close(self):self.remote.close()

    def configure_trace(self,lookup,originals,index):
            self.fp={lookup[name]:name for name in FP}
            self.fp_events=[];self.logical_runs=0
            self.negative=set(OLD_SOFT+OLD_INTEGER)if index else set()
            assert len(self.negative)==(35 if index else 0)
            for at in set(self.fp)|self.negative:
                assert self.remote.command(f'Z0,{at:x},2')=='OK'

    def run(self,address,args,wrapper=None,reply=0,trap_at=0x2038024,handlers=None,psr=None):
            assert wrapper is None,'this adapter covers the geometry fixture API only'
            r=self.remote;v=[0x13579bdf^i*0x01010101 for i in range(21)]
            v[6:10]=list(args[:4])+[0]*(4-len(args[:4]))
            v[15]=0;v[16]=address;v[17]=0 if psr is None else psr;v[18]=STACK
            extra=args[4:]
            r.write(STACK,struct.pack('<I',STOP)+(struct.pack('<'+'I'*len(extra),*extra)if extra else b''))
            r.write(0x27ff020,bytes.fromhex('4006'));r.setregs(v)
            stops=set(handlers or {});calls=[];pending=[];events=[]
            assert not stops&(set(self.fp)|self.negative)
            for at in stops:assert r.command(f'Z0,{at:x},2')=='OK'
            for _ in range(10000):
                response=r.command('c');assert response.startswith(('T05','S05')),response
                after=r.regs();pc=after[16]
                if pc in self.negative:raise AssertionError('old soft/integer provider entered '+hex(pc))
                if pc==STOP:
                    assert not pending,'provider did not return to its actual caller'
                    break
                if pending and pc==pending[-1]['return_pc']:
                    event=pending.pop();name=event['name'];width=FP[name][1]
                    assert after[18]==event['entry_SP']+4,(name,'provider unbalanced caller stack')
                    event.update(output_words=list(after[4:4+width]),return_registers=after,
                                 actual_return_pc_observed=pc)
                    events.append(event)
                    assert r.command(f'z0,{pc:x},2')=='OK'
                    continue
                if pc in self.fp:
                    name=self.fp[pc];arity,width=FP[name]
                    return_pc=struct.unpack('<I',r.read(after[18],4))[0]
                    assert return_pc not in stops and return_pc not in self.fp and return_pc!=STOP
                    event={'name':name,'input_words':list(after[6:6+arity]),
                        'entry_registers':after,'entry_SP':after[18],'return_pc':return_pc,
                        'entry_pc':pc,'run_index':self.logical_runs,'geometry_entry':address,
                        'entry_order':len(self.fp_events)+len(pending)+len(events)}
                    pending.append(event)
                    assert r.command(f'Z0,{return_pc:x},2')=='OK'
                    # Execute the genuine first PUSHN and then the entire provider.
                    # No provider result, return PC or intermediate state is written.
                    word=struct.unpack('<H',r.read(pc,2))[0];assert word&0xfff0==0x0200,(name,hex(word))
                    assert r.command(f'z0,{pc:x},2')=='OK'
                    assert r.command('s').startswith(('T05','S05'))
                    stepped=r.regs();assert stepped[16]==pc+2 and stepped[18]==after[18]-4*((word&15)+1)
                    assert r.command(f'Z0,{pc:x},2')=='OK'
                    event['first_PUSHN_executed']=True
                    continue
                assert pc in (handlers or {}),('unexpected stop',hex(pc))
                value,event=handlers[pc](r,after);calls.append(event)
                # These are only the pre-existing metric/window callback fixtures.
                after[4]=value&0xffffffff;after[16]=0x27ff020;r.setregs(after)
            else:raise AssertionError('geometry/provider stop budget exceeded')
            for at in stops:assert r.command(f'z0,{at:x},2')=='OK'
            assert after[:4]==v[:4]and after[15]==0 and after[18]==STACK+4,'C33 geometry callee-save/SP mismatch'
            if psr is not None:assert after[17]==psr
            self.last_regs=after
            self.fp_events.append(events);self.logical_runs+=1
            return (None if address in getattr(self,'void_entries',set())else after[4]),calls
def normalized(events):
    return [{'name':x['name'],'input_words':x['input_words'],'output_words':x['output_words']}
            for x in events]

def extra_half_cases(guests,lookup):
    records=[]
    # span=100 with metric arrow10 and rectangle delta119. Product/divisor
    # gives exact halves and adjacent values; large positions exercise the
    # unsigned-to-float split/add path without fabricating soft calls.
    for horizontal in [0,1]:
        for lo,hi,pos,page in [(0,200,1,1),(0,200,3,3),(0,201,1,1),
                (0,199,1,1),(0,0xffffffff,0x80000001,0x80000001),
                (0,0xffffffff,0xfffffffe,0x40000001),
                (-1,0x7fffffff,0x7ffffffe,0x40000001)]:
            memory=bytearray(geometry.SIZE)
            def put(at,value):memory[at-geometry.BASE:at-geometry.BASE+len(value)]=value
            put(geometry.WIN,geometry.w(0x110001));put(geometry.WIN+116,geometry.w(geometry.CB))
            put(geometry.WIN+128+28*horizontal,geometry.ws(lo,hi,pos,page,0,0,0))
            put(geometry.RECT,geometry.ws(0,0,119,119))
            results=[]
            for i,g in enumerate(guests):
                g.remote.write(geometry.BASE,memory)
                def metric(r,v):
                    val=10 if v[6]in (26,27)else geometry.METRIC[v[6]]
                    return val,{'kind':'metric','id':v[6],'return':val}
                value,events=g.run(lookup[i]['native_gui_geometry_UpdateThumb'],
                    [geometry.WIN,horizontal,geometry.RECT],handlers={0x202fdec:metric})
                results.append({'memory':g.remote.read(geometry.BASE,geometry.SIZE).hex(),'events':events,'return':value})
            assert results[1:]==[results[0]]*2,('half/u32 case mismatch',horizontal,lo,hi,pos,page)
            records.append({'horizontal':horizontal,'range':[lo,hi],'pos':pos,'page':page,
                'memory_sha256':hashlib.sha256(bytes.fromhex(results[0]['memory'])).hexdigest()})
    return records

def exercise(guests,lookup,out):
    assert len(guests)==len(lookup)==3
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    look=[dict(m)for m in lookup]
    for m in look:m.setdefault('native_gui_backend_GetMetric',0x202fdec)
    adapters=[]
    try:
        for i,g in enumerate(guests):adapters.append(GeometryTraceAdapter(g,look[i],look[0],i))
        result=geometry.exercise(adapters,look,out/'normal-and-separate-invalid')
        assert result['case_count']==432 and len(result['intentional_differences'])==72
        extra=extra_half_cases(adapters,look)
        lengths=[len(g.fp_events)for g in adapters];assert len(set(lengths))==1 and lengths[0]==518
        counts=collections.Counter()
        for i in range(lengths[0]):
            traces=[normalized(g.fp_events[i])for g in adapters]
            if traces[1:]!=[traces[0]]*2:
                (out/'provider-first-difference.json').write_text(json.dumps({'run_index':i,'traces':traces},indent=2)+'\n')
                raise AssertionError('provider input/output/order mismatch at geometry run '+str(i))
            counts.update(x['name']for x in traces[0])
        assert dict(counts)=={'native_soft_int_to_float':216,'native_soft_float_div':108,
            'native_soft_float_to_double':108,'native_soft_double_add':108,
            'native_soft_double_to_int':108,'native_soft_float_add':25}
        for label,g in zip(['factory','linked-C','moved-C'],adapters):
            with gzip.open(out/(label+'-provider-events.json.gz'),'wt')as f:json.dump(g.fp_events,f)
        for i,row in enumerate(extra):
            result['cases'].append({**row,'function':'native_gui_geometry_UpdateThumb',
                'label':'additional-half-u32-'+str(i)})
        result['per_function']['native_gui_geometry_UpdateThumb']+=len(extra)
        result.update(case_count=len(result['cases']),function_calls=sum(result['per_function'].values()),
            actual_FP_calls_per_guest=dict(counts),logical_geometry_calls_per_guest=518,
            expected_natural_FP_calls_per_guest=673,extra_half_u32_cases=14)
        assert result['case_count']==result['function_calls']==446
        result['scope'].update({'caller_owns_guests_loading_and_transport':True,
            'actual_factory_dependencies':[],'all_six_soft_providers_real_C_in_C_guests':True,
            'entry_PUSHN_single_step_then_actual_body_and_return_PC':True,
            'FP_result_stub_or_PC_transfer':False,'C_old_soft_and_integer_guards':35,
            'full21_SP_PSR_entry_return_recorded_but_caller_diagnostics_not_cross_ABI_equality':True,
            'normal_432_native_equivalence_cases':True,'extra_14_native_equivalence_cases':True,
            'invalid_72_kept_separate_not_native_equality':True,
            'adapter_local_no_OracleGuest_class_or_method_monkeypatch':True,
            'reserved_breakpoints_must_not_be_owned_by_caller_during_exercise':True})
        return result
    finally:
        for adapter in adapters:adapter.close()
