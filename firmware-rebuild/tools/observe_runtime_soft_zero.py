"""Separate the bounded internal diagnostic from a complete zero-input call."""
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


def complete_zero(guests, lookup, psr=0x71f):
    """Run from entry through RET with no intervention in the loop.

    Each guest is already loaded and owns its own transport. Only the
    factory may enter the original arithmetic routines. Independent sockets
    allow the long counter wrap to execute concurrently.
    """
    from concurrent.futures import ThreadPoolExecutor
    symbol='native_soft_normalize64'
    assert len(guests)==len(lookup) and len(guests)>=2
    assert lookup[0][symbol]==0x2098edc and all(row[symbol] not in OLD_SOFT for row in lookup[1:])
    assert len({id(g.remote)for g in guests})==len(guests)
    values=[0x12345678+i for i in range(21)]
    values[12]=values[13]=0
    values[17]=psr
    expected=values.copy()
    expected[13]=40
    expected[15:19]=[0,STOP,psr&~15,STACK+4]
    def run(index):
        guest=guests[index]
        remote=guest.remote
        deadline=remote.sock.gettimeout()
        try:
            if deadline is not None:remote.sock.settimeout(max(300.0,deadline))
            # No break at the native entry for the factory. The other
            # guests keep the fallback traps installed by the outer guard.
            row=invoke(guest,lookup[index][symbol],values,guard_normalizer=False)
            assert not row['normalizer_zero_path_intercepted_not_claimed_returned']
            assert row['after']==expected,(index,row['after'],expected)
            active=remote.read(STACK,256)
            assert active==struct.pack('<I',STOP)+bytes([0xa5])*252
            return dict(registers=row['after'],active_caller_stack=active.hex())
        finally:
            remote.sock.settimeout(deadline)
    with old_soft_entry_guards(guests):
        with ThreadPoolExecutor(max_workers=len(guests)) as pool:
            rows=list(pool.map(run,range(len(guests))))
    assert all(row==rows[0] for row in rows)
    return dict(function=symbol,label='normalizer-zero-natural-return',
                digest=hashlib.sha256(json.dumps(rows[0],sort_keys=True).encode()).hexdigest(),
                inputs=[0,0],initial_psr=psr,registers=rows[0]['registers'],
                implementations=len(rows),derived_iterations=1<<29,
                internal_counter_modified=False)

