"""Complete CBI/status and remaining4sense family; actual recovered C chains.
Legal internal CBI mode is a stated RAM precondition; factory9288S advertises
BOT only. All14sense/request-sense, actual ADSC/EP0/SCSI/poll/BOT/USBIRQ run.
Only device MMIO/FIFO/source events and3HALT wake are explicit boundaries.
Still-invalid post-HALT table indices are excluded after a checked prefix.
No host enumeration/wire/physical DMA/NAND/GUI/device acceptance claim.
"""
import collections,gzip,hashlib,json,random,struct,re
from test_c_recovery import ROOT,config,STACK,STOP
from test_system_c import RET
from native_flow import Image
from build_system_c import immediate_value
_OP=None
FAMILY_FUNCTIONS=('native_usb_cbi_step', 'native_usb_cbi_status_start', 'native_usb_cbi_status_wait', 'native_usb_sense_03_02', 'native_usb_sense_03_11', 'native_usb_sense_04_00', 'native_usb_sense_04_08_03')
VOID_CONTRACTS=FAMILY_FUNCTIONS
EXPECTED_COUNTS={'exercise': {'cases': 1648, 'function_calls': 1648}, 'exercise_CBI_sequences': {'cases': 5, 'function_calls': 427}, 'exercise_CBI_captured_index': {'cases': 4, 'function_calls': 4}}
EXTRA_EXERCISES=('exercise_CBI_sequences', 'exercise_CBI_captured_index')
DEV=0x2308c00;RAM=0x2308800;RAMSIZE=0x10f00;REG=0x27a0000;REGSIZE=0x9000;BOT=0x2318dcc;DATA=BOT+36;STORAGE=0x2268200;FSBUF=0x27b8000;FSBUFSIZE=0x3000
G=0x2319d00;GS=0xa00;CURRENT=0x2319df8;DEPTH=0x2319e00;STATUS=DEPTH+1;PENDING=DEPTH+2;TIMER=0x2319e10;READY=0x2319e18;FLAGS=0x2319f1c;MAIL=0x2319e64
TASKS=[0x231a2c8+72*i for i in range(9)];SELF=TASKS[3];OTHER=TASKS[1];UI=0x2391880;APP=0x238f168;IRQ_SAMPLES=0x2319608
OTHERSTOP=0x27ff080;OTHERFRAME=0x27dc000
CLIENTSP=0x27de000;CLIENTSTOP=0x27ff0a0;CLIENTOUT=CLIENTSP+0x100
PROBE=0x27c0000;TOP=0x2292280
class UsbBus:
    def __init__(self,remote,fifo_input=None,trace_dma=False,controller=False):
        global _OP
        if _OP is None:
            with gzip.open(ROOT/'firmware-rebuild/build/baseline/opcode-map.json.gz','rt')as f:_OP=json.load(f)['entries']
        self.r=remote;self.shadow=bytearray(remote.read(0x1000000,256));self.operations=[];self.input=list(fifo_input or[]);self.used=0;self.last_regs=None;self.last_pc=None
        self.windows=[(0x1000000,self.shadow)]
        self.controller=controller;self.fifos=[list(fifo_input or[])]+[[]for _ in range(4)];self.descriptors=bytearray(4096);self.latch=[None,None]
        self.fault_read=None;self.read_sequences={};self.interrupt_hierarchy=True;self.itc_reset_only=True
        if trace_dma:self.windows.append((0x27a0000,bytearray(remote.read(0x27a0000,0x9000))))
    def start(self):
        # This QEMU reports the watch range's start. One-byte USB watches give
        # the exact port even when a load overwrites its pointer GPR. They are
        # installed once per private guest; no instruction is skipped/replayed.
        ranges=([(0x1000000+i,1)for i in range(256)]+[(base,len(memory))for base,memory in self.windows[1:]])if self.controller else[(base,len(memory))for base,memory in self.windows]
        previous=getattr(self.r,'_usb_task_watch_ranges',None)
        if previous is None:
            for base,size in ranges:assert self.r.command(f'Z4,{base:x},{size:x}')=='OK'
            self.r._usb_task_watch_ranges=ranges
        else:assert previous==ranges
    def finish(self):
        # Watches belong to this isolated guest and are removed when it closes.
        pass
    def store_effect(self,address,value,width,memory,index):
        old=int.from_bytes(memory[index:index+width],'little');actual=self.r.read(address,width)
        p=address-0x1000000
        if self.controller and width==1 and 0<=p<256:
            if p==2:
                # EPrIntStat is read-only (VI-2-39), not W1C storage.
                actual=bytes([old]);self.r.write(address,actual)
            elif p in [0x25,0x26]:
                if p==0x25:
                    if value&32:self.fifos=[[]for _ in range(5)]
                    if value&1:self.fifos[0]=[]
                    if value&128:
                        for q in [0x3a,0x3b,0x40,0x41,0x42,0x43]:self.set_port(q,self.shadow[q]|2)
                    if value&64:
                        for q in [0x40,0x41,0x42,0x43]:self.set_port(q,self.shadow[q]|1)
                else:
                    for i in range(4):
                        if value&(1<<i):self.fifos[i+1]=[]
                actual=b'\0';self.r.write(address,actual)
            elif p==0x83 and self.shadow[0x82]&2:
                self.fifos[self.fifo_id(self.shadow[0x81])].append(value)
            elif p==0x8f:
                at=(self.shadow[0x88]<<8)|self.shadow[0x89];assert at<len(self.descriptors)
                self.descriptors[at]=value;at+=1;self.set_port(0x88,at>>8);self.set_port(0x89,at&255)
            elif p in [0x3a,0x3b,0x40,0x41,0x42,0x43]:
                toggle=old&16
                if value&8:toggle=16
                if value&4:toggle=0
                actual=bytes([(value&~0x1c)|toggle]);self.r.write(address,actual)
            elif p==0x39:
                if value&1:
                    size=(self.shadow[0x8a]<<8)|self.shadow[0x8b]
                    if size and size<self.shadow[0x3f]:self.set_port(0x3a,self.shadow[0x3a]|64)
                actual=bytes([value&128]);self.r.write(address,actual)
            elif p==0x92:
                # DMA_Running/PDREQ/PDACK are status; Go/Stop/CounterClr are
                # write-only commands. Stop completion is an explicit,
                # immediate hardware boundary in this controller-only suite.
                status=old&0xe0
                if value&2:status&=0x7f
                if value&8 and not old&128:
                    for q in range(0x9c,0xa0):self.set_port(q,0)
                if value&1:status|=128
                actual=bytes([status]);self.r.write(address,actual)
        if width==1 and address in [0x40285,0x402a9]and self.itc_reset_only:
            actual=bytes([old&~value&255]);self.r.write(address,actual)
        if width==1 and address-0x1000000 in {0,1,3,4,7,8,9,10,11}:
            # Pinned QEMU exposes flat register storage. Model the independent
            # project hardware fixture's status W1C after observing write intent.
            assert actual==bytes([value&255]),('QEMU status-register behavior changed',hex(address),actual,value)
            actual=bytes([old&~value&(1 if p==0 and self.interrupt_hierarchy else 255)]);self.r.write(address,actual)
        memory[index:index+width]=actual
    @staticmethod
    def fifo_id(join):return 4 if join&8 else 3 if join&4 else 2 if join&2 else 1 if join&1 else 0
    def set_port(self,p,value):self.shadow[p]=value&255;self.r.write(0x1000000+p,bytes([value&255]))
    def read_effect(self,address,value):
        p=address-0x1000000
        if self.controller:
            if p in self.read_sequences:
                queue=self.read_sequences[p];assert queue,('hardware read sequence exhausted',hex(p));value=queue.pop(0);self.set_port(p,value)
            if self.interrupt_hierarchy and p in [0,2]:
                epr=sum((1<<i)for i in range(4)if self.shadow[8+i]&self.shadow[0x18+i])
                if p==2:value=epr
                else:
                    value=self.shadow[0]&1
                    for source,enable,bit in [(1,0x11,7),(3,0x13,5),(4,0x14,4),(7,0x17,1)]:
                        if self.shadow[source]&self.shadow[enable]:value|=1<<bit
                    if epr&self.shadow[0x12]:value|=64
                self.set_port(p,value)
            if p in [0x84,0x86]:
                pair=int(p==0x86);id=self.fifo_id(self.shadow[0x81 if pair else 0x80]);size=len(self.fifos[id]);size=(64 if id==0 else 1024)-size if pair else size
                self.latch[pair]=size;value=size>>8
            elif p in [0x85,0x87]:
                pair=int(p==0x87);assert self.latch[pair]is not None,'remain LOW without HIGH';value=self.latch[pair]&255;self.latch[pair]=None
            elif p==0x83 and self.shadow[0x82]&1:
                fifo=self.fifos[self.fifo_id(self.shadow[0x80])];assert fifo,'empty FIFO read';value=fifo.pop(0);self.used+=1
            if self.fault_read and p==self.fault_read[0]:value^=self.fault_read[1]
        return value
    def after(self,registers,response=None):
        # QEMU stops AFTER the access and reports nextPC, as separately proved.
        # Do not single-step or skip any original/C business instruction.
        r=self.r;pc=registers[16];image=Image(r.read(pc-128,144),pc-128,pc-128,pc+16,_OP);ins=image.previous(pc)
        assert ins is not None,hex(pc)
        word=ins.word;base=(word>>4)&15;value_register=word&15
        offset=ins.ext[0]if len(ins.ext)==1 else(ins.ext[0]<<13)|ins.ext[1]if ins.ext else 0
        kind=word&0xff00
        assert kind in [0x2000,0x2400,0x3000,0x3400,0x3c00,0xb000,0xac00,0xa800],(hex(pc),ins.text,ins.ext)
        address=(registers[base]+offset)&0xffffffff
        needs_recovery=kind in [0x2000,0x2400,0x3000]and base==value_register
        exact=re.search(r'awatch:([0-9a-fA-F]+);',response or'')
        if needs_recovery and self.controller and exact and 0x1000000<=int(exact.group(1),16)<0x1000100:
            address=int(exact.group(1),16);needs_recovery=False
        if needs_recovery:
            # The executed load overwrote its own pointer register. Recover
            # only straight-line LI/MOV/ADD/SUB address construction, with a
            # backwards register-value map. Never guess a matching word.
            known=list(registers[:16]);known[base]=None;wanted=base;delta=offset;at=ins.address;address=None
            if self.last_regs is not None and self.last_pc<=at:
                # Reuse the actual earlier CPU value only after proving no
                # intervening instruction can change that pointer register.
                cursor=at;unchanged=True;adjustment=0
                while cursor>self.last_pc:
                    prior=image.previous(cursor)
                    if prior is None:unchanged=False;break
                    store='['in prior.text and'['in prior.text.split(',',1)[0]
                    writes=prior.base in ['ld.w','ld.ub','ld.uh','ld.b','ld.h','add','sub','and','or','xor','not','sll','srl','sra']and not store
                    if writes and(prior.word&15)==base:
                        if 0x6000<=prior.word<0x6800:
                            amount=(prior.word>>4)&63
                            for j,e in enumerate(reversed(prior.ext)):amount|=e<<(6+13*j)
                            adjustment+=amount if prior.word<0x6400 else-amount
                        else:unchanged=False;break
                    if prior.base in ['call','call.d','reti']or(prior.base=='popn'and base<=prior.word&15):
                        unchanged=False;break
                    # A RET in an unexecuted early-return arm cannot alter a
                    # GPR. Prove all intervening branch destinations remain in
                    # this closed interval, so no hidden outside CALL path can
                    # have changed the address register.
                    if prior.relative and not self.last_pc<=prior.target<=at:
                        # Early-return target is outside this address interval.
                        # Its basic block must end at RET without any CALL or
                        # further branch; that arm cannot reach this load.
                        exit_image=Image(r.read(prior.target,96),prior.target,prior.target,prior.target+96,_OP)
                        cursor0=prior.target;exit_only=False
                        for _ in range(16):
                            arm=exit_image.decode(cursor0)
                            if arm.base in ['ret','ret.d']:exit_only=True;break
                            if arm.relative or arm.base in ['call','call.d','reti']:break
                            cursor0=arm.end
                        if not exit_only:unchanged=False;break
                    cursor=prior.address
                if unchanged and cursor==self.last_pc:address=(self.last_regs[base]+adjustment+offset)&0xffffffff
            for _ in range(40):
                if address is not None:break
                previous=image.previous(at)
                if previous is None:break
                word0=previous.word;dst=word0&15;src=(word0>>4)&15;mnemonic=previous.base
                is_store='['in previous.text and previous.text.split(',',1)[0].find('[')>=0
                writes=mnemonic in ['ld.w','ld.ub','ld.uh','ld.b','ld.h','add','sub','and','or','xor','not','sll','srl','sra']and not is_store
                constant=immediate_value(previous)
                magnitude=(word0>>4)&63
                for j,e in enumerate(reversed(previous.ext)):magnitude|=e<<(6+13*j)
                if writes and dst==wanted:
                    if constant is not None:address=(constant+delta)&0xffffffff;break
                    if word0&0xff00==0x2e00:
                        if known[src]is not None:address=(known[src]+delta)&0xffffffff;break
                        wanted=src
                    elif 0x6000<=word0<0x6800:delta+=(magnitude if word0<0x6400 else-magnitude)
                    else:break
                if writes:
                    if 0x6000<=word0<0x6800 and known[dst]is not None:known[dst]=(known[dst]+(-magnitude if word0<0x6400 else magnitude))&0xffffffff
                    else:known[dst]=None
                if previous.relative:break
                at=previous.address
            if address is None and self.controller and response:
                exact=re.search(r'awatch:([0-9a-fA-F]+);',response)
                if exact and 0x1000000<=int(exact.group(1),16)<0x1000100:address=int(exact.group(1),16)
            assert address is not None,(hex(pc),ins.text,'unresolved pre-load pointer construction')
        if response:
            match=re.search(r'awatch:([0-9a-fA-F]+);',response)
            # This QEMU reports the registered watch RANGE START, rather than
            # the actual access address. Validate membership; never use that
            # reported word as a guessed effective address.
            assert match and any(int(match.group(1),16)==origin and origin<=address<origin+size for origin,size in self.r._usb_task_watch_ranges),(hex(pc),ins.text,hex(address),response,'CPU watchpoint window mismatch')
        window=next(((origin,memory)for origin,memory in self.windows if origin<=address<origin+len(memory)),None)
        assert window is not None,(hex(pc),ins.text,hex(address),list(map(hex,registers)))
        origin,memory=window;index=address-origin;width=4 if kind in [0x3000,0x3c00]else 1;mask=(1<<(width*8))-1
        if kind in [0x2000,0x2400,0x3000]:
            value=registers[value_register]&mask
            if self.controller:
                value=self.read_effect(address,value);registers[value_register]=value|0xffffff00 if kind==0x2000 and value&0x80 else value;r.setregs(registers)
            elif address==0x1000083 and self.input:
                assert self.used<len(self.input),'FIFO fixture exhausted'
                value=self.input[self.used];self.used+=1
                registers[value_register]=value|0xffffff00 if kind==0x2000 and value&0x80 else value;r.setregs(registers)
            self.operations.append(['read',hex(address),value,width]);memory[index:index+width]=value.to_bytes(width,'little')
        elif kind==0xa800:
            value=r.read(address,1)[0];self.operations.append(['read',hex(address),value,1]);memory[index]=value
        elif kind in [0x3400,0x3c00]:
            value=registers[value_register]&mask;self.operations.append(['write',hex(address),value,width]);self.store_effect(address,value,width,memory,index)
        else:
            old=memory[index];new=old|(1<<value_register)if kind==0xb000 else old&~(1<<value_register)
            self.operations.extend([['read',hex(address),old,1],['write',hex(address),new&255,1]])
            self.store_effect(address,new&255,1,memory,index)
        assert len(self.operations)<100000
        self.last_regs=list(registers);self.last_pc=pc
    def event(self):
        if not self.controller:assert not self.input or self.used==len(self.input),('unused FIFO bytes',self.used,len(self.input))
        event={'kind':'MMIO-transactions','operations':self.operations,'FIFO_fixture_bytes_consumed':self.used,
            'policy':'Actual instructions execute; post-load FIFO bytes and status W1C effects are explicit bus fixtures. Every read/write value, width and order is compared; optional DMA register fixture is watched too.'}
        if self.controller:event.update({'fifo_contents':self.fifos,'descriptor_SRAM':self.descriptors.hex(),'controller_register_effects':True})
        return event

