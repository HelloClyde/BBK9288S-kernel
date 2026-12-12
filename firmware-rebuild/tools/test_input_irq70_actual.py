"""Actual PORT6 factor -> ITC -> CPU vector70 -> C body -> actual RETI.

Three complete SHA-bound images; no patched ROM vectors or active frames.
Stop at the real return boundary before the still-unrestored timer42 chain.
"""
from pathlib import Path
import os,sys,json,struct,hashlib,re,subprocess
S=Path(os.environ.get('BBK_IRQ70_TEST_SOURCE')or Path(__file__).resolve().parents[2]);F=S/'firmware-rebuild';R=S;A=Path(os.environ.get('BBK_IRQ70_PROOF_ROOT')or F/'build/IRQ70-proof');A.mkdir(parents=True,exist_ok=True)
os.environ.update(BBK9288S_SOURCE=os.environ['BBK9288S_SOURCE'],BBK9288S_QEMU=os.environ['BBK9288S_QEMU'],BBK9288S_TOOLCHAIN=os.environ['BBK9288S_TOOLCHAIN'])
sys.path.insert(0,str(F/'tools'));sys.path.insert(0,str(R/'firmware-rebuild/tools'))
from test_system_c import OracleGuest
from test_c_recovery import STACK
from oracle_provider_aliases import original_provider_symbols,selected_C_provider_symbols,expand_provider_aliases
from full_irq_image_ownership import FullIRQImages
from irq70_probe import build as build_probe,CODE
from timeout_observer import install
import config
W=lambda *x:struct.pack('<'+'I'*len(x),*(v&0xffffffff for v in x));U=lambda r,a:struct.unpack('<I',r.read(a,4))[0]
out=A/(sys.argv[1]if len(sys.argv)>1 else'actual-IRQ70-r1');out.mkdir(exist_ok=False)
spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text());dirs=[None,F/'build/IRQ70-primary-r1',F/'build/IRQ70-moved-r1'];images=[config.SOURCE,*[d/'kernel-system-C.bin'for d in dirs[1:]]];modules=[None,*[json.loads((d/'C/C-probe.json').read_text())for d in dirs[1:]]]
tables=[original_provider_symbols(spec)]+[selected_C_provider_symbols(spec,{**m['symbols'],**m.get('CPU_labels',{}),**m.get('C_support',{})})for m in modules[1:]];tables=[expand_provider_aliases(spec,t)for t in tables]
roles=('original','primary-C','moved-C');guests=[];observers=[];values=[];owner=None
def regs_snapshot(r):return r.regs()
def setup_hardware(g,n,mode,control=0,level=1):
    r=g.remote
    g.run(n['native_runtime_initialize_data'],[])
    # Board input setup is a real recovered producer, with preserved fields
    # given explicit initial hardware values. No IRQ output is injected.
    for a,v in((0x402c0,0xf0),(0x402d0,0xc0),(0x402df,0xc0),(0x402d2,0xc0),(0x402ca,0xfc),(0x402c7,0xf0),(0x402c8,0xc0)):r.write(a,bytes([v]))
    g.run(n['native_gui_lifecycle_InputHardwareReset'],[])
    for a in range(0x40270,0x4027a):r.write(a,b'\0')
    r.write(0x402a6,b'\0');r.write(0x4819e,bytes([control&254]));r.write(0x40244,b'\x10')
    for a in range(0x40280,0x4028a):r.write(a,b'\xff')
    # Reset the serial CS/clock inputs between component cases.
    r.write(0x402d5,b'\x7f');r.write(0x300020,b'\0')
    r.write(0x23800b8,bytes.fromhex('aa b1 b2 b3'));r.write(0x23800bc,bytes([mode]));r.write(0x229230c,bytes.fromhex('d0 d1 d2 d3 d4 d5 d6 d7 d8 d9'))
    # Explicit physical PORT6 high-level source; FIR is W1C, never set by us.
    r.write(0x402c8,bytes([r.read(0x402c8,1)[0]|0x40]));r.write(0x402c9,bytes([r.read(0x402c9,1)[0]&0xbf]));r.write(0x4026d,bytes([level]))
    r.write(0x40287,b'\xff');r.write(0x40277,b'\x10')
    assert r.read(0x40287,1)[0]&16,'real level source did not produce FPT6 factor'

