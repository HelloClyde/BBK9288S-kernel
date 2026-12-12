"""Complete8 GPIO status helpers; realQEMU RW byte/all256 inputs/fullR6.
No input load/store injection, no hardware LED/pin/device claim.
"""
import collections,gzip,hashlib,json,random,struct,re
from test_c_recovery import ROOT,config,STACK,STOP
from native_flow import Image
from build_system_c import immediate_value
_OP=None
PORT=0x40301
FAMILY_FUNCTIONS=('native_usb_gpio_bit0', 'native_usb_gpio_bit1', 'native_usb_gpio_bit2', 'native_usb_gpio_bit3', 'native_usb_gpio_bit4', 'native_usb_gpio_bit5', 'native_usb_gpio_bit6', 'native_usb_gpio_bit7')
VOID_CONTRACTS=FAMILY_FUNCTIONS
EXPECTED_COUNTS={'exercise': {'cases': 4144, 'function_calls': 4144}}
EXTRA_EXERCISES=()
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
def _exercise(guests,lookup,out,quick=False):
    rng=random.Random(928840301);records=[];counts=collections.Counter()
    def one(bit,before,enabled):
        name='native_usb_gpio_bit'+str(bit);results=[]
        for index,g in enumerate(guests):
            r=g.remote;r.write(PORT,bytes([before]));assert r.read(PORT,1)==bytes([before]);neighbor=r.read(PORT-1,4)
            bus=UsbBus(r);bus.windows.append((PORT-1,bytearray(neighbor)));bus.start();v=[0x13579bdf^i*0x01010101 for i in range(21)];v[6]=enabled;v[15]=0;v[16]=lookup[index][name];v[17]=0x710;v[18]=STACK;r.write(STACK,struct.pack('<I',STOP));r.setregs(v)
            while True:
                answer=r.command('c');assert answer.startswith(('T05','S05'));after=r.regs()
                if'awatch:'in answer:bus.after(after,answer);continue
                assert after[16]==STOP;break
            assert after[:4]==v[:4]and after[15]==0 and after[18]==STACK+4 and after[17]&~15==v[17]&~15
            actual=r.read(PORT,1)[0];assert actual==(before|1<<bit if enabled else before&~(1<<bit))
            memory=r.read(PORT-1,4);assert memory[0]==neighbor[0]and memory[2:]==neighbor[2:]
            results.append({'GPIO_neighborhood':memory.hex(),'operations':bus.event(),'defined_ABI_preserved':True,'IE_and_PSR_high_unchanged':True})
        if any(x!=results[0]for x in results[1:]):
            (out/'GPIO-first-difference.json').write_text(json.dumps({'name':name,'before':before,'enabled':enabled,'results':results},indent=2)+'\n');raise AssertionError(name+' differs')
        counts[name]+=1;records.append({'function':name,'before':before,'enabled':enabled,'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
        if len(records)%1000==0:print('GPIOthreeway PASS',len(records),flush=True)
    for bit in range(8):
        for before in(range(256)if not quick else[0,255]):
            for enabled in[0,1]:one(bit,before,enabled)
        for enabled in[0xffffffff,0x80000000,0x7fffffff,256,65536,0x1000000]:one(bit,rng.randrange(256),enabled)
    return {'result':'PASS','cases':records,'per_function':dict(counts),'all_byte_inputs':not quick,'arguments_are_full32bit':True,'no_MMIO_read_value_injection':True}
def _release_mmio_watches(guests):
    for g in guests:
        ranges=getattr(g.remote,'_usb_task_watch_ranges',None)
        if ranges:
            for base,size in ranges:assert g.remote.command(f'z4,{base:x},{size:x}')=='OK'
            del g.remote._usb_task_watch_ranges

def exercise(guests,lookup,out,only=None):
    try:
        result=_exercise(guests,lookup,out)
        assert len(result['cases'])==sum(result['per_function'].values())==4144
        result.update({'case_count':4144,'function_calls':4144,'intentional_differences':[]})
        return result
    finally:_release_mmio_watches(guests)