def w(v):return struct.pack('<I',v&0xffffffff)

def h(v):return struct.pack('<H',v&65535)

def u32(r,a):return struct.unpack('<I',r.read(a,4))[0]

def invoke(g,address,args,handlers,observers,bus,irq=False,saved_psr=0x71f,terminal=None):
    r=g.remote;v=[0x13579bdf^i*0x01010101 for i in range(21)];v[6:10]=list(args[:4])+[0]*(4-len(args[:4]));v[15]=0;v[16]=address;v[17]=0x700 if irq else 0x10;v[18]=STACK
    r.write(STACK,(w(saved_psr)+w(STOP))if irq else w(STOP)+b''.join(w(x)for x in args[4:]));r.write(RET,bytes.fromhex('4006'));r.setregs(v);active=set(handlers)|set(observers);events=[]
    if terminal:active.add(terminal)
    for pc in active:assert r.command(f'Z0,{pc:x},2')=='OK'
    bus.start()
    try:
        while True:
            answer=r.command('c');assert answer.startswith(('T05','S05')),answer;after=r.regs();pc=after[16]
            if'awatch:'in answer:bus.after(after,answer);continue
            if pc==STOP or pc==terminal:break
            if pc in observers:
                event=observers[pc](r,after);events.append(event)
                if event.get('remove_breakpoint',True):assert r.command(f'z0,{pc:x},2')=='OK';active.remove(pc)
                continue
            assert pc in handlers,(hex(address),hex(pc),answer)
            value,event=handlers[pc](r,after);events.append(event)
            if pc==_cpu3_halt_target(r):_run_three_halts(r,pc,_cpu3_irq_target(r),bus)
            else:after[4]=value&0xffffffff;after[16]=RET;r.setregs(after)
        if terminal:assert pc==terminal
        elif irq:
            assert after[:16]==v[:16]and after[19:21]==v[19:21]and after[17]==saved_psr and after[18]==STACK+8,('fullIRQ restore',list(map(hex,after)))
        else:assert after[:4]==v[:4]and after[15]==0 and after[18]==STACK+4,('callee-save/SP',hex(address),list(map(hex,after)))
        events.append(bus.event());return None if irq or address in g.void_entries else after[4],events,after[17]&16,after
    finally:
        bus.finish()
        for pc in active:assert r.command(f'z0,{pc:x},2')=='OK'

