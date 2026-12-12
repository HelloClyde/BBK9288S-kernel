"""Observe real reset-to-data-copy CALL; moved CALL fixture is explicit."""
from pathlib import Path
import argparse,json,gzip,hashlib,struct
from test_system_c import OracleGuest
from test_c_recovery import ROOT,config
from native_flow import Image,encoded_branch
from oracle_provider_aliases import original_provider_symbols,selected_C_provider_symbols,expand_provider_aliases
from oracle_module_placement import validate_moved_module_extents
from initialized_data_state import ROM,RAM,END,SIZE,typed_fields,source_image,canonicalize

def observe(moved_dir,out):
    F=ROOT/'firmware-rebuild';out=Path(out);out.mkdir(parents=True,exist_ok=False)
    read=lambda p:json.loads(Path(p).read_text(encoding='utf8'))
    sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
    spec=read(F/'profiles/system-c-recovery-9288s.json')
    main=read(F/'build/system-linked/C/C-probe.json');moved=read(Path(moved_dir)/'C-probe.json')
    validate_moved_module_extents(main,moved)
    binary=(Path(moved_dir)/'C-probe.bin').read_bytes();assert hashlib.sha256(binary).hexdigest()==moved['sha256']
    look=[original_provider_symbols(spec)]+[selected_C_provider_symbols(spec,{**m['symbols'],**m.get('C_support',{}),**m.get('CPU_labels',{})})for m in (main,moved)]
    look=[expand_provider_aliases(spec,l)for l in look]
    raw=config.SOURCE.read_bytes()[64:]
    op=json.loads(gzip.decompress((F/'build/system-linked/native/opcode-map.json.gz').read_bytes()))['entries']
    memory=Image(raw,0x2000000,0x2000000,0x2099016,op)
    call=memory.decode(0x20046d0);assert call.target==0x2004772 and call.end==0x20046d6 and not call.delayed
    fields=typed_fields(spec);rows=[];disposed=[]
    for index,(kernel,module)in enumerate(((config.SOURCE,None),(F/'build/system-linked/kernel-system-C.bin',main),(config.SOURCE,moved))):
        guest=None;caller_patch=None;source_patch=[]
        try:
            guest=OracleGuest(kernel,out,'reset-data-'+str(index),qemu_args=('-cpu','c33l05,exit-on-halt=off'))
            r=guest.remote;initial=list(r.regs());assert initial[16]==0x200468a
            if index==2:
                r.write(int(moved['address'],16),binary)
                for field in fields:
                    source_patch.append((field['ROM'],r.read(field['ROM'],4)))
                    r.write(field['ROM'],struct.pack('<I',look[index][field['provider']]))
            expected_source=source_image(spec,look[index],fields);assert r.read(ROM,SIZE)==expected_source
            assert r.command('Z0,20046d0,2')=='OK';assert r.command('c').startswith(('T05','S05'))
            before=list(r.regs());assert before[16]==0x20046d0 and before[18]==0x3f80
            assert r.command('z0,20046d0,2')=='OK'
            target=look[index]['native_runtime_initialize_data']
            if index==2:
                caller_patch=r.read(call.address,call.end-call.address)
                assert caller_patch==raw[call.address-memory.base:call.end-memory.base]
                words=encoded_branch(call.word,call.ext,call.pc,target)
                r.write(call.address,struct.pack('<'+'H'*len(words),*words))
            for at in {target,0x20046d6}|({0x2004772}if index else set()):assert r.command(f'Z0,{at:x},2')=='OK'
            assert r.command('c').startswith(('T05','S05'))
            entry=list(r.regs());assert entry[16]==target and entry[18]==before[18]-4
            assert r.command(f'z0,{target:x},2')=='OK'
            assert r.command('s').startswith(('T05','S05'))
            assert r.command('c').startswith(('T05','S05'))
            after=list(r.regs());assert after[16]==0x20046d6 and after[18]==before[18]
            assert after[:4]==before[:4]and after[15]==before[15]
            copied=r.read(RAM,SIZE);assert copied==expected_source and r.read(ROM,SIZE)==expected_source
            canonical=canonicalize(copied,look[index],fields)
            rows.append({'implementation':index,'kernel_SHA256':sha(kernel),'actual_source_SHA256':hashlib.sha256(expected_source).hexdigest(),
                'actual_destination_SHA256':hashlib.sha256(copied).hexdigest(),'canonical_copied_data':canonical.hex(),
                'initial_raw21':initial,'before_real_CALL_raw21':before,'actual_producer_entry_raw21':entry,'after_real_CALL_raw21':after,
                'return_contract':'void; raw R4 is retained as evidence and is not compared as a return value',
                'all_exact_typed_fields_verified':len(fields),'natural_reset_without_PC_SP_result_injection':True,
                'moved_single_CALL_and_exact_ROM_source_slot_fixture':index==2})
        finally:
            if guest is not None:
                for at,data in reversed(source_patch):guest.remote.write(at,data);assert guest.remote.read(at,4)==data
                if caller_patch is not None:guest.remote.write(call.address,caller_patch);assert guest.remote.read(call.address,len(caller_patch))==caller_patch
                guest.close();disposed.append({'PID':guest.process.pid,'returncode':guest.process.poll(),'log_closed':guest.log.closed})
    assert rows[0]['canonical_copied_data']==rows[1]['canonical_copied_data']==rows[2]['canonical_copied_data']
    assert all(r['returncode']is not None and r['log_closed']for r in disposed)
    result={'result':'PASS_ACTUAL_RESET_INITIALIZED_DATA_CALLER','observations':rows,'disposal':disposed,
        'natural_original_and_linked_reset_runs':2,'separate_moved_caller_relocation_diagnostic':1,
        'ordinary_cases_counted_here':0,'NAND_opened':False,'physical_device':False,
        'scope':'Stops immediately after original reset CALL020046D0 returns020046D6. Moved original-ROM VM uses explicitly saved/restored single CALL and exact typed ROM source-slot fixtures. It is not a fully relocated boot image. No fabricated zero/BSS operation or comparison of undefined void R4.'}
    (out/'VALIDATION.json').write_bytes((json.dumps(result,indent=2)+'\n').encode());return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--moved',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();r=observe(args.moved,args.out);print(json.dumps({k:v for k,v in r.items()if k not in('observations','disposal')},indent=2))
