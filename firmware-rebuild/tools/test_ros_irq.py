"""Real IRQ/callback ABI oracle, with no context/timer/queue traps.

Synthetic saved IRQ registers and callback records are inputs. A separately
compiled test callback records entry registers/SP and finishes through the
actual ret_tmr. Ordinary IRQ exit and scheduling execute real CPU restores.
Inactive CALL scratch is excluded; live frames, all TCB/global/record bytes,
restored registers and callback observations compare exactly.
"""
import collections,hashlib,json,random,struct,subprocess
from pathlib import Path
from test_c_recovery import ROOT,config,STOP
from c33_link_relocations import repair
from c33_assembly import sha
BASE=0x2740000;SIZE=0x5000;G=0x2319df8;GS=0x300;STACK=BASE+0x4800
SAVE=BASE+0x2000;MARK=BASE+0x3800;PROBE=0x27c0000
TASKS=[BASE+0x100,BASE+0x200];CBS=[BASE+0x800+i*0x80 for i in range(5)]
TIMEQ=0x2319e60;PENDQ=0x2319e68;CURRENT=G;CURRENT_CB=G+4;DEPTH=G+8;STATUS=G+9;PENDING=G+10;IRQ_SP=G+20;READY=G+32
def w(v):return struct.pack('<I',v&0xffffffff)
def build_probe(directory,ret_tmr,address=PROBE):
    directory=Path(directory);directory.mkdir(parents=True,exist_ok=True)
    source=ROOT/'firmware-rebuild/tests/fixtures/irq_callback_probe.c';tc=config.TOOLCHAIN
    obj=directory/'probe.o';script=directory/'probe.ld';elf=directory/'probe.elf';binary=directory/'probe.bin'
    subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-c',str(source),'-o',str(obj)],check=True)
    script.write_text(f'ENTRY(irq_callback_probe)\nSECTIONS {{ . = {address}; .probe : {{ *(.probe) }} /DISCARD/ : {{ *(.comment*) *(.note*) *(.llvm_addrsig) }} }}\nprobe_ret_tmr = {ret_tmr};\n')
    subprocess.run([str(tc/'ld.lld.exe'),'--emit-relocs','-T',str(script),str(obj),'-o',str(elf)],check=True);repair(elf)
    subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True)
    return binary,{'source_sha256':sha(source),'binary_sha256':sha(binary),'address':hex(address),'part_of_firmware':False}