def make_fixture(rng):
    ram = bytearray((rng.getrandbits(8) for _ in range(RAMSIZE)))
    glob = bytearray(GS)
    ports = bytearray(256)
    reg = bytes((rng.getrandbits(8) for _ in range(REGSIZE)))
    ui = bytearray(128)

    def put(a, b):
        data, base = (ram, RAM) if RAM <= a < RAM + RAMSIZE else (glob, G) if G <= a < G + GS else (ui, UI)
        assert base <= a <= base + len(data) - len(b), (hex(a), len(b))
        data[a - base:a - base + len(b)] = b

    def ring(head, nodes):
        chain = [head] + list(nodes)
        for i, n in enumerate(chain):
            put(n, w(chain[(i + 1) % len(chain)]) + w(chain[i - 1]))
    for o, v in [(49, 8), (50, 2), (51, 2), (52, 2), (53, 0), (54, 0), (56, 0), (60, 0), (61, 1), (84, 2), (104, 0), (105, 0), (118, 0), (380, 0), (381, 0), (382, 0), (383, 0), (385, 64)]:
        put(DEV + o, bytes([v]))
    for o in range(16, 49, 4):
        put(DEV + o, b'\x00')
    put(DEV + 12, w(REG))
    put(DEV + 8, w(0))
    put(DEV + 80, w(0))
    put(DEV + 108, w(DATA))
    put(DEV + 112, h(0) + h(0) + h(0))
    put(DEV + 100, bytes.fromhex('810283'))
    put(DEV + 386, h(64) + h(64) + h(2))
    put(BOT, w(DEV + 460) + w(65536) + w(512) + w(DATA) + w(0) * 3)
    put(BOT + 28, bytes(8))
    put(BOT + 2084, w(0) + w(35969132) + w(35969168) + bytes([12, 0, 0, 0]))
    put(DEV - 352, w(0))
    put(DEV - 32, w(0))
    put(DEV - 8, w(826366246))
    put(36735606, h(1) + h(10))
    put(36735612, h(512))
    put(36735616, w(8192))
    put(36735620, w(20))
    for i in range(8):
        put(36735728 + 20 * i, h(0) + h(0) + w(20 + i) + w(FSBUF + i * 512) + w(0) + w(0))
        put(36735044 + 20 * i, h(0) + h(0) + w(100 + i) + w(FSBUF + (8 + i) * 512) + w(0) + w(0))
    for i in range(4):
        put(36735664 + 16 * i, h(0) + h(2 + i) + w(FSBUF + (16 + i) * 512) + w(0) + w(0))
    ports[34] = 1
    ports[48:56] = bytes.fromhex('8008000000000100')
    ports[63] = 64
    for p in [16, 17, 18, 19, 20, 23, 24, 25, 26, 27]:
        ports[p] = 255
    for t in TASKS:
        ring(t, [])
        ring(t + 8, [])
        put(t + 16, w(41807872))
        put(t + 60, bytes([3, 3, 0, 1]))
        put(t + 68, w(1808))
    for priority in range(8):
        ring(READY + priority * 8, [])
    put(READY + 64, w(4294967295))
    ring(READY + 3 * 8, [SELF])
    ring(TIMER, [])
    ring(36806240, [])
    ring(36806248, [])
    for i in range(1, 9):
        ring(FLAGS + 20 * i, [])
        ring(MAIL + 12 * i, [])
        put(MAIL + 12 * i + 8, w(0))
    put(CURRENT, w(SELF))
    put(DEPTH, bytes(4))
    put(36806148, h(3))
    put(36806152, w(100))
    put(UI + 88, w(0))
    put(UI + 108, b'\x00')
    return (ram, glob, ports, reg, ui)

