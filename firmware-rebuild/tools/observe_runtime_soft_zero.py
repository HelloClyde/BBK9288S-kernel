"""Separate bounded zero-loop observation, never an ordinary equality batch."""
from soft_oracle_common import *
from native_flow import Image

def _C_loop(remote,entry):
    # The exact42-byte bridge/adjacent-body contract is separately audited.
    # Decode actual RAM code; these are verification rules, not a payload.
    opcode_path=ROOT/'firmware-rebuild/build/baseline/opcode-map.json.gz'
    with gzip.open(opcode_path,'rt')as stream:op=json.load(stream)['entries']
    code=remote.read(entry,42+0x100);im=Image(code,entry,entry,entry+len(code),op)
    call=im.decode(entry+18)
    assert call.base=='call'and call.relative and call.target==entry+42
    at=entry+42;candidates=[]
    while at<entry+42+0x80:
        ins=im.decode(at)
        if ins.text=='ld.w %r10, [%sp+0x0]'and im.decode(ins.end).text=='ld.w %r11, %r10':candidates.append(at)
        at=ins.end
    assert len(candidates)==1,'fixed compiler zero-loop shape changed: re-audit instead of guessing'
    return candidates[0]

def observe(guests,lookup,out):
    """Caller owns initialized three guests, STOP, symbols and module loading.

    Native/C zero inputs each execute64 natural iterations. Then a deliberately
    changed callee-internal counter validates exit policy only. The full2^29
    zero-input execution is not performed, counted or claimed equivalent.
    """
    assert len(guests)==len(lookup)==3
    out=Path(out);out.mkdir(parents=True,exist_ok=True);records=[]
    with old_soft_entry_guards(guests):
        for index,g in enumerate(guests):
            r=g.remote;entry=lookup[index]['native_soft_normalize64'];loop=0x2098eea if index==0 else _C_loop(r,entry)
            v=[0x12345678+i for i in range(21)];v[12]=v[13]=0;v[15]=0;v[16]=entry;v[17]=0x71f;v[18]=STACK
            r.write(STACK-0x400,b'\xa5'*0x500);r.write(STACK,struct.pack('<I',STOP));r.setregs(v)
            installed=False;natural=[]
            try:
                assert r.command(f'Z0,{loop:x},2')=='OK';installed=True
                assert r.command('c').startswith(('T05','S05'))
                for number in range(64):
                    before=r.regs();assert before[16]==loop
                    value=before[0]if index==0 else struct.unpack('<I',r.read(before[18],4))[0]
                    assert value==32+8*number
                    natural.append({'iteration':number,'counter_decimal':value,'counter_hex':hex(value),'normal_return_observed':False})
                    assert r.command(f'z0,{loop:x},2')=='OK';installed=False
                    assert r.command('s').startswith(('T05','S05'))
                    if index==0:
                        scanned=r.regs();assert scanned[1]==8 and scanned[17]&8
                    assert r.command(f'Z0,{loop:x},2')=='OK';installed=True
                    assert r.command('c').startswith(('T05','S05'))
                before=r.regs();assert before[16]==loop
                if index==0:before[0]=24;r.setregs(before)
                else:r.write(before[18],struct.pack('<I',24))
                assert r.command(f'z0,{loop:x},2')=='OK';installed=False
                assert r.command('c').startswith(('T05','S05'));after=r.regs()
                assert after[16]==STOP and after[18]==STACK+4 and after[12]==0 and after[13]==40
                assert r.read(STACK+4,0xfc)==b'\xa5'*0xfc
                records.append({'implementation':index,'entry':hex(entry),'loop':hex(loop),'natural_iterations':natural,
                    'accelerated_internal_state_diagnostic':{'ordinary_input_equivalence_case':False,
                        'counter_set_to_decimal':24,'R13_decimal':40,'R13_hex':'0x28','after_full21':after}})
            finally:
                if installed:assert r.command(f'z0,{loop:x},2')=='OK'
    assert records[0]['accelerated_internal_state_diagnostic']['after_full21']==records[1]['accelerated_internal_state_diagnostic']['after_full21']==records[2]['accelerated_internal_state_diagnostic']['after_full21']
    result={'result':'BOUNDED_LOOP_AND_ACCELERATED_INTERNAL_EXIT_DIAGNOSTICS_PASS',
        'observations':records,'ordinary_completed_equality_cases':0,
        'full_2_to_29_iteration_run_not_executed':True,'counter_exit_derivation':'before24; delayed +8 ->32; final SCAN1+8 ->40 decimal=0x28',
        'scope':{'caller_owns_guests_loading_and_transport':True,'bounded_nonreturn_not_complete_zero_return':True,
            'accelerated_state_change_not_ordinary_input_equality':True,'NAND_opened':False,'GUI_run':False}}
    (out/'zero-boundary-observation.json').write_text(json.dumps(result,indent=2)+'\n')
    return result
