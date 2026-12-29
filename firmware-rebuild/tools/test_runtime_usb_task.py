"""Full USB task/IRQ/attach/suspend/reconnect policy and real ROS/FS60 chain.
Only hardware source delivery, MMIO/FIFO/W1C/register state and physical block
read/write are boundary inputs. Actual poll/IRQ/BOT/EP0, queues, scheduling,
task creation, normal/full frames and all cache algorithms execute. No USB
wire/host enumeration/physical DMA/controller/NAND/GUI acceptance claim.
EP0 standard request strict domain requires both setup bRequest reads stable.
"""
import collections,gzip,hashlib,json,random,struct,re
from test_c_recovery import ROOT,config,STACK,STOP
from test_system_c import RET
from native_flow import Image,encoded_branch
from build_system_c import encode_immediate,immediate_value
_OP=None
FAMILY_FUNCTIONS=('native_usb_system_notify', 'native_usb_system_busy', 'native_usb_task', 'native_usb_attach_line', 'native_usb_disconnect_line', 'native_usb_bus_events', 'native_usb_decode_irq_flags', 'native_usb_decode_endpoint_flags', 'native_usb_dma_irq', 'native_usb_timer0_irq', 'native_usb_timer1_irq', 'native_usb_task_entry', 'native_usb_irq', 'native_usb_collect_irq', 'native_usb_tick_irq_body', 'native_usb_line_state', 'native_usb_connect', 'native_usb_bus_reset', 'native_usb_suspend', 'native_usb_poll_endpoints')
VOID_CONTRACTS=('native_usb_attach_line', 'native_usb_disconnect_line', 'native_usb_bus_events', 'native_usb_decode_irq_flags', 'native_usb_decode_endpoint_flags', 'native_usb_collect_irq', 'native_usb_tick_irq_body', 'native_usb_connect', 'native_usb_bus_reset', 'native_usb_suspend', 'native_usb_poll_endpoints')
EXPECTED_COUNTS={'exercise': {'cases': 731, 'function_calls': 731}, 'exercise_task_context': {'cases': 6, 'function_calls': 6}, 'exercise_task_pipeline': {'cases': 1, 'function_calls': 1}, 'exercise_task_constructor': {'cases': 1, 'function_calls': 4}, 'exercise_IRQ_PSR': {'cases': 192, 'function_calls': 192}}
EXTRA_EXERCISES=('exercise_task_context', 'exercise_task_pipeline', 'exercise_task_constructor', 'exercise_IRQ_PSR')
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
    r=g.remote;v=[0x13579bdf^i*0x01010101 for i in range(21)];v[6:10]=list(args[:4])+[0]*(4-len(args[:4]));v[15]=0;v[16]=address;v[17]=0x700;v[18]=STACK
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
            value,event=handlers[pc](r,after);events.append(event);after[4]=value&0xffffffff;after[16]=RET;r.setregs(after)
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
    rng=random.Random(9288558);counts=collections.Counter();records=[]
    def fixture():
        ram=bytearray(rng.getrandbits(8)for _ in range(RAMSIZE));glob=bytearray(GS);ports=bytearray(256);reg=bytes(rng.getrandbits(8)for _ in range(REGSIZE));ui=bytearray(128)
        def put(a,b):
            data,base=(ram,RAM)if RAM<=a<RAM+RAMSIZE else(glob,G)if G<=a<G+GS else(ui,UI)
            assert base<=a<=base+len(data)-len(b),(hex(a),len(b));data[a-base:a-base+len(b)]=b
        def ring(head,nodes):
            chain=[head]+list(nodes)
            for i,n in enumerate(chain):put(n,w(chain[(i+1)%len(chain)])+w(chain[i-1]))
        for o,v in [(0x31,8),(0x32,2),(0x33,2),(0x34,2),(0x35,0),(0x36,0),(0x38,0),(0x3c,0),(0x3d,1),(0x54,2),(0x68,0),(0x69,0),(0x76,0),(0x17c,0),(0x17d,0),(0x17e,0),(0x17f,0),(0x181,64)]:put(DEV+o,bytes([v]))
        for o in range(0x10,0x31,4):put(DEV+o,b'\0')
        put(DEV+0xc,w(REG));put(DEV+8,w(0));put(DEV+0x50,w(0));put(DEV+0x6c,w(DATA));put(DEV+0x70,h(0)+h(0)+h(0));put(DEV+0x64,bytes.fromhex('810283'));put(DEV+0x182,h(64)+h(64)+h(2))
        put(BOT,w(DEV+0x1cc)+w(0x10000)+w(512)+w(DATA)+w(0)*3);put(BOT+28,bytes(8));put(BOT+0x824,w(0)+w(0x224d86c)+w(0x224d890)+bytes([12,0,0,0]));put(DEV-0x160,w(0));put(DEV-0x20,w(0));put(DEV-8,w(0x31415926))
        put(0x2308a76,h(1)+h(10));put(0x2308a7c,h(512));put(0x2308a80,w(8192));put(0x2308a84,w(20))
        for i in range(8):
            put(0x2308af0+20*i,h(0)+h(0)+w(20+i)+w(FSBUF+i*512)+w(0)+w(0))
            put(0x2308844+20*i,h(0)+h(0)+w(100+i)+w(FSBUF+(8+i)*512)+w(0)+w(0))
        for i in range(4):put(0x2308ab0+16*i,h(0)+h(2+i)+w(FSBUF+(16+i)*512)+w(0)+w(0))
        ports[0x22]=1;ports[0x30:0x38]=bytes.fromhex('8008000000000100');ports[0x3f]=64
        for p in [0x10,0x11,0x12,0x13,0x14,0x17,0x18,0x19,0x1a,0x1b]:ports[p]=255
        for t in TASKS:ring(t,[]);ring(t+8,[]);put(t+16,w(0x27df000));put(t+60,bytes([3,3,0,1]));put(t+68,w(0x710))
        for priority in range(8):ring(READY+priority*8,[])
        put(READY+64,w(0xffffffff));ring(READY+3*8,[SELF]);ring(TIMER,[]);ring(0x2319e60,[]);ring(0x2319e68,[])
        for i in range(1,9):ring(FLAGS+20*i,[]);ring(MAIL+12*i,[]);put(MAIL+12*i+8,w(0))
        put(CURRENT,w(SELF));put(DEPTH,bytes(4));put(0x2319e04,h(3));put(0x2319e08,w(100));put(UI+0x58,w(0));put(UI+0x6c,b'\0')
        return ram,glob,ports,reg,ui
    def one(name,args=(),fix=(),label='',reset=True,fifo=(),reads=None,irq=False,saved_psr=0x71f,fail_sector=None,tick=False,clobber_block=False):
        if reset:
            ram,glob,ports,reg,ui=fixture()
            for g in guests:
                r=g.remote;r.write(RAM,ram);r.write(G,glob);r.write(REG,reg);r.write(STORAGE,bytes(128));r.write(STORAGE+8,w(256)+w(1));r.write(UI,ui);r.write(APP,w(0));r.write(IRQ_SAMPLES,bytes(36));r.write(0x1000000,ports);r.write(0x40200,bytes(256));r.write(0x300f20,bytes(32));r.write(0x23918dc,b''.join(w(p)for p in [0x224d8c8,0x224d8cc,0x224d8e0,0x224d934]));r.write(0x23918ec,b'\0')
                r.write(FSBUF,bytes(FSBUFSIZE))
        for g in guests:
            for at,b in fix:g.remote.write(at,b)
        results=[]
        for i,g in enumerate(guests):
            bus=UsbBus(g.remote,list(fifo),True,True);bus.read_sequences={p:list(v)for p,v in(reads or{}).items()};bus.windows.extend([(0x40200,bytearray(g.remote.read(0x40200,256))),(0x300f20,bytearray(g.remote.read(0x300f20,32)))])
            def block(kind):
                def call(r,v):
                    args=list(v[6:10]);result=-1 if kind=='read'and args[1]==fail_sector else 0
                    if kind=='read'and not result:r.write(args[3],bytes((args[1]*17+j)&255 for j in range(min((args[2]*512)&0xffffffff,4096))))
                    event={'kind':'physical-block-'+kind,'args':args,'busy':u32(r,DEV-0x20),'return':result}
                    if clobber_block:
                        for j in range(4,15):v[j]=0xcafecafe^j*0x01010101
                        v[19]=0x1234abcd;v[20]=0xdcba4321;v[17]^=15
                    return result,event
                return call
            handlers={lookup[i]['native_fs_block_read']:block('read'),lookup[i]['native_fs_block_write']:block('write')};observers={}
            if tick:
                def clock(r,v):
                    # A hardware timer event, while the real predicate still executes.
                    r.write(DEV+0x3d,b'\x01');return {'kind':'hardware-tick','actual_predicate_executed':True}
                observers[lookup[i]['native_usb_tick_expired']]=clock
            try:value,events,ie,regs=invoke(g,lookup[i][name],list(args),handlers,observers,bus,irq,saved_psr)
            except BaseException as e:
                (out/'CPU-exception.json').write_text(json.dumps({'name':name,'label':label,'implementation':i,'error':repr(e)},indent=2)+'\n');raise
            r=g.remote;results.append({'return':value,'events':events,'IE':ie,'ram':r.read(RAM,RAMSIZE).hex(),'ROS':r.read(G,GS).hex(),'register_fixture':r.read(REG,REGSIZE).hex(),'storage':r.read(STORAGE,128).hex(),'ports':r.read(0x1000000,256).hex(),'soc':r.read(0x40200,256).hex(),'clock':r.read(0x300f20,32).hex(),'UI':r.read(UI,128).hex(),'application':r.read(APP,4).hex(),'irq_samples':r.read(IRQ_SAMPLES,36).hex(),'FS_buffers':r.read(FSBUF,FSBUFSIZE).hex()})
        if any(x!=results[0]for x in results[1:]):
            diffs=[]
            for i in [1,2]:
                for key,at in [('ram',RAM),('ROS',G),('register_fixture',REG),('storage',STORAGE),('ports',0x1000000),('soc',0x40200),('clock',0x300f20),('UI',UI),('application',APP),('irq_samples',IRQ_SAMPLES),('FS_buffers',FSBUF)]:
                    a,b=map(bytes.fromhex,[results[0][key],results[i][key]]);diffs.extend({'implementation':i,'region':key,'address':hex(at+j),'original':x,'C':b[j]}for j,x in enumerate(a)if x!=b[j])
            (out/'first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':list(args),'differences':diffs,'results':results},indent=2)+'\n');raise AssertionError(name+' '+label+' differs')
        counts[name]+=1;records.append({'function':name,'label':label,'return':value,'events':events,'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
        if len(records)%20==0:print('USB task/IRQ threeway PASS',len(records),flush=True)
        return value
    family=[{'name':name}for name in FAMILY_FUNCTIONS]
    for f in family:
        name=f['name']
        if name in ['native_usb_task','native_usb_task_entry']:continue
        args=[1,STORAGE+0x1c]if name=='native_usb_system_notify'else[]
        fix=[(DEV+0x14,b'\x80'),(0x1000022,b'\0')]if name=='native_usb_suspend'else[]
        one(name,args,fix,label='entry-'+name,irq=name in ['native_usb_dma_irq','native_usb_timer0_irq','native_usb_timer1_irq','native_usb_irq'])
    if quick:return {'cases':records,'per_function':dict(counts)}
    for selector in range(64):
        fixes=[(0x1000000,bytes([selector&1])),(0x1000001,bytes([0xc1 if selector&2 else 0])),(0x1000003,bytes([3 if selector&4 else 0])),
            (0x1000004,bytes([0x83 if selector&8 else 0])),(0x1000007,bytes([0x33 if selector&16 else 0])),(0x1000008,bytes([0x33 if selector&32 else 0])*3)]
        one('native_usb_collect_irq',fix=fixes,label=f'IRQ-collect-source-groups-{selector}')
        for target in [0,0x10,0x700,0x71f]:one('native_usb_irq',fix=fixes,irq=True,saved_psr=target,label=f'IRQ-full-frame-sources-{selector}-PSR-{target}')
    for main in [0,2,16,64,128,0xd2]:
        for status in [0,1,2,16,32,48,127,128,255]:
            for line in [0,0x81]:
                fix=[(DEV+0x10,bytes([main])),(DEV+0x14,bytes([status])),(DEV+0x20,bytes([status])),(DEV+0x24,bytes([status])),(DEV+0x18,b'\x07'),
                    (DEV+0x28,bytes([status])),(DEV+0x2c,bytes([status])),(DEV+0x30,bytes([status])),(0x1000022,bytes([line])),(0x1000038,b'\x2a')]
                one('native_usb_decode_irq_flags',fix=fix,label=f'decode-IRQ-{main}-{status}-{line}')
    for mask in range(8):
        for event in [0,7,8,255]:
            for bits in [0,1,2,16,32,48,255]:
                one('native_usb_decode_endpoint_flags',fix=[(DEV+0x18,bytes([mask])),(DEV+0x17d,bytes([event,event,event])),(DEV+0x28,bytes([bits])),(DEV+0x2c,bytes([bits])),(DEV+0x30,bytes([bits]))],label=f'decode-EP-{mask}-{event}-{bits}')
    for name in ['native_usb_attach_line','native_usb_connect']:
        for blocked in [0,1]:
            one(name,fix=[(STORAGE+1,bytes([blocked]))],reads={0x22:[0,2,1]}if not blocked or name=='native_usb_connect'else None,label=name+f'-delayed-J-{blocked}')
        one(name,fix=[(0x1000022,b'\0')],label=name+'-true-finite-timeout')
        one(name,fix=[(0x23918d8,w(1))],label=name+'-preexisting-timeout')
    for flags in [0,2,255]:
        one('native_usb_bus_reset',fix=[(DEV+0x68,bytes([flags])),(DEV+0x3c,b'\xff')],label=f'bus-reset-flags-{flags}')
    for sie,vbus in [(128,0),(128,128),(64,0),(64,2)]:
        one('native_usb_suspend',fix=[(DEV+0x14,bytes([sie])),(0x1000022,bytes([vbus])),(FLAGS+40+8,w(0x1111))],label=f'suspend-exit-{sie}-{vbus}')
    one('native_usb_suspend',fix=[(DEV+0x68,b'\x40'),(0x1000022,b'\0')],tick=True,label='suspend-remote-wakeup-real-tick-predicate')
    for id in [-1,0,1,8,9]:
        for next in [0,STORAGE+0x30]:
            one('native_usb_system_notify',[id&0xffffffff,STORAGE+0x1c],fix=[(STORAGE+0x1c,w(next))],label=f'actual-ROS-notify-validation-{id}-{next}')
    for ready in [0,1]:
        for failure in [None,20,23,27]:
            one('native_fs_refresh_cache',fix=[(0x2391888,w(ready))],fail_sector=failure,label=f'actual-FS-refresh-initialized-{ready}-read-failure-{failure}')
    for name in ['native_usb_tick_irq_body','native_usb_timer0_irq','native_usb_timer1_irq']:
        for counter in [0,254,255]:
            one(name,fix=[(DEV+0x3d,bytes([counter]))],irq=name!='native_usb_tick_irq_body',label=name+f'-byte-wrap-{counter}')
    for target in [0,0x10,0x700,0x71f]:one('native_usb_dma_irq',irq=True,saved_psr=target,clobber_block=True,label=f'DMA-IRQ-real-C-commit-caller-scratch-clobber-{target}')
    for side in [0,1,2]:
        for state in [0,1,2,255]:
            fix=[(DEV+0x32+side,bytes([state])),(DEV+0x36,b'\x02')]
            one('native_usb_poll_endpoints',fix=fix,label=f'actual-endpoint-poll-{side}-{state}')
    for setup in [0,1]:
        one('native_usb_poll_endpoints',fix=[(DEV+0x68,bytes([setup])),(0x1000030,bytes.fromhex('8008000000000100'))],label=f'actual-EP0-poll-setup-{setup}')
    return {'cases':records,'per_function':dict(counts)}

def _exercise_task_context(guests,lookup,out):
    records=[];raw_records=[];rng=random.Random(928821)
    for name,timeout,mode in [('native_usb_task',0,'task'),('native_usb_task',1,'task'),('native_usb_task_entry',0,'task'),
        ('native_usb_suspend',0,'line'),('native_usb_suspend',0,'remote-wakeup'),('native_usb_suspend',0,'flush')]:
        ram,glob,ports,reg,ui=make_fixture(rng);ports[0x22]=0
        if mode!='task':ports[0x22]=1
        def put(a,b):glob[a-G:a-G+len(b)]=b
        put(READY+7*8,w(OTHER)+w(OTHER));put(OTHER,w(READY+7*8)+w(READY+7*8));put(OTHER+16,w(OTHERFRAME));put(OTHER+60,bytes([7,7,0,1]))
        target=[0xf0e0d0c0^i*0x01010101 for i in range(4)];frame=w(0x13572468)+b''.join(w(x)for x in target)+w(0x10)+w(OTHERSTOP)
        results=[];raw=[]
        for index,g in enumerate(guests):
            r=g.remote;r.write(RAM,ram);r.write(G,glob);r.write(REG,reg);r.write(STORAGE,bytes(128));r.write(UI,ui);r.write(UI+0x58,w(timeout));r.write(APP,w(0));r.write(IRQ_SAMPLES,bytes(36));r.write(0x1000000,ports);r.write(0x40200,bytes(256));r.write(0x300f20,bytes(32));r.write(OTHERFRAME-0x1000,bytes(0x2000));r.write(OTHERFRAME,frame);r.write(STACK-0x1000,b'\xcc'*0x1000);r.write(STACK,w(0x71f)+w(STOP)if name=='native_usb_task_entry'else w(STOP))
            r.write(FSBUF,bytes(FSBUFSIZE))
            r.write(RET,bytes.fromhex('4006'))
            if mode in ['line','remote-wakeup']:r.write(DEV+0x14,b'\x40')
            if mode=='remote-wakeup':r.write(DEV+0x68,b'\x40')
            if mode=='flush':r.write(APP,w(1));r.write(DEV+8,w(1));r.write(UI+0x6c,b'\x01');r.write(UI+8,w(1))
            bus=UsbBus(r,[],True,True);bus.windows.extend([(0x40200,bytearray(r.read(0x40200,256))),(0x300f20,bytearray(r.read(0x300f20,32)))]);bus.start()
            v=[0x13579bdf^i*0x01010101 for i in range(21)];v[15]=0;v[16]=lookup[index][name];v[17]=0x10;v[18]=STACK;r.setregs(v)
            wait=lookup[index]['native_ros_twai_flg'];sched=lookup[index]['native_ros_schedule'];tick=lookup[index]['native_usb_tick_expired'];stops={wait,sched,OTHERSTOP};dynamic={};events=[];waits=[];schedules={};blocks=0;before_irq=None;tick_before=None;tick_done=False;subject_returned=False
            backend_addresses=[lookup[index][k]for k in ('native_fs_block_read','native_fs_block_write')]
            if mode=='flush':stops.update(backend_addresses)
            if mode=='remote-wakeup':stops.add(tick)
            for pc in stops:assert r.command(f'Z0,{pc:x},2')=='OK'
            def step_entry(pc):
                assert r.command(f'z0,{pc:x},2')=='OK';answer=r.command('s');assert answer.startswith(('T05','S05')),answer
                if'awatch:'in answer:bus.after(r.regs(),answer)
                assert r.command(f'Z0,{pc:x},2')=='OK'
            try:
                while True:
                    answer=r.command('c');assert answer.startswith(('T05','S05')),answer;after=r.regs();pc=after[16]
                    if'awatch:'in answer:bus.after(after,answer);continue
                    if pc in backend_addresses:
                        assert pc==backend_addresses[0];args=list(after[6:10]);assert args[0]==0 and args[2]==1 and 20<=args[1]<=23
                        result=-1 if args[1]==23 else 0
                        if not result:r.write(args[3],bytes((args[1]*17+j)&255 for j in range(512)))
                        after[4]=result&0xffffffff;after[16]=RET;r.setregs(after);events.append({'kind':'logical-block-read','args':args,'return':result,'real_FS_cache_algorithms_executed':True});continue
                    if pc==tick:
                        if tick_before is None:
                            tick_before=list(after)
                            for origin,memory in bus.windows:
                                # QEMU implements ITC W1C already: writing2
                                # cannot manufacture a pending flag. Deliver
                                # the architectural IRQ frame explicitly and
                                # retain the real current ITC input byte.
                                if origin<=0x40285<origin+len(memory):memory[0x40285-origin]=r.read(0x40285,1)[0]
                            sp=after[18]-8;r.write(sp,w(after[17])+w(pc));after[18]=sp;after[16]=lookup[index]['native_usb_timer0_irq'];after[17]=(after[17]&~0x710)|0x600;r.setregs(after);continue
                        assert after==tick_before and r.read(DEV+0x3d,1)==b'\x01';events.append({'kind':'actual-timer-IRQ-woke-real-predicate','all21_registers_exact':True});tick_done=True
                        assert r.command(f'z0,{tick:x},2')=='OK';stops.remove(tick);continue
                    if pc==STOP and mode!='task':
                        assert not subject_returned and after[:4]==v[:4]and after[15]==0 and after[18]==STACK+4
                        subject_returned=True;events.append({'kind':'actual-suspend-returned','callee_save_and_SP_checked':True})
                        # A normal application next waits through the actual
                        # ROS API, allowing the preempted OTHER IRQ to finish.
                        r.write(after[18],w(STOP)+w(0xffffffff));after[6:10]=[STACK-0x800,2,0x1111,2];after[16]=wait;r.setregs(after);continue
                    if pc==wait:
                        args=after[6:10]+[u32(r,after[18]+4)];assert args[1:]==[2,0x1111,2,0xffffffff],args
                        slot=args[0];assert STACK-0x1000<=slot<STACK
                        return_pc=u32(r,after[18]);waits.append({'slot':slot,'return_pc':return_pc,'entry_psr':after[17]});dynamic[return_pc]=len(waits)-1
                        assert r.command(f'Z0,{return_pc:x},2')=='OK';stops.add(return_pc)
                        events.append({'kind':'actual-twai-entry','requested':args[1:],'ordinal':len(waits)});step_entry(pc);continue
                    if pc in dynamic:
                        observation=waits[dynamic.pop(pc)];value=u32(r,observation['slot']);assert after[4]==0 and value==1 and after[17]==observation['entry_psr'],('real wait return/PSR',after[4],value,after[17],observation)
                        events.append({'kind':'actual-twai-resumed','return':after[4],'output':value,'exact_RETI_PSR_restored':True})
                        assert r.command(f'z0,{pc:x},2')=='OK';stops.remove(pc);continue
                    if pc==sched:
                        current=u32(r,CURRENT);schedules[current]={'sp':after[18],'regs':after[:4],'psr':after[17],'return_pc':u32(r,after[18])};step_entry(pc);continue
                    assert pc==OTHERSTOP,(name,index,hex(pc),answer)
                    blocks+=1;assert u32(r,CURRENT)==OTHER and u32(r,FLAGS+40)==SELF and u32(r,SELF+28)==waits[-1]['slot']
                    assert after[:4]==target and after[4]==0x13572468 and after[15]==0 and after[17]==0x10 and after[18]==OTHERFRAME+28
                    saved=u32(r,SELF+16);observed=schedules[SELF];assert saved==observed['sp']-24
                    assert r.read(saved+4,16)==b''.join(w(x)for x in observed['regs']);assert u32(r,saved+20)==observed['psr']and u32(r,saved+24)==observed['return_pc']
                    events.append({'kind':'actual-scheduler-blocked-to-OTHER','ordinal':blocks,'waiter_linked':True,'live_normal_frame_validated':True})
                    if blocks==2:
                        assert before_irq is not None and after==before_irq,('IRQ and actual scheduler roundtrip must restore all21 registers',name,index)
                        if mode!='task':assert subject_returned
                        if mode=='remote-wakeup':assert tick_done
                        break
                    before_irq=list(after)
                    # A genuine VBUS-change source causes the actual USB IRQ,
                    # real iset_flg and scheduler to wake the blocked task.
                    bus.set_port(0x22,0);bus.set_port(1,bus.shadow[1]|128);r.write(DEV+0x0c,w(REG))
                    irq_sp=after[18]-8;r.write(irq_sp,w(after[17])+w(pc));after[18]=irq_sp;after[16]=lookup[index]['native_usb_irq'];after[17]=(after[17]&~0x710)|0x600;r.setregs(after)
                    events.append({'kind':'hardware-IRQ-delivery','source':'SIE.VBUS_Changed','actual_USB_IRQ_flag_scheduler_executed':True})
                memory=bytearray(r.read(G,GS));raw_tcb={}
                for task in [SELF,OTHER]:
                    saved=u32(r,task+16);entry=schedules[task];assert saved==entry['sp']-24
                    raw_tcb[hex(task)]={'saved_sp':hex(saved),'saved_psr':hex(u32(r,task+68)),'wait_output':hex(u32(r,task+28))}
                    # These exact fields are typed pointers to each body's live
                    # CPU frame/local slot. Validate provenance before tagging.
                    struct.pack_into('<I',memory,task+16-G,0)
                struct.pack_into('<I',memory,SELF+28-G,0)
                results.append({'events':events,'RAM':r.read(RAM,RAMSIZE).hex(),'ROS_semantic_fields':memory.hex(),'storage':r.read(STORAGE,128).hex(),'UI':r.read(UI,128).hex(),'ports':r.read(0x1000000,256).hex(),'register_fixture':r.read(REG,REGSIZE).hex(),'bus':bus.event(),'FS_buffers':r.read(FSBUF,FSBUFSIZE).hex(),'defined_OTHER_context':after[:5]+[after[15],after[17],after[18]],'IRQ_all21_registers_roundtrip_exact':True})
                raw.append({'implementation':index,'TCB_typed_fields':raw_tcb,'wait_calls':waits,'schedules':schedules})
            finally:
                for pc in stops:assert r.command(f'z0,{pc:x},2')=='OK'
        if any(result!=results[0]for result in results[1:]):
            (out/'context-first-difference.json').write_text(json.dumps({'name':name,'initial_timeout':timeout,'mode':mode,'results':results,'raw_typed_provenance':raw},indent=2)+'\n');raise AssertionError('actual task/IRQ context differs')
        records.append({'function':name,'initial_timeout':timeout,'mode':mode,'events':results[0]['events'],'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()});raw_records.append(raw)
    return {'result':'PASS','cases':records,'raw_typed_provenance':raw_records}

def _exercise_task_pipeline(guests,lookup,out):
    rng=random.Random(928818);ram,glob,ports,reg,ui=make_fixture(rng);ports[0x22]=0x81
    cbw=struct.pack('<4sIIBBB',b'USBC',0x9288abcd,36,0x80,0,12)+bytes.fromhex('120000002400')+bytes(10)
    with gzip.open(ROOT/'firmware-rebuild/build/baseline/opcode-map.json.gz','rt')as f:op=json.load(f)['entries']
    results=[];raw_provenance=[]
    for index,g in enumerate(guests):
        r=g.remote;r.write(RAM,ram);r.write(DEV,w(0x10000));r.write(G,glob);r.write(REG,reg);r.write(STORAGE,bytes(128));r.write(UI,ui);r.write(APP,w(1));r.write(IRQ_SAMPLES,bytes(36));r.write(0x1000000,ports);r.write(0x40200,bytes(256));r.write(0x300f20,bytes(32));r.write(STACK-0x1000,b'\xcc'*0x1000);r.write(STACK,w(STOP));r.write(CLIENTSP-0x1000,bytes(0x2000))
        r.write(FSBUF,bytes(FSBUFSIZE))
        bus=UsbBus(r,[],True,True);bus.fifos[2]=list(cbw);bus.windows.extend([(0x40200,bytearray(r.read(0x40200,256))),(0x300f20,bytearray(r.read(0x300f20,32)))]);bus.start()
        entry=lookup[index]['native_usb_task'];image=Image(r.read(entry,0x2000),entry,entry,entry+0x2000,op);flow=image.trace(entry);vbus=lookup[index]['native_usb_vbus'];sites=[]
        for call in flow['calls'][vbus]:
            ins=image.decode(int(call['address'],16));sites.append(image.decode(ins.end).end if ins.delayed else ins.end)
        assert sites
        assert r.command(f'Z0,{vbus:x},2')=='OK';v=[0x13579bdf^i*0x01010101 for i in range(21)];v[15]=0;v[16]=entry;v[17]=0x10;v[18]=STACK;r.setregs(v)
        iterations=0;pending_irq=None;events=[];messages=[];acks=[];cpu_records=[]
        def client(name,args,expected=0):
            foreground=r.regs();client_regs=list(foreground);client_regs[6:10]=list(args)+[0]*(4-len(args));client_regs[16]=lookup[index][name];client_regs[17]=0x710;client_regs[18]=CLIENTSP
            r.write(CLIENTSP,w(CLIENTSTOP));assert r.command(f'Z0,{CLIENTSTOP:x},2')=='OK';r.setregs(client_regs)
            response=r.command('c');assert response.startswith(('T05','S05')),response;after=r.regs();assert after[16]==CLIENTSTOP and(expected is None or after[4]==expected)and after[:4]==client_regs[:4]and after[15]==0 and after[18]==CLIENTSP+4
            assert after[17]==0x710 if name.startswith('native_ros_')else after[17]&~15==0x710
            assert r.command(f'z0,{CLIENTSTOP:x},2')=='OK';r.setregs(foreground);return after[4]
        def consume_message(kind):
            client('native_ros_trcv_msg',[CLIENTOUT,1,0]);pointer=u32(r,CLIENTOUT);expected=STORAGE+(0x38 if kind=='disconnected'else 0x1c);assert pointer==expected
            payload=r.read(pointer,14);messages.append({'kind':kind,'payload':payload.hex()});assert payload[12:14]==(b'\x03\x04'if kind=='disconnected'else b'\x03\x03')
            client('native_ros_clr_flg',[1,0xffffefff]);r.write(STORAGE+1,b'\0')
            if kind!='disconnected':r.write(STORAGE+4,bytes([0x70,1,1]))
            events.append({'kind':'actual-ROS-mail-consumer','message':kind,'actual_trcv_msg_and_clr_flg':True})
        def deliver(regs,source,port,mask):
            nonlocal pending_irq
            bus.set_port(port,bus.shadow[port]|mask);pending_irq=list(regs);sp=regs[18]-8;r.write(sp,w(regs[17])+w(regs[16]));regs=list(regs);regs[16]=lookup[index]['native_usb_irq'];regs[17]=(regs[17]&~0x710)|0x600;regs[18]=sp;r.setregs(regs)
            events.append({'kind':'hardware-source-delivery','source':source,'actual_USB_IRQ_iset_flg':True})
        def step_vbus():
            assert r.command(f'z0,{vbus:x},2')=='OK';answer=r.command('s');assert answer.startswith(('T05','S05')),answer
            if'awatch:'in answer:bus.after(r.regs(),answer)
            assert r.command(f'Z0,{vbus:x},2')=='OK'
        client('native_usb_bot_init',[],None);events.append({'kind':'actual-C-startup','function':'native_usb_bot_init','return_contract':'void'})
        for _ in range(2):events.append({'kind':'actual-C-startup','function':'native_usb_test_ready','return':client('native_usb_test_ready',[],None)})
        try:
            while True:
                answer=r.command('c');assert answer.startswith(('T05','S05')),answer;after=r.regs();pc=after[16]
                if'awatch:'in answer:bus.after(after,answer);continue
                assert pc==vbus,(hex(pc),answer)
                if pending_irq is not None:
                    assert after==pending_irq,'actual IRQ must restore every foreground register and exact PSR/SP/PC';pending_irq=None;cpu_records.append({'roundtrip_all21_registers_exact':True});step_vbus();continue
                parent=u32(r,after[18])
                if parent not in sites:step_vbus();continue
                iterations+=1
                events.append({'kind':'actual-Task-iteration','ordinal':iterations})
                if iterations==18:
                    assert u32(r,DEV+8)==1 and r.read(DEV+0x54,1)==b'\0'and r.read(DEV+0x32,3)==b'\x02'*3,'reconnected task must execute real bus reset before fresh enumeration'
                    break
                if iterations==2:consume_message('connected')
                if iterations==14:consume_message('disconnected')
                if iterations==15:consume_message('connected-again')
                if iterations in [7,10]:
                    payload=bytes(bus.fifos[1]);assert r.read(DEV+0x32,1)==b'\x01'and len(payload)==(36 if iterations==7 else 13),(iterations,len(payload),r.read(DEV+0x32,1))
                    bus.fifos[1]=[];acks.append(payload.hex());events.append({'kind':'hardware-IN-packet-ACK','bytes':len(payload),'payload':payload.hex()});deliver(after,'EPa.IN_TranACK',8,32);continue
                if iterations==13:
                    bus.set_port(0x22,0);deliver(after,'SIE.VBUS_Changed detach',1,128);continue
                if iterations==14:
                    bus.set_port(0x22,0x81);deliver(after,'SIE.VBUS_Changed reconnect',1,128);continue
                if iterations==16:deliver(after,'SIE.DetectReset',1,32);continue
                step_vbus()
            if len(acks)!=2 or bytes.fromhex(acks[1])[:8]!=b'USBS'+struct.pack('<I',0x9288abcd):
                (out/'precondition-failure.json').write_text(json.dumps({'implementation':index,'IN_packets':acks,'events':events,'initial_CSW_signature_bytes':ram[DEV+0x1ac-RAM:DEV+0x1b0-RAM].hex(),'cause':'Synthetic configured fixture omitted the preceding BOT init; factory Task itself does not initialize CSW signature.'},indent=2)+'\n')
                raise AssertionError('CSW signature fixture precondition')
            assert len(messages)==3 and len(cpu_records)==5
            results.append({'events':events,'messages':messages,'IN_packets':acks,'hardware_IRQ_roundtrips':cpu_records,'RAM':r.read(RAM,RAMSIZE).hex(),'ROS':r.read(G,GS).hex(),'storage':r.read(STORAGE,128).hex(),'UI':r.read(UI,128).hex(),'register_fixture':r.read(REG,REGSIZE).hex(),'ports':r.read(0x1000000,256).hex(),'bus':bus.event()})
            raw_provenance.append({'implementation':index,'native_Task_vbus_return_sites':list(map(hex,sites)),'Task_stack_pointer_at_stop':hex(after[18])})
        finally:assert r.command(f'z0,{vbus:x},2')=='OK'
    if any(x!=results[0]for x in results[1:]):
        (out/'pipeline-first-difference.json').write_text(json.dumps({'results':results,'typed_CPU_provenance':raw_provenance},indent=2)+'\n');raise AssertionError('actual Task/IRQ/BOT/mail pipeline differs')
    return {'result':'PASS','completed_Task_iterations':17,'real_USB_IRQs':5,'real_ROS_mail_client_calls':6,'IN_payload_bytes':[36,13],'messages':results[0]['messages'],'typed_CPU_provenance':raw_provenance,'case_digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest(),'events':results[0]['events']}

def _exercise_task_constructor(guests,lookup,out):
    with gzip.open(ROOT/'firmware-rebuild/build/baseline/opcode-map.json.gz','rt')as f:op=json.load(f)['entries']
    body=config.SOURCE.read_bytes()[64:];im=Image(body,0x2000000,0x2000e54,0x209a000,op)
    start,end=0x20085ee,0x2008604;original=[];pc=start
    while pc<end:i=im.decode(pc);original.append(i);pc=i.end
    assert pc==end and len(body[start-im.base:end-im.base])==22
    assert [(i.address,immediate_value(i))for i in original if immediate_value(i)==0x20832bc]==[(0x20085f0,0x20832bc)]
    assert [(i.address,i.target)for i in original if i.relative]==[(0x20085fc,0x2092c36)]
    results=[];raw=[];negatives=[]
    for index,g in enumerate(guests):
        for stale in ([False]if index==0 else[False,True]):
            r=g.remote;ram,glob,ports,reg,ui=make_fixture(random.Random(928820));r.write(RAM,ram);r.write(G,glob)
            # Uncreated task3, an empty ready6 and a lower priority OTHER.
            for priority in range(8):r.write(READY+8*priority,w(READY+8*priority)*2)
            r.write(OTHER,w(READY+7*8)*2);r.write(READY+7*8,w(OTHER)*2);r.write(OTHER+60,bytes([7,7,0,1]))
            r.write(SELF,bytes(72));r.write(SELF,w(SELF)*2+w(SELF+8)*2);r.write(CURRENT,w(OTHER));r.write(STATUS,b'\x01')
            r.write(TOP-0x100,b'\x5a'*0x100);r.write(STACK,w(STOP));r.write(RET,bytes.fromhex('4006'))
            target=0x20832bc if stale else lookup[index]['native_usb_task'];blob=[]
            for ins in original:
                words=[0xc000|x for x in ins.ext]+[ins.word]
                if ins.address==0x20085f0:words=encode_immediate(ins,target)
                if ins.relative:words=encoded_branch(ins.word,ins.ext,PROBE+ins.pc-start,lookup[index]['native_ros_vcre_tsk'])
                blob.extend(words)
            r.write(PROBE,struct.pack('<'+'H'*len(blob),*blob));finish=PROBE+end-start
            regs=[0x13579bdf^i*0x01010101 for i in range(21)];regs[15]=0;regs[16]=PROBE;regs[17]=0x710;regs[18]=STACK;r.setregs(regs)
            api=lookup[index]['native_ros_vcre_tsk'];assert r.command(f'Z0,{api:x},2')=='OK'
            try:
                answer=r.command('c');at=r.regs();assert answer.startswith(('T05','S05'))and at[16]==api and at[6:10]==[3,target,7,TOP],(answer,at)
            finally:assert r.command(f'z0,{api:x},2')=='OK'
            assert r.command(f'Z0,{finish:x},2')=='OK'
            try:answer=r.command('c');at=r.regs();assert answer.startswith(('T05','S05'))and at[16]==finish and at[4]==0
            finally:assert r.command(f'z0,{finish:x},2')=='OK'
            assert u32(r,SELF+24)==target and u32(r,SELF+20)==TOP and r.read(SELF+60,4)==bytes([0,6,0,16])
            # Actual service, actual frame generation and ready queue insertion;
            # dispatch is held by the original ROS status bit until sys_sta.
            regs=at;regs[16]=lookup[index]['native_ros_sta_tsk'];regs[6:10]=[3,0,0,0];regs[17]=0x710;regs[18]=STACK;r.write(STACK,w(STOP));r.setregs(regs)
            answer=r.command('c');at=r.regs();assert answer.startswith(('T05','S05'))and at[16]==STOP and at[4]==0 and at[17]==0x710 and at[18]==STACK+4,(answer,at)
            initial=struct.unpack('<20I',r.read(TOP-80,80));assert initial[:2]==(0x5a5a5a5a,)*2 and initial[2:18]==(0,)*16 and initial[18:]==(16,target)
            assert u32(r,SELF+16)==TOP-80 and r.read(SELF+60,4)==bytes([6,6,1,3])and u32(r,CURRENT)==SELF
            regs=at;regs[16]=lookup[index]['native_ros_sys_sta'];regs[18]=STACK;r.write(STACK,w(STOP));r.setregs(regs)
            entries={target,lookup[index]['native_usb_task']}
            for pc in entries:assert r.command(f'Z0,{pc:x},2')=='OK'
            try:
                answer=r.command('c');at=r.regs();assert answer.startswith(('T05','S05'))and at[16]==target and at[:16]==[0]*16 and at[17]==16 and at[18]==TOP and at[19:21]==[0x5a5a5a5a]*2,(answer,list(map(hex,at)))
            finally:
                for pc in entries:assert r.command(f'z0,{pc:x},2')=='OK'
            assert r.read(SELF+60,4)==bytes([6,6,0,1])
            raw.append({'implementation':index,'deliberately_stale_constructor':stale,'R7_at_actual_vcre':hex(target),'TCB_entry':hex(u32(r,SELF+24)),'initial_frame_PC':hex(initial[19]),'dispatched_PC':hex(at[16]),'prepared_initial_frame':list(initial),'all21_dispatched_registers':at})
            if stale:negatives.append({'implementation':index,'stale_callback_reached_factory_PC':hex(at[16]),'expected_C_Task':hex(lookup[index]['native_usb_task']),'old_callback_rejected':at[16]!=lookup[index]['native_usb_task']});continue
            state=bytearray(r.read(SELF,72));struct.pack_into('<I',state,24,0)
            results.append({'TCB':state.hex(),'frame_typed_PC':list(initial[:-1])+['native_usb_task'],'dispatched_registers':at[:16]+['native_usb_task']+at[17:],'actual_vcre_sta_sys_sta_schedule_executed':True})
    assert len(results)==3 and all(x==results[0]for x in results[1:])
    assert len(negatives)==2 and all(x['old_callback_rejected']for x in negatives)
    return {'result':'PASS','positive_cases':3,'stale_constructor_negative_cases':negatives,'raw_typed_provenance':raw,'normalization':'Only TCB.entry24, initial frame.PC76 and observed PC after their actual provider identity checks. No value scanning; full PSR and all21 registers asserted.','actual_chain':['original typed callsite85EE..8604','native_ros_vcre_tsk','native_ros_sta_tsk','native_ros_sys_sta','native_ros_schedule_select/restore','RETI','native_usb_task entry'],'factory_TaskEntry399E_not_constructor_target':True}

def _exercise_IRQ_PSR(guests,lookup,out):
    records=[];counts=collections.Counter();rng=random.Random(92882064)
    for name in ['native_usb_dma_irq','native_usb_irq']:
        for high in [0,0x10,0x100,0x600,0x700,0x710]:
            for ccr in range(16):
                ram,glob,ports,reg,ui=make_fixture(rng);results=[]
                for index,g in enumerate(guests):
                    r=g.remote;r.write(RAM,ram);r.write(G,glob);r.write(REG,reg);r.write(STORAGE,bytes(128));r.write(UI,ui);r.write(APP,w(0));r.write(IRQ_SAMPLES,bytes(36));r.write(0x1000000,ports);r.write(0x40200,bytes(256));r.write(0x300f20,bytes(32));r.write(FSBUF,bytes(FSBUFSIZE))
                    bus=UsbBus(r,[],True,True);bus.windows.extend([(0x40200,bytearray(r.read(0x40200,256))),(0x300f20,bytearray(r.read(0x300f20,32)))])
                    def write_block(remote,regs):
                        # Physical leaf only. Real commit_write/raw_write and
                        # actual DMA vector wrapper execute above this call.
                        args=list(regs[6:10])
                        for j in range(4,15):regs[j]=0xa5c3e7f1^j*0x01010101
                        regs[19]=0xab987654;regs[20]=0x12345678;regs[17]^=15
                        return 0,{'physical-block-write':args,'all_caller_scratch_and_ALR_AHR_clobbered':True}
                    try:
                        _,events,_,regs=invoke(g,lookup[index][name],[],{lookup[index]['native_fs_block_write']:write_block},{},bus,irq=True,saved_psr=high|ccr)
                        results.append({'events':events,'full_PSR':regs[17],'RAM':r.read(RAM,RAMSIZE).hex(),'ROS':r.read(G,GS).hex(),'ports':r.read(0x1000000,256).hex(),'soc':r.read(0x40200,256).hex(),'register_fixture':r.read(REG,REGSIZE).hex()})
                    except BaseException as error:
                        (out/'IRQ-PSR-first-failure.json').write_text(json.dumps({'name':name,'target_psr':hex(high|ccr),'implementation':index,'error':repr(error)},indent=2)+'\n');raise
                assert all(x==results[0]for x in results[1:]),(name,high,ccr)
                counts[name]+=1;records.append({'function':name,'label':'full21-registers-PSR-'+hex(high|ccr),'target_PSR':high|ccr,'all21_registers_asserted':True,'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
    return {'result':'PASS','cases':records,'per_function':dict(counts),'all16_CCRs':True,'target_PSR_high_groups':[0,0x10,0x100,0x600,0x700,0x710],'no_CCR_masking':True}
def _release_mmio_watches(guests):
    for g in guests:
        ranges=getattr(g.remote,'_usb_task_watch_ranges',None)
        if ranges:
            for base,size in ranges:assert g.remote.command(f'z4,{base:x},{size:x}')=='OK'
            del g.remote._usb_task_watch_ranges

def _finish(result,per_function):
    result.update({'result':'PASS','per_function':per_function,'case_count':len(result['cases']),'function_calls':sum(per_function.values()),'intentional_differences':[]})
    return result

def exercise(guests,lookup,out,only=None):
    try:
        result=_exercise(guests,lookup,out)
        assert len(result['cases'])==sum(result['per_function'].values())==731
        return _finish(result,result['per_function'])
    finally:_release_mmio_watches(guests)

def exercise_task_context(guests,lookup,out,only=None):
    try:
        result=_exercise_task_context(guests,lookup,out)
        assert len(result['cases'])==6
        return _finish(result,dict(collections.Counter(row['function']for row in result['cases'])))
    finally:_release_mmio_watches(guests)

def exercise_task_pipeline(guests,lookup,out,only=None):
    try:
        result=_exercise_task_pipeline(guests,lookup,out)
        result['cases']=[{'function':'native_usb_task','label':'17-real-Task-loops-BOT-ROS-5IRQs-detach-reconnect','digest':result['case_digest']}]
        return _finish(result,{'native_usb_task':1})
    finally:_release_mmio_watches(guests)

def exercise_task_constructor(guests,lookup,out,only=None):
    try:
        result=_exercise_task_constructor(guests,lookup,out)
        result['cases']=[{'function':'native_usb_task','label':'typed-constructor-real-vcre-sta-sys-sta-RETI-Task','digest':hashlib.sha256(json.dumps(result,sort_keys=True).encode()).hexdigest()}]
        return _finish(result,{name:1 for name in ['native_ros_vcre_tsk','native_ros_sta_tsk','native_ros_sys_sta','native_usb_task']})
    finally:_release_mmio_watches(guests)

def exercise_IRQ_PSR(guests,lookup,out,only=None):
    try:
        result=_exercise_IRQ_PSR(guests,lookup,out)
        assert len(result['cases'])==192
        return _finish(result,result['per_function'])
    finally:_release_mmio_watches(guests)