def _exercise(guests,lookup,out,quick=False):
    rng=random.Random(9288620);counts=collections.Counter();records=[]
    def one(name,fix=(),label='',resume_state=None,prefix=False):
        ram,glob,ports,reg,ui=make_fixture(rng);results=[]
        for index,g in enumerate(guests):
            r=g.remote;r.write(RAM,ram);r.write(G,glob);r.write(REG,reg);r.write(STORAGE,bytes(128));r.write(UI,ui);r.write(APP,w(0));r.write(IRQ_SAMPLES,bytes(36));r.write(0x1000000,ports);r.write(0x40200,bytes(256));r.write(0x300f20,bytes(32));r.write(FSBUF,bytes(FSBUFSIZE))
            for at,data in fix:r.write(at,data)
            bus=UsbBus(r,[],True,True);bus.windows.extend([(0x40200,bytearray(r.read(0x40200,256))),(0x300f20,bytearray(r.read(0x300f20,32)))])
            def wake_cpu(remote,regs):
                code=regs[6];assert code in[3,4]
                if code==3:assert resume_state in[0,1];remote.write(DEV+0x34,bytes([resume_state]))
                return 0,{'kind':'CPU-three-HALT-resume-boundary','caller_code':code,'external_state_at_wake':resume_state if code==3 else None,'CBI_algorithm_not_replaced':True}
            try:
                value,events,ie,regs=invoke(g,lookup[index][name],[],{}if prefix else{_cpu3_halt_target(r):wake_cpu},{},bus,terminal=_cpu3_halt_target(r) if prefix else None)
                if prefix:assert regs[6]==3;events.insert(0,{'kind':'stopped_before_CPU_HALT','caller_code':3,'no_out_of_table_execution_claim':True})
                results.append({'return':value,'events':events,'IE':ie,'RAM':r.read(RAM,RAMSIZE).hex(),'ROS':r.read(G,GS).hex(),'register_fixture':r.read(REG,REGSIZE).hex(),'ports':r.read(0x1000000,256).hex(),'FIFO':list(map(bytes.hex,map(bytes,bus.fifos)))})
            except BaseException as error:
                (out/'CPU-first-failure.json').write_text(json.dumps({'name':name,'label':label,'implementation':index,'error':repr(error)},indent=2)+'\n');raise
        if any(x!=results[0]for x in results[1:]):
            (out/'first-difference.json').write_text(json.dumps({'function':name,'label':label,'fix':[(hex(a),b.hex())for a,b in fix],'results':results},indent=2)+'\n');raise AssertionError('CBI '+name+' '+label+' differs')
        counts[name]+=1;records.append({'function':name,'label':label,'CPU_HALT_prefix_only':prefix,'CPU_events':[e for e in events if e.get('kind','').startswith('CPU-')],'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
        if len(records)%100==0:print('CBI threeway PASS',len(records),flush=True)
        return results[0]
    for name in ['native_usb_cbi_step','native_usb_cbi_status_start','native_usb_cbi_status_wait','native_usb_sense_03_02','native_usb_sense_03_11','native_usb_sense_04_00','native_usb_sense_04_08_03']:
        one(name,[(DEV+0x34,b'\0'),(DEV+0x36,b'\x02'),(DEV+0x17f,b'\0')],label='entry-'+name)
    if quick:return {'cases':records,'per_function':dict(counts)}
    for status in range(256):
        result=one('native_usb_cbi_status_start',[(DEV+0x36,b'\x02'),(DEV+0x4c,bytes([status]))],label=f'all-status-byte-{status}')
        assert result['FIFO'][3]==bytes([0,status]).hex()
    for phase in[0,1,3,255]:
        for status in[0,1,2,255]:
            one('native_usb_cbi_status_start',[(DEV+0x36,bytes([phase])),(DEV+0x4c,bytes([status]))],label=f'not-command-complete-{phase}-{status}')
    for retry in range(256):
        for source in[0,1,2]:
            one('native_usb_cbi_status_wait',[(DEV+0x36,b'\x02'),(DEV+0x34,b'\x01'),(DEV+0x17f,b'\0'),(DEV+0x79,bytes([retry])),(0x1000008,bytes([8 if source==1 else 0])),(0x1000009,bytes([4 if source==2 else 0]))],label=f'all-retry-byte-{retry}-source-{source}')
    for event in range(256):
        one('native_usb_cbi_status_wait',[(DEV+0x36,b'\x02'),(DEV+0x34,b'\x01'),(DEV+0x17f,bytes([event])),(0x1000042,b'\0')],label=f'all-event-byte-{event}')
    for state in[0,1]:
        for phase in[0,1,2,3,255]:
            for event in[0,4,6,255]:
                for sources in range(4):
                    for stall in[0,1]:
                        one('native_usb_cbi_step',[(DEV+0x34,bytes([state])),(DEV+0x36,bytes([phase])),(DEV+0x17f,bytes([event])),(DEV+0x79,b'\x02'),(0x1000008,bytes([8 if sources&1 else 0])),(0x1000009,bytes([4 if sources&2 else 0])),(0x1000042,bytes([stall]))],label=f'dispatch-{state}-{phase}-{event}-{sources}-{stall}')
    for state in[2,3,127,255]:
        one('native_usb_cbi_step',[(DEV+0x34,bytes([state]))],prefix=True,label=f'invalid-state-{state}-HALT-prefix')
        for resumed in[0,1]:
            for phase in[0,2]:
                one('native_usb_cbi_step',[(DEV+0x34,bytes([state])),(DEV+0x36,bytes([phase])),(DEV+0x17f,b'\0')],resume_state=resumed,label=f'guard-HALT-reload-{state}-to-{resumed}-phase-{phase}')
    for state in[0,1,2,3,255]:
        one('native_usb_poll_endpoints',[(DEV+0x34,bytes([state])),(DEV+0x36,b'\x02'),(DEV+0x17f,b'\x04')],label=f'actual-C-poll-CBI-gate-{state}')
    return {'cases':records,'per_function':dict(counts)}

def _exercise_CBI_sequences(guests,lookup,out):
    records=[];counts=collections.Counter()
    for label in ['inquiry','illegal-command-then-request-sense','retry-phase-error','bus-reset-inflight','all14-sense-status-and-request-sense']:
        ram,glob,ports,reg,ui=make_fixture(random.Random(92886203));results=[]
        for index,g in enumerate(guests):
            r=g.remote;r.write(RAM,ram);r.write(G,glob);r.write(REG,reg);r.write(STORAGE,bytes(128));r.write(UI,ui);r.write(APP,w(0));r.write(IRQ_SAMPLES,bytes(36));r.write(0x1000000,ports);r.write(0x40200,bytes(256));r.write(0x300f20,bytes(32));r.write(FSBUF,bytes(FSBUFSIZE));r.write(DEV+0x69,b'\x01');r.write(DEV+0x54,b'\x02');r.write(DEV+0x32,b'\x02'*3);r.write(DEV+0x35,bytes(2));r.write(DEV+0x17c,bytes(4));r.write(DEV+0x79,b'\0')
            bus=UsbBus(r,[],True,True);bus.windows.extend([(0x40200,bytearray(r.read(0x40200,256))),(0x300f20,bytearray(r.read(0x300f20,32)))]);events=[];packets=[];calls=[]
            def call(name,irq=False):
                value,observed,_,regs=invoke(g,lookup[index][name],[],{},{},bus,irq=irq,saved_psr=0x71d)
                calls.append(name);events.append({'function':name,'return':value,'operations':observed});return value
            def irq_ack(port):
                bus.set_port(port,bus.shadow[port]|32);call('native_usb_irq',True);call('native_usb_decode_irq_flags')
            def drain(pipe,length,kind):
                data=bytes(bus.fifos[pipe]);assert len(data)==length,(label,index,kind,pipe,len(data),data.hex());bus.fifos[pipe]=[];packets.append({'kind':kind,'pipe':pipe,'bytes':data.hex()});return data
            def command(cdb,data_bytes,status):
                assert len(cdb)==12
                r.write(DEV+0x31,b'\0');bus.set_port(0x30,0x21);bus.set_port(0x31,0)
                for offset in[0x32,0x33,0x34,0x35,0x37]:bus.set_port(offset,0)
                bus.set_port(0x36,12);call('native_usb_ep0_setup');assert r.read(DEV+0x31,1)==b'\x04'
                bus.fifos[0]=list(cdb);events.append({'external-input':'ADSC-CDB-OUT-packet','bytes':cdb.hex()})
                call('native_usb_ep0_out_read');assert r.read(DEV+0x31,1)==b'\x05'and r.read(DEV+0x7c,12)==cdb
                call('native_usb_ep0_commit_out');assert r.read(DEV+0x1bc,12)==cdb and r.read(DEV+0x31,1)==b'\x06'
                call('native_usb_ep0_status_start');irq_ack(7);call('native_usb_ep0_status_wait');assert r.read(DEV+0x31,1)==b'\x08'
                call('native_usb_bot_step');call('native_usb_bot_step')
                if data_bytes:
                    call('native_usb_poll_endpoints');payload=drain(1,data_bytes,'SCSI-data-IN');irq_ack(8);call('native_usb_poll_endpoints')
                else:payload=b''
                call('native_usb_bot_step');assert r.read(DEV+0x34,1)==b'\0'and r.read(DEV+0x35,1)==b'\0'
                call('native_usb_poll_endpoints');assert r.read(DEV+0x34,1)==b'\x01'and bytes(bus.fifos[3])==bytes([0,status])
                return payload
            call('native_usb_bot_init');call('native_usb_test_ready');call('native_usb_test_ready')
            if label=='all14-sense-status-and-request-sense':
                helpers=[('native_usb_clear_sense',0,0,0),('native_usb_sense_03_02',3,2,0),('native_usb_sense_03_11',3,0x11,0),('native_usb_sense_04_00',4,0,0),('native_usb_sense_04_08_03',4,8,3),('native_usb_sense_length',5,0x1a,0),('native_usb_sense_opcode',5,0x20,0),('native_usb_sense_lba',5,0x21,0),('native_usb_sense_field',5,0x24,0),('native_usb_sense_lun',5,0x25,0),('native_usb_sense_parameter',5,0x26,0),('native_usb_sense_saving',5,0x39,0),('native_usb_sense_changed',6,0x28,0),('native_usb_sense_reset',6,0x29,0)]
                for helper,key,asc,ascq in helpers:
                    call(helper);r.write(DEV+0x36,b'\x02');r.write(DEV+0x34,b'\0');call('native_usb_poll_endpoints')
                    expected=0 if helper=='native_usb_clear_sense'else 1;assert bytes(bus.fifos[3])==bytes([0,expected]);drain(3,2,'CBI-'+helper);irq_ack(10);call('native_usb_poll_endpoints')
                    payload=command(bytes.fromhex('030000001200')+bytes(6),18,0);assert(payload[2],payload[12],payload[13])==(key,asc,ascq)
                    drain(3,2,'CBI-request-sense-after-'+helper);irq_ack(10);call('native_usb_poll_endpoints')
            elif label=='illegal-command-then-request-sense':
                command(bytes([255])+bytes(11),0,1);assert r.read(DEV+0x1c8,3)==bytes([5,0x20,0]);drain(3,2,'CBI-failed-status');irq_ack(10);call('native_usb_poll_endpoints');assert r.read(DEV+0x34,1)==b'\x02'
                payload=command(bytes.fromhex('030000001200')+bytes(6),18,0);assert payload[2]==5 and payload[12:14]==bytes([0x20,0]);drain(3,2,'CBI-request-sense-status');irq_ack(10);call('native_usb_poll_endpoints')
            else:
                payload=command(bytes.fromhex('120000002400')+bytes(6),36,0);assert payload[:2]==bytes([0,0])
                if label=='retry-phase-error':
                    for retry in[1,2,0]:
                        bus.set_port(8,bus.shadow[8]|8);call('native_usb_poll_endpoints');assert r.read(DEV+0x79,1)==bytes([retry])
                    assert r.read(DEV+0x34,1)==b'\0'and r.read(DEV+0x32,2)==b'\x03\x03'and r.read(DEV+0x4c,1)==b'\x02'and not bus.fifos[3]
                    call('native_usb_poll_endpoints');assert bytes(bus.fifos[3])==b'\0\x02';drain(3,2,'CBI-phase-error-resend');irq_ack(10);call('native_usb_poll_endpoints')
                elif label=='bus-reset-inflight':
                    # Reset is an external SIE source; actual IRQ decode and
                    # real bus_events/reset/cache-free init execute.
                    bus.set_port(1,bus.shadow[1]|32);call('native_usb_irq',True);call('native_usb_decode_irq_flags');call('native_usb_bus_events')
                    assert not any(bus.fifos)and r.read(DEV+0x32,3)==b'\x02'*3 and r.read(DEV+0x54,1)==b'\0'
                else:drain(3,2,'CBI-good-status');irq_ack(10);call('native_usb_poll_endpoints')
            if label!='bus-reset-inflight':assert r.read(DEV+0x34,1)==b'\x02'and r.read(DEV+0x36,1)==b'\0'and r.read(DEV+0x79,1)==b'\0'
            results.append({'events':events,'packets':packets,'calls':calls,'RAM':r.read(RAM,RAMSIZE).hex(),'ROS':r.read(G,GS).hex(),'ports':r.read(0x1000000,256).hex(),'register_fixture':r.read(REG,REGSIZE).hex(),'bus':bus.event()})
        if any(x!=results[0]for x in results[1:]):
            (out/'sequence-first-difference.json').write_text(json.dumps({'label':label,'results':results},indent=2)+'\n');raise AssertionError('CBI complete sequence differs')
        counts.update(results[0]['calls']);records.append({'function':'native_usb_cbi_step','label':label,'packets':results[0]['packets'],'actual_call_sequence':results[0]['calls'],'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
    return {'result':'PASS','cases':records,'per_function':dict(counts),'CBI_internal_mode_precondition':True,'factory_advertises_only_BOT':True,'no_CBI_SCSI_EP0_IRQ_algorithm_fixture':True}

def _exercise_CBI_captured_index(guests,lookup,out):
    with gzip.open(ROOT/'firmware-rebuild/build/baseline/opcode-map.json.gz','rt')as f:op=json.load(f)['entries']
    cases=[];raw=[]
    for initial,captured in[(0,0),(1,1),(2,0),(255,1)]:
        ram,glob,ports,reg,ui=make_fixture(random.Random(92886204));results=[];provenance=[]
        for index,g in enumerate(guests):
            r=g.remote;r.write(RAM,ram);r.write(G,glob);r.write(REG,reg);r.write(STORAGE,bytes(128));r.write(UI,ui);r.write(APP,w(0));r.write(IRQ_SAMPLES,bytes(36));r.write(0x1000000,ports);r.write(0x40200,bytes(256));r.write(0x300f20,bytes(32));r.write(FSBUF,bytes(FSBUFSIZE));r.write(DEV+0x34,bytes([initial]));r.write(DEV+0x36,b'\x02');r.write(DEV+0x17f,b'\x04');r.write(DEV+0x4c,b'\x01')
            bus=UsbBus(r,[],True,True);bus.windows.extend([(0x40200,bytearray(r.read(0x40200,256))),(0x300f20,bytearray(r.read(0x300f20,32)))]);bus.start();entry=lookup[index]['native_usb_cbi_step'];im=Image(r.read(entry,0x1000),entry,entry,entry+0x1000,op)
            v=[0x13579bdf^i*0x01010101 for i in range(21)];v[15]=0;v[16]=entry;v[17]=0x10;v[18]=STACK;r.write(STACK,w(STOP));r.write(RET,bytes.fromhex('4006'));r.setregs(v)
            watched=True;assert r.command(f'Z4,{DEV+0x34:x},1')=='OK';assert r.command(f'Z0,{_cpu3_halt_target(r):x},2')=='OK';reads=[];events=[];read_proof=[]
            try:
                while True:
                    answer=r.command('c');assert answer.startswith(('T05','S05'));at=r.regs();pc=at[16]
                    if'awatch:'in answer:
                        match=re.search(r'awatch:([0-9a-fA-F]+);',answer);assert match
                        if int(match.group(1),16)!=DEV+0x34:bus.after(at,answer);continue
                        assert watched
                        found=[ins for ins in im.trace(entry)['instructions'].values()if ins.end==pc and ins.base=='ld.ub'and'['in ins.text]
                        assert len(found)==1;ins=found[0];value=at[ins.word&15];expected=initial if not reads else captured;assert value==expected
                        reads.append(value);read_proof.append({'PC':hex(ins.address),'instruction':ins.text,'EXT':list(ins.ext),'destination_register':ins.word&15,'actual_value':value})
                        assert r.command(f'z4,{DEV+0x34:x},1')=='OK';watched=False
                        if value<=1:r.write(DEV+0x34,bytes([1-value]));events.append({'external-state-change-after-load':value,'new_RAM_state':1-value,'captured_index_must_remain':value})
                        continue
                    if pc==_cpu3_halt_target(r):
                        assert initial>1 and reads==[initial]and at[6]==3
                        r.write(DEV+0x34,bytes([captured]));assert r.command(f'Z4,{DEV+0x34:x},1')=='OK';watched=True;_run_three_halts(r,_cpu3_halt_target(r),_cpu3_irq_target(r),bus);events.append({'CPU-three-HALT-wake-state':captured});continue
                    assert pc==STOP and not watched;assert at[:4]==v[:4]and at[15]==0 and at[18]==STACK+4
                    assert reads==([initial]if initial<=1 else[initial,captured]);break
                assert r.read(DEV+0x34,1)==bytes([1 if captured==0 else 2])
                assert bytes(bus.fifos[3])==(b'\0\x01'if captured==0 else b'')
                results.append({'events':events,'RAM':r.read(RAM,RAMSIZE).hex(),'ports':r.read(0x1000000,256).hex(),'bus':bus.event()});provenance.append({'implementation':index,'actual_state_loads':read_proof})
            finally:
                if watched:assert r.command(f'z4,{DEV+0x34:x},1')=='OK'
                assert r.command(f'z0,{_cpu3_halt_target(r):x},2')=='OK'
        if any(x!=results[0]for x in results[1:]):
            (out/'captured-index-first-difference.json').write_text(json.dumps({'initial':initial,'captured':captured,'results':results,'typed_load_provenance':provenance},indent=2)+'\n');raise AssertionError('captured CBI index differs')
        raw.append(provenance);cases.append({'function':'native_usb_cbi_step','label':f'RAM-change-after-actual-load-{initial}-captured-{captured}','digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
    return {'result':'PASS','cases':cases,'per_function':{'native_usb_cbi_step':4},'raw_typed_load_provenance':raw,'actual_RAM_load_observed_before_external_change':True,'instruction_skipping_or_replay':False}
def _release_mmio_watches(guests):
    for g in guests:
        ranges=getattr(g.remote,'_usb_task_watch_ranges',None)
        if ranges:
            for base,size in ranges:assert g.remote.command(f'z4,{base:x},{size:x}')=='OK'
            del g.remote._usb_task_watch_ranges
        for name in ['_cpu3_halt','_cpu3_irq']:
            if hasattr(g.remote,name):delattr(g.remote,name)

def _finish(result):
    result.update({'result':'PASS','case_count':len(result['cases']),'function_calls':sum(result['per_function'].values()),'intentional_differences':[]})
    return result

def exercise(guests,lookup,out,only=None):
    _cpu3_attach(guests,lookup)
    try:return _finish(_exercise(guests,lookup,out))
    finally:_release_mmio_watches(guests)

def exercise_CBI_sequences(guests,lookup,out,only=None):
    _cpu3_attach(guests,lookup)
    try:return _finish(_exercise_CBI_sequences(guests,lookup,out))
    finally:_release_mmio_watches(guests)

def exercise_CBI_captured_index(guests,lookup,out,only=None):
    _cpu3_attach(guests,lookup)
    try:return _finish(_exercise_CBI_captured_index(guests,lookup,out))
    finally:_release_mmio_watches(guests)

REQUIRES_QEMU_ARGS=("-cpu","c33l05,exit-on-halt=off")
def _cpu3_attach(guests,lookup):
    for index,g in enumerate(guests):
        g.remote._cpu3_halt=lookup[index].get('native_usb_halt3',0x2084d32)
        g.remote._cpu3_irq=lookup[index]['native_usb_timer0_irq']

def _cpu3_halt_target(remote):return remote._cpu3_halt

def _cpu3_irq_target(remote):return remote._cpu3_irq

def _run_three_halts(remote,entry,irq,bus):
    r=remote;before=r.regs();assert before[16]==entry and before[15]==0
    assert before[17]&16 and (before[17]>>8)&7<6,'realmaskable timerwake requiresIE1 andIL<6'
    sp=before[18];caller=int.from_bytes(r.read(sp,4),'little');old_counter=r.read(0x2308c3d,1)[0]
    addresses=[(0x40180,1),(0x40181,1),(0x4014d,1),(0x40164,1),(0x40165,1),(0x40269,1),(0x40275,1),(0x20000d4,4)]
    saved={a:r.read(a,n)for a,n in addresses};assert not saved[0x40164][0]&1
    owned=set();assert r.command(f'z0,{entry:x},2')=='OK'
    def advance(expected):
        while True:
            response=r.command('c');assert response.startswith(('T05','S05')),('exit-on-halt=off required',response);at=r.regs()
            if'awatch:'in response:bus.after(at,response);continue
            assert at[16]==expected,(hex(at[16]),hex(expected),response);return at
    try:
        r.write(0x40164,b'\0');r.write(0x40285,b'\x02');r.write(0x40269,b'\x06');r.write(0x40275,bytes([saved[0x40275][0]|2]));r.write(0x4019e,b'\x96');r.write(0x40180,bytes([saved[0x40180][0]|32]));r.write(0x40181,b'\0');r.write(0x4014d,b'\x80');r.write(0x40165,b'\xff');r.write(0x20000d4,struct.pack('<I',irq))
        for ordinal in range(1,4):
            assert r.command(f'Z0,{irq:x},2')=='OK';owned.add(irq);r.write(0x40164,b'\x03');at=advance(irq)
            frame=struct.unpack('<2I',r.read(at[18],8));assert at[18]==sp-8 and frame==(before[17],entry+ordinal*2)
            assert at[:16]==before[:16]and at[19:]==before[19:]and at[17]==((before[17]&~0x710)|0x600)
            # Hardware changedITC asynchronously, outside any CPUstore. Its
            # currentinput must also update the observer shadow used to log
            # an atomic BSET read; never inject a guessedvalue intoCPU/MMIO.
            factor=r.read(0x40285,1)[0];assert factor&2
            for origin,memory in bus.windows:
                if origin<=0x40285<origin+len(memory):memory[0x40285-origin]=factor
            r.write(0x40164,b'\0');assert r.command(f'z0,{irq:x},2')=='OK';owned.remove(irq)
            resume=entry+ordinal*2;assert r.command(f'Z0,{resume:x},2')=='OK';owned.add(resume);at=advance(resume);expected=list(before);expected[16]=resume;assert at==expected and r.read(0x2308c3d,1)==bytes([(old_counter+ordinal)&255]);assert r.command(f'z0,{resume:x},2')=='OK';owned.remove(resume)
        if caller!=STOP:assert r.command(f'Z0,{caller:x},2')=='OK';owned.add(caller)
        at=advance(caller);expected=list(before);expected[16]=caller;expected[18]=sp+4;assert at==expected,'realRET must pop exactoriginalcaller, preserveallother21 fields'
    finally:
        r.write(0x40164,b'\0')
        for pc in owned:assert r.command(f'z0,{pc:x},2')=='OK'
        # Timer/wiring is the external event fixture. Restoreit; retain the
        # realISR's3counter increments and actualCPU returncontext.
        r.write(0x40275,saved[0x40275]);r.write(0x40269,saved[0x40269]);r.write(0x20000d4,saved[0x20000d4]);r.write(0x40165,saved[0x40165]);r.write(0x4014d,saved[0x4014d]);r.write(0x40181,saved[0x40181]);r.write(0x4019e,b'\x96');r.write(0x40180,saved[0x40180]);r.write(0x40164,saved[0x40164]);assert r.command(f'Z0,{entry:x},2')=='OK'
