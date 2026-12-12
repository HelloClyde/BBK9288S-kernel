"""Run actual reset prefix to runtime initializer return; no NAND/device."""
from pathlib import Path
import argparse,json,sys,hashlib,struct
sys.dont_write_bytecode=True
from test_system_c import OracleGuest
from test_c_recovery import config,ROOT
F=ROOT/'firmware-rebuild'
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--moved',type=Path,required=True)
parser.add_argument('--out',type=Path,required=True)
a=parser.parse_args()
from native_flow import Image,encoded_branch
from oracle_module_placement import validate_moved_module_extents
import gzip
read=lambda p:json.loads(Path(p).read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
main=read(F/'build/system-linked/C/C-probe.json');moved=read(a.moved/'C-probe.json')
validate_moved_module_extents(main,moved)
binary=(a.moved/'C-probe.bin').read_bytes();assert hashlib.sha256(binary).hexdigest()==moved['sha256']
original=config.SOURCE.read_bytes();body=original[64:]
op=json.loads(gzip.decompress((F/'build/system-linked/native/opcode-map.json.gz').read_bytes()))['entries']
image=Image(body,0x2000000,0x2000000,0x2099016,op)
call=image.decode(0x20046dc);assert call.target==0x2008510 and call.end==0x20046e2 and not call.delayed
OUT=a.out;OUT.mkdir(parents=True,exist_ok=False);rows=[];disposal=[]
for index,(kernel,module)in enumerate(((config.SOURCE,None),(F/'build/system-linked/kernel-system-C.bin',main),(config.SOURCE,moved))):
    guest=None;patch=None
    try:
        guest=OracleGuest(kernel,OUT,'boot-'+str(index),qemu_args=('-cpu','c33l05,exit-on-halt=off'))
        r=guest.remote
        if index==2:r.write(int(moved['address'],16),binary)
        initial=list(r.regs());assert initial[16]==0x200468a
        assert r.command('Z0,20046dc,2')=='OK';assert r.command('c').startswith(('T05','S05'))
        before=list(r.regs());assert before[16]==0x20046dc and before[18]==0x3f80
        assert r.command('z0,20046dc,2')=='OK'
        target=0x2008510 if module is None else int(module['symbols']['native_runtime_initialize'],16)
        heap=0x209727a if module is None else int(module['symbols']['native_heap_init'],16)
        if index==2:
            patch=r.read(call.address,call.end-call.address)
            assert patch==body[call.address-0x2000000:call.end-0x2000000]
            words=encoded_branch(call.word,call.ext,call.pc,target)
            r.write(call.address,struct.pack('<'+'H'*len(words),*words))
        expected={target:'runtime_initialize',heap:'heap_init'}
        guards=set()if index==0 else{0x2008510,0x209727a}
        for at in expected.keys()|guards|{0x20046e2}:assert r.command(f'Z0,{at:x},2')=='OK'
        events=[]
        for _ in range(8):
            response=r.command('c');assert response.startswith(('T05','S05')),response
            regs=list(r.regs());pc=regs[16]
            assert pc not in guards,('old initializer/heap body reached',index,hex(pc))
            if pc==0x20046e2:break
            assert pc in expected,(index,hex(pc))
            events.append({'name':expected[pc],'entry':hex(pc),'raw21':regs,
                'entry_stack32':r.read(regs[18],32).hex(),'entry_first12':r.read(pc,12).hex()})
            assert r.command(f'z0,{pc:x},2')=='OK'
            assert r.command('s').startswith(('T05','S05'))
        else:raise AssertionError('boot caller did not return')
        after=list(r.regs());assert after[4]==0xffffffff and after[18]==before[18]
        assert after[:4]==before[:4]and after[15]==before[15]
        assert [e['name']for e in events]==['runtime_initialize','heap_init']
        assert events[0]['raw21'][18]==before[18]-4
        assert events[1]['raw21'][6:8]==[0x23fffff,0x26fffff]
        state={'console_and_runtime_globals':r.read(0x2268240,0x48).hex(),'heap_globals':r.read(0x231a790,20).hex()}
        assert r.read(0x2268274,12)==struct.pack('<III',1,0,0xffffffff)
        assert struct.unpack('<5I',r.read(0x231a790,20))==(0x2400000,0x2700000,0x2400000,0x26ffff8,0)
        rows.append({'implementation':index,'kernel_SHA256':sha(kernel),'module_SHA256':None if module is None else module['sha256'],
            'reset_initial_raw21':initial,'before_real_call_raw21':before,'actual_calls':events,'after_real_call_raw21':after,'state':state,
            'native_CALL_return_PC':'0x20046e2','PC_SP_or_return_substitution':False,
            'original_native_caller_relocation_diagnostic':index==2,
            'natural_original_or_linked_reset_execution_without_code_fixture':index!=2})
    finally:
        if guest is not None:
            if patch is not None:
                guest.remote.write(0x20046dc,patch);assert guest.remote.read(0x20046dc,len(patch))==patch
            guest.close()
            disposal.append({'PID':guest.process.pid,'returncode':guest.process.poll(),'log_closed':guest.log.closed})
assert [r['state']for r in rows[1:]]==[rows[0]['state']]*2
assert all(r['returncode']is not None and r['log_closed']for r in disposal)
report={'result':'PASS_RESET_RUNTIME_INIT_REAL_CALLER_AND_MOVED_CALL_RELOCATION_DIAGNOSTIC',
    'observations':rows,'disposal':disposal,'natural_reset_implementations':2,'moved_native_caller_diagnostics':1,
    'ordinary_frontdoor_cases_counted_here':0,'NAND_opened':False,'physical_device':False,
    'scope':'Original and linked candidates run from actual QEMU reset entry with no PC/SP/result injection. Moved VM runs the same reset prefix, but its single six-byte original CALL is explicitly retargeted to moved C and restored; reported as diagnostic, not a fully relocated boot image. Stop immediately after this original call returns, before ROS/GUI startup.'}
(OUT/'VALIDATION.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
print(json.dumps({'result':report['result'],'proof':str(OUT/'VALIDATION.json')},indent=2))