try:
    for i,image in enumerate(images):
        args=('-d','int,guest_errors','-D',str(out/(roles[i]+'-QEMU.log')),'-global','s1c33-cpu.trace-mem=on','-global','s1c33-cpu.trace-mem-start=0x40000','-global','s1c33-cpu.trace-mem-end=0x300020')
        g=OracleGuest(image,out,roles[i],qemu_args=args);g.remote.sock.settimeout(60);g.void_entries={tables[i][f['name']]for f in spec['functions']if f['return']=='void'};guests.append(g)
        observers.append(install(g,out/'timeout-state',str(i),implementation=i,context=lambda:{'scope':'actual physical PORT6 IRQ70 return boundary'}))
    owner=FullIRQImages(guests,images,modules,tables,spec,config.QEMU);(out/'ownership-before.json').write_text(json.dumps(owner.verify_code_and_vector(),indent=2)+'\n')
    # The initial matrix is deliberately small; broaden only after a correct
    # original/C/moved real interrupt source and return have been established.
    matrix=((0,0x10,0,1),(1,0x15,0x10,1),(2,0x1f,0x40,1),(255,0x10,0x50,1),(1,0x215,0,6),(2,0x215,0x40,6),(0,0x315,0,6),(255,0x510,0,7),(1,0x1f,0x6c,3),(2,0x15,0x1c,3),(0,0x10,0x5c,6),(255,0x215,0x24,7))
    for case,(mode,psr,control,level)in enumerate(matrix):
        raw,syms,expected=build_probe(out/('probe-'+str(case)),config.TOOLCHAIN,psr);rows=[]
        for i,g in enumerate(guests):
            r=g.remote;n=tables[i];setup_hardware(g,n,mode,control,level);r.write(CODE,raw)
            guard=bytes((j*17+9)&255 for j in range(64));r.write(STACK-2048,guard);r.write(STACK,guard)
            entry=n['native_input_irq70'];ret=0x2009ee8 if not i else entry+22
            # Read-only negative guards retain missing IRQ42/64 and any old
            # selected C bodies; original IRQ70 is the factory oracle only.
            negatives={U(r,0x20000a8),U(r,0x2000100)}
            if i:negatives|={int(f['start'],0)for f in spec['functions']}
            for pc in negatives|{entry,ret}:assert r.command(f'Z0,{pc:x},2')=='OK'
            before_log=(out/(roles[i]+'-QEMU.log')).read_text(errors='replace')
            v=[0]*21;v[16]=syms['irq70_test_start'];v[18]=STACK;r.setregs(v)
            assert r.command('c').startswith(('T05','S05'));at=r.regs()
            (out/f'case{case}-role{i}-entry.json').write_text(json.dumps({'registers':at,'actual_vector_slot':r.read(0x2000118,4).hex(),'hardware_frame':r.read(STACK-8,8).hex(),'ICU':r.read(0x40260,0x4a).hex()},indent=2)+'\n')
            assert at[16]==entry and at[18]==STACK-8,('not actual IRQ70 entry',i,list(map(hex,at)))
            assert at[:16]==expected[:16]and at[19:21]==expected[16:]
            assert at[17]==((psr&~0x10&~0xf00)|(level<<8)),('unexpected actual IRQ level/PSR',i,at[17],level)
            frame=r.read(STACK-8,8);assert struct.unpack('<2I',frame)==(psr,syms['irq70_test_resume'])
            assert r.command(f'z0,{entry:x},2')=='OK';assert r.command('s').startswith(('T05','S05'))
            assert r.command('c').startswith(('T05','S05'));tail=r.regs()
            assert tail[16]==ret and tail[18]==STACK-8,('not actual RETI boundary',i,list(map(hex,tail)))
            assert r.read(STACK-8,8)==frame,'actual hardware frame changed'
            assert r.command(f'z0,{ret:x},2')=='OK';assert r.command('s').startswith(('T05','S05'));after=r.regs()
            assert after[16]==syms['irq70_test_resume']and after[18]==STACK and after[17]==psr
            assert after[:16]==expected[:16]and after[19:21]==expected[16:],'interrupted architectural registers changed'
            assert r.read(STACK-2048,64)==guard and r.read(STACK,64)==guard
            for pc in negatives:assert r.command(f'z0,{pc:x},2')=='OK'
            log=(out/(roles[i]+'-QEMU.log')).read_text(errors='replace');newlog=log[len(before_log):]
            events=[]
            for op,width,pc,a,val in re.findall(r's1c33-mem: ([RW])(\d+) pc=(0x[0-9a-f]+) addr=(0x[0-9a-f]+) value=(0x[0-9a-f]+)',newlog):
                pc,addr=int(pc,0),int(a,0)
                if(i==0 and 0x2009d00<=pc<0x2009eea)or(i and int(modules[i]['address'],0)<=pc<int(modules[i]['address'],0)+modules[i]['bytes']):events.append({'operation':op,'width':int(width),'address':hex(addr),'value':int(val,0)})
            actual_IRQs=re.findall(r's1c33: IRQ vector=(\d+) level=(\d+) table=(0x[0-9a-f]+) handler=(0x[0-9a-f]+) old_pc=(0x[0-9a-f]+)',newlog)
            assert len(actual_IRQs)==1 and actual_IRQs[0][0]=='70'and int(actual_IRQs[0][3],0)==entry and int(actual_IRQs[0][4],0)==syms['irq70_test_resume'],actual_IRQs
            assert len(events)>100,('missing actual MMIO producer trace',i,len(events))
            row={'mode':mode,'PSR':psr,'initial_timer_control':control,'IRQ_level':level,'returned_registers':after,'hardware_frame':frame.hex(),'RAM_flags':r.read(0x23800b8,5).hex(),'raw_packet':r.read(0x229230c,10).hex(),'serial_io':r.read(0x300020,1).hex(),'GPIO_P1D':r.read(0x402d5,1).hex(),'ICU_enables':r.read(0x40270,8).hex(),'timer_compare':r.read(0x4819a,2).hex(),'timer_control':r.read(0x4819e,1).hex(),'MMIO_trace':events}
            rows.append(row);(out/f'case{case}-role{i}.json').write_text(json.dumps(row,indent=2)+'\n');print('ACTUAL PORT6 IRQ',case,i,'returned',len(events),'MMIO operations',flush=True)
        if not rows[0]==rows[1]==rows[2]:(out/'first-difference.json').write_text(json.dumps({'case':case,'rows':rows},indent=2)+'\n');raise AssertionError(('real IRQ70 three-way differs',case))
        values.append(rows[0])
    (out/'ownership-after.json').write_text(json.dumps(owner.verify_code_and_vector(),indent=2)+'\n')
    (out/'validation.json').write_text(json.dumps({'result':'PASS_ACTUAL_IRQ70_SOURCE_BODY_RETI_ORIGINAL_C_MOVED','three_way_cases':len(values),'case_records':values,'ROM_vector_output_or_active_frame_never_patched':True,'actual_device_factor_and_CPU_vector_logged':True,'physical_silicon_or_IRQ42_chain_complete':False,'full_system_complete':False},indent=2)+'\n')
finally:
    cleanup=[]
    for h in reversed(observers):
        try:h.close()
        except BaseException as e:cleanup.append({'observer_error':repr(e)})
    for i,g in reversed(list(enumerate(guests))):
        row={'role':i,'PID':g.process.pid,'poll_before':g.process.poll()}
        try:g.close()
        except BaseException as e:row['close_error']=repr(e)
        row['poll_after_wait']=g.process.poll();cleanup.append(row)
    (out/'owned-process-cleanup.json').write_text(json.dumps(cleanup,indent=2)+'\n')
