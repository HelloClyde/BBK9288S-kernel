"""True fixed-ROM data producer and natural copied-charset callback consumers."""
from pathlib import Path
import json,hashlib,struct
from test_c_recovery import STACK
from test_system_c import RET
from initialized_data_state import ROM,RAM,END,SIZE,typed_fields,source_image,canonicalize,run_initialized_data
from console_trace import ConsoleTrace
FAMILY_FUNCTIONS=('native_runtime_initialize_data',)
VOID_CONTRACTS=FAMILY_FUNCTIONS;EXTRA_EXERCISES=();SOURCE_GROUP=('runtime_initialized_data.c',)
REQUIRED_C_PROVIDERS=('native_gui_font_FindCharset','native_gui_font_ISOMatches','native_gui_font_GBKMatches',
                      'native_runtime_toupper','native_runtime_strstr')
RANGES=((ROM,SIZE),(RAM-16,SIZE+32),(0x27a0000,0x100),(STACK-0x1000,0x2000),(RET,2))
EXPECTED_COUNTS={'exercise':{'cases':4,'function_calls':4}}


def exercise(guests,lookup,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);saved=[];records=[];raw=[]
    spec=guests[0].text_rendering_inputs['profile'];fields=typed_fields(spec)
    assert len(fields)>0
    try:
        for i,g in enumerate(guests):
            context=g.text_rendering_inputs
            if i:
                symbols=context['module']['symbols']
                for name in FAMILY_FUNCTIONS+REQUIRED_C_PROVIDERS:assert lookup[i][name]==int(symbols[name],16)
            saved.append((g,list(g.remote.regs()),[(a,g.remote.read(a,n))for a,n in RANGES],dict(vars(g))))
            expected=source_image(spec,lookup[0]if i==2 else lookup[i],fields)
            assert g.remote.read(ROM,SIZE)==expected
        for label,fill,charset in (('cold-initialized-data',0,None),('retained-RAM-initialized-data',0xa5,None),
                                   ('copied-ISO-charset-natural-consumer',0,b'ISO8859-1'),('copied-GBK-charset-natural-consumer',0,b'GBK')):
            values=[];observations=[]
            for i,g in enumerate(guests):
                r=g.remote;source_before=r.read(ROM,SIZE);source=source_image(spec,lookup[i],fields)
                r.write(RAM-16,b'\x36'*16+bytes([fill])*SIZE+b'\x69'*16)
                r.write(0x27a0000,(charset or b'')+b'\0')
                guards={lookup[0][n]for n in FAMILY_FUNCTIONS+REQUIRED_C_PROVIDERS if i}
                trace=ConsoleTrace(r,lookup[i],guards);g.remote=trace
                try:
                    producer_proof=run_initialized_data(g,lookup[i],spec,g.text_rendering_inputs['module'],i)
                    after_copy=list(g.last_regs)
                    copied=r.read(RAM,SIZE);assert copied==source
                    assert r.read(RAM-16,16)==b'\x36'*16 and r.read(END,16)==b'\x69'*16
                    ret=None
                    if charset is not None:
                        ret,events=g.run(lookup[i]['native_gui_font_FindCharset'],[0x27a0000]);assert not events
                        # SDK CharsetOps.is_this_charset is at byte32, not64.
                        # Copied fields23803B4/2380414 belong to these records.
                        expected=0x2380394 if charset==b'ISO8859-1'else 0x23803f4
                        assert ret==expected,(label,i,hex(ret))
                    assert r.read(ROM,SIZE)==source_before
                    final=r.read(RAM,SIZE);assert final==source
                    canonical=canonicalize(final,lookup[i],fields)
                    values.append({'copied_data_SHA256':hashlib.sha256(canonical).hexdigest(),
                        'copied_data_canonical_exact_bytes':canonical.hex(),'consumer_return':ret,'sentinels_preserved':True})
                    observations.append({'implementation':i,'actual_source_SHA256':hashlib.sha256(source).hexdigest(),
                        'actual_destination_SHA256':hashlib.sha256(final).hexdigest(),'raw_destination':final.hex(),
                        'producer_after_raw21':after_copy,'current_source_ROM_unchanged':True,'actual_frontdoor':producer_proof,
                        'source_before_and_restored_SHA256':hashlib.sha256(source_before).hexdigest()})
                finally:g.remote=r;trace.close()
            assert values[1:]==[values[0],values[0]],label
            records.append({'function':FAMILY_FUNCTIONS[0],'label':label,'value':values[0]});raw.append({'label':label,'implementations':observations})
        (out/'actual-copied-byte-observations.json').write_bytes((json.dumps(raw,indent=2)+'\n').encode())
        (out/'exact-copied-typed-callback-fields.json').write_bytes((json.dumps(fields,indent=2)+'\n').encode())
        return {'result':'PASS','cases':records,'case_count':4,'function_calls':4,'per_function':{FAMILY_FUNCTIONS[0]:4},
            'copied_bytes_per_case':SIZE,'exact_typed_callback_fields':len(fields),
            'scope':'Real ROM-to-RAM producer copies all88440B; no output/result substitution. Exact cataloged function-pointer identities verified then canonicalized; all other copied bytes compare verbatim. Original-ROM moved VM source slots alone receive exact per-module typed relocations, saved/restored. FindCharset consumes its naturally copied is_this_charset callbacks. No BSS fill is invented.'}
    finally:
        for g,regs,memory,namespace in reversed(saved):
            for a,data in reversed(memory):g.remote.write(a,data)
            g.remote.setregs(regs)
            for key in set(vars(g))-namespace.keys():delattr(g,key)
            for key,value in namespace.items():setattr(g,key,value)
            assert all(vars(g)[k]is v for k,v in namespace.items())
            assert list(g.remote.regs())==regs
            for a,data in memory:assert g.remote.read(a,len(data))==data
        (out/'caller-restoration.json').write_bytes((json.dumps({'all21_regs_ROM_RAM_and_namespace_restored':True,'ranges':RANGES},indent=2)+'\n').encode())