def exercise(guests,lookup,out,only=None):
    names={'native_ros_callback_insert','native_ros_ret_int','native_ros_ret_tmr'}
    if only and not only&names:return {'per_function':{},'cases':[],'scope':{}}
    source=ROOT/'firmware-rebuild/tests/fixtures/irq_callback_probe.c';probe_dir=out/'IRQ-probe';probe_dir.mkdir(exist_ok=True)
    obj=probe_dir/'probe.o';tc=config.TOOLCHAIN
    subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-c',str(source),'-o',str(obj)],check=True)
    binaries=[]
    for index,g in enumerate(guests):
        script=probe_dir/f'probe-{index}.ld';elf=script.with_suffix('.elf');binary=script.with_suffix('.bin')
        script.write_text(f'ENTRY(irq_callback_probe)\nSECTIONS {{ . = {PROBE}; .probe : {{ *(.probe) }} /DISCARD/ : {{ *(.comment*) *(.note*) *(.llvm_addrsig) }} }}\nprobe_ret_tmr = {lookup[index]["native_ros_ret_tmr"]};\n')
        subprocess.run([str(tc/'ld.lld.exe'),'--emit-relocs','-T',str(script),str(obj),'-o',str(elf)],check=True);repair(elf)
        subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True)
        g.remote.write(PROBE,binary.read_bytes());binaries.append(sha(binary))
    rng=random.Random(9288122);counts=collections.Counter();records=[]
    def one(short,flags=None,enabled=None,pending_nodes=(),timed_nodes=(),period=(0,7),clock=(3,100),
            depth=1,status=4,pending=0,current=True,target=None,fix=(),label=''):
        name='native_ros_'+short
        if only and name not in only:return
        flags=flags or{};enabled=enabled or{}
        arena=bytearray(rng.getrandbits(8)for _ in range(SIZE));glob=bytearray(rng.getrandbits(8)for _ in range(GS))
        def put(a,b):
            raw,start=(arena,BASE)if BASE<=a<BASE+SIZE else(glob,G)
            assert start<=a<=start+len(raw)-len(b),(hex(a),len(b))
            raw[a-start:a-start+len(b)]=b
        def ring(head,nodes):
            chain=[head]+list(nodes)
            for i,n in enumerate(chain):put(n,w(chain[(i+1)%len(chain)])+w(chain[i-1]))
        for t in TASKS:ring(t,[]);ring(t+8,[]);put(t+16,w(BASE+0x3000));put(t+62,b'\x00\x01')
        for i,n in enumerate(CBS):
            ring(n,[]);put(n+8,w(PROBE));put(n+12,w(enabled.get(i,1)));put(n+20,w(period[1]));put(n+24,struct.pack('<H',period[0]))
            put(n+28,w(100+10*i));put(n+32,struct.pack('<h',3));put(n+34,bytes([flags.get(i,0)]))
        for i in range(8):ring(READY+i*8,[])
        put(READY+8*8,w(0xffffffff));ring(READY+7*8,[TASKS[0]]if current else[])
        if target is not None:ring(READY,[TASKS[1]])
        put(CURRENT,w(TASKS[0]if current else 0));put(CURRENT_CB,w(CBS[0]));put(DEPTH,bytes([depth,status,pending]))
        put(G+12,struct.pack('<H',clock[0]));put(G+16,w(clock[1]));put(IRQ_SP,w(SAVE));ring(TIMEQ,[CBS[i]for i in timed_nodes]);ring(PENDQ,[CBS[i]for i in pending_nodes])
        put(MARK,bytes(24))
        saved_regs=[0x98765432^i*0x02020202 for i in range(15)]+[0];lo=0x76543210;hi=0xfedcba98
        put(SAVE,struct.pack('<17I',hi,lo,*saved_regs[:15]));put(STACK,w(0x10)+w(STOP));put(STACK-4,w(0x27ff000))
        target_regs=[0xabcdef01^i*0x03030303 for i in range(16)];target_regs[15]=0
        if target is not None:
            put(TASKS[1]+62,bytes([target,1]))
            frame=[hi,lo,*target_regs,0x710,STOP]if target&1 else[0x13572468,*target_regs[:4],0x710,STOP]
            put(BASE+0x3000,struct.pack('<'+'I'*len(frame),*frame))
        for a,b in fix:put(a,b)
        results=[]
        for index,g in enumerate(guests):
            r=g.remote;r.write(BASE,arena);r.write(G,glob)
            if short=='callback_insert':
                value,events=g.run(lookup[index][name],[CBS[0]],psr=0x71f)
                registers=[value];live=b''
            else:
                v=[0x13579bdf^i*0x01010101 for i in range(21)];v[15]=0;v[16]=lookup[index][name];v[17]=0x10;v[18]=STACK-4;r.setregs(v)
                response=r.command('c');assert response.startswith(('T05','S05')),response
                after=r.regs();assert after[16]==STOP,(name,label,index,list(map(hex,after)))
                expected=target_regs if target is not None and target&1 else(saved_regs if target is None else None)
                if expected is not None:assert after[:16]==expected,(name,label,index,'register restore',list(map(hex,after)))
                elif target is not None:assert after[:4]==target_regs[:4]and after[4]==0x13572468 and after[15]==0
                assert after[17]==(0x710 if target is not None else 0x10)
                assert after[18]==(BASE+0x3000+(80 if target&1 else 28)if target is not None else STACK+8)
                if target is None or target&1:assert after[19:21]==[lo,hi]
                registers=after[:16]+after[17:21]if expected is not None else after[:5]+[after[15],after[17],after[18]]
                # Source frame is live after a rescheduling interrupt only.
                live=r.read(STACK-72,80)if status&3==0 and pending&1 and current and depth==1 else r.read(STACK,8)
            assert r.read(STACK-0x180,64)==arena[STACK-0x180-BASE:STACK-0x140-BASE]
            results.append({'registers':registers,'TCBs_records_and_saved_IRQ':r.read(BASE,0x2200).hex(),
                'globals':r.read(G,GS).hex(),'probe':r.read(MARK,24).hex(),'live_frame':live.hex(),'target_frame':r.read(BASE+0x3000,80).hex()})
        if any(result!=results[0]for result in results[1:]):
            (out/'IRQ-first-difference.json').write_text(json.dumps({'name':name,'label':label,'flags':flags,'depth':depth,
                'status':status,'pending':pending,'period':period,'clock':clock,'results':results},indent=2)+'\n')
            raise AssertionError(name+' '+label+'; see IRQ-first-difference.json')
        counts[name]+=1;records.append({'function':name,'label':label,'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
    keys=[(-32768,0),(-1,0xffffffff),(0,0),(3,100),(3,120),(32767,0xffffffff)]
    for epoch,tick in keys:
        for count in [0,1,3]:
            fix=[(CBS[0]+32,struct.pack('<h',epoch)),(CBS[0]+28,w(tick))]
            for i,(e,t)in enumerate(keys[:count],1):fix.extend([(CBS[i]+32,struct.pack('<h',e)),(CBS[i]+28,w(t))])
            one('callback_insert',timed_nodes=list(range(1,count+1)),fix=fix,label=f'insert-{epoch}-{tick}-{count}')
    for depth in [0,1,2,255]:
        for status in [0,1,2,3,4,5,7,0xff]:
            for pending in [0,1,0xa4,0xff]:
                one('ret_int',depth=depth,status=status,pending=pending,label=f'IRQ-exit-{depth}-{status}-{pending}')
    for target in [0,1,2,3,0xff]:
        for current in [False,True]:
            one('ret_int',pending=1,current=current,target=target,label=f'IRQ-reschedule-{current}-{target}')
    for flags in [0,1,2,3,0x81,0xff]:
        for period in [(0,7),(2,0),(2,0x7fffffff),(0xffff,7)]:
            for clock in [(3,100),(3,0xfffffffe),(0xffff,0xffffffff)]:
                # flag 2 means callback was reconfigured; keep it out of pending.
                nodes=[0]if not flags&2 else[]
                one('ret_tmr',flags={0:flags},pending_nodes=nodes,timed_nodes=[1,2,3],period=period,clock=clock,
                    label=f'timer-complete-{flags}-{period}-{clock}')
    for short in ['ret_int','ret_tmr']:
        for flags in [0,1,0x80,0x81]:
            for enabled in [0,1,0xffffffff]:
                nodes=[1,2,3]if short=='ret_int'else[0,1,2,3]
                one(short,flags={1:flags,2:1,3:0},enabled={1:enabled,2:0},pending_nodes=nodes,
                    label=f'callback-chain-{short}-{flags}-{enabled}')
    for depth in [0,2,255]:
        one('ret_tmr',depth=depth,pending_nodes=[0,1],label=f'callback-depth-register-{depth}')
    scope={'description':__doc__,'context_switch_fixtures':False,'queue_or_timer_traps':False,
        'callback_test_code':{'source_sha256':sha(source),'binary_sha256':binaries,'part_of_firmware':False},
        'actual_RETI_callback_entry_and_ret_tmr_exit':True,'restored_IRQ_registers_ALR_AHR_SP_PSR_checked':True,
        'period_epoch_carry_factory_quirk_preserved':True,'physical_device':False}
    return {'per_function':counts,'cases':records,'scope':scope}
