"""Exact frozen20 hardware/CPU/test-data fixture; never a firmware algorithm."""
import collections,gzip,hashlib,json,random,struct,re
from test_c_recovery import ROOT,config,STACK,STOP
from test_system_c import RET
from native_flow import Image
from build_system_c import immediate_value
_OP=None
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
