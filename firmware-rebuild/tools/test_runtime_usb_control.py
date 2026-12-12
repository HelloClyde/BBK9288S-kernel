"""Complete EP0 standard/vendor/packet and controller init/detach closure.
Actual register/FIFO selftest, descriptor SRAM programming and all recovered
C providers execute. Explicit controller/MMIO/FIFO/status/VBUS fixtures only.
No USB wire, host enumeration, physical DMA/controller, NAND, GUI, task/IRQ
collection or reconnect-poller completion claim. Valid dispatcher states0..7;
factory diagnostic out-of-table continuations are outside strict equality.
"""
import collections,gzip,hashlib,json,random,struct,re
from test_c_recovery import ROOT,config,STACK,STOP
from test_system_c import RET
from native_flow import Image
from build_system_c import immediate_value
_OP=None
FAMILY_FUNCTIONS=('native_usb_init', 'native_usb_soc_init', 'native_usb_soc_hook', 'native_usb_controller_init', 'native_usb_hardware_init', 'native_usb_descriptor_init', 'native_usb_software_reset', 'native_usb_detach', 'native_usb_device_state_init', 'native_usb_storage_state_init', 'native_usb_init_hook', 'native_usb_register_test', 'native_usb_vbus', 'native_usb_ep0_step', 'native_usb_ep0_setup', 'native_usb_ep0_in_start', 'native_usb_ep0_in_wait', 'native_usb_ep0_out_wait', 'native_usb_ep0_out_read', 'native_usb_ep0_commit_out', 'native_usb_ep0_command', 'native_usb_ep0_status_start', 'native_usb_ep0_status_wait', 'native_usb_test_mode', 'native_usb_standard_request', 'native_usb_vendor_request', 'native_usb_get_status', 'native_usb_clear_feature', 'native_usb_set_feature', 'native_usb_set_address', 'native_usb_get_descriptor', 'native_usb_get_configuration', 'native_usb_set_configuration', 'native_usb_get_interface', 'native_usb_set_interface', 'native_usb_reject_request', 'native_usb_vendor_out', 'native_usb_vendor_in', 'native_usb_configure_endpoints')
VOID_CONTRACTS=('native_usb_init', 'native_usb_soc_init', 'native_usb_soc_hook', 'native_usb_controller_init', 'native_usb_hardware_init', 'native_usb_descriptor_init', 'native_usb_software_reset', 'native_usb_detach', 'native_usb_device_state_init', 'native_usb_storage_state_init', 'native_usb_init_hook', 'native_usb_ep0_step', 'native_usb_ep0_setup', 'native_usb_ep0_in_start', 'native_usb_ep0_in_wait', 'native_usb_ep0_out_wait', 'native_usb_ep0_out_read', 'native_usb_ep0_commit_out', 'native_usb_ep0_command', 'native_usb_ep0_status_start', 'native_usb_ep0_status_wait', 'native_usb_test_mode', 'native_usb_configure_endpoints')
EXPECTED_COUNTS={'exercise': {'cases': 977, 'function_calls': 977}}
EXTRA_EXERCISES=()
DEV=0x2308c00;RAM=0x2308b00;RAMSIZE=0x10b00;REG=0x27a0000;REGSIZE=0x9000;BOT=0x2318dcc;DATA=BOT+36;STORAGE=0x2268200
class UsbBus:
    def __init__(self,remote,fifo_input=None,trace_dma=False,controller=False):
        global _OP
        if _OP is None:
            with gzip.open(ROOT/'firmware-rebuild/build/baseline/opcode-map.json.gz','rt')as f:_OP=json.load(f)['entries']
        self.r=remote;self.shadow=bytearray(remote.read(0x1000000,256));self.operations=[];self.input=list(fifo_input or[]);self.used=0;self.last_regs=None;self.last_pc=None
        self.windows=[(0x1000000,self.shadow)]
        self.controller=controller;self.fifos=[list(fifo_input or[])]+[[]for _ in range(4)];self.descriptors=bytearray(4096);self.latch=[None,None]
        self.fault_read=None;self.read_sequences={}
        if trace_dma:self.windows.append((0x27a0000,bytearray(remote.read(0x27a0000,0x9000))))
    def start(self):
        # This QEMU reports the watch range's start. One-byte USB watches give
        # the exact port even when a load overwrites its pointer GPR. They are
        # installed once per private guest; no instruction is skipped/replayed.
        ranges=([(0x1000000+i,1)for i in range(256)]+[(base,len(memory))for base,memory in self.windows[1:]])if self.controller else[(base,len(memory))for base,memory in self.windows]
        previous=getattr(self.r,'_usb_control_watch_ranges',None)
        if previous is None:
            for base,size in ranges:assert self.r.command(f'Z4,{base:x},{size:x}')=='OK'
            self.r._usb_control_watch_ranges=ranges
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
        if width==1 and address-0x1000000 in {0,1,3,4,7,8,9,10,11}:
            # Pinned QEMU exposes flat register storage. Model the independent
            # project hardware fixture's status W1C after observing write intent.
            assert actual==bytes([value&255]),('QEMU status-register behavior changed',hex(address),actual,value)
            actual=bytes([old&~value&255]);self.r.write(address,actual)
        memory[index:index+width]=actual
    @staticmethod
    def fifo_id(join):return 4 if join&8 else 3 if join&4 else 2 if join&2 else 1 if join&1 else 0
    def set_port(self,p,value):self.shadow[p]=value&255;self.r.write(0x1000000+p,bytes([value&255]))
    def read_effect(self,address,value):
        p=address-0x1000000
        if self.controller:
            if p in self.read_sequences:
                queue=self.read_sequences[p];assert queue,('hardware read sequence exhausted',hex(p));value=queue.pop(0);self.set_port(p,value)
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
            assert match and any(int(match.group(1),16)==origin and origin<=address<origin+size for origin,size in self.r._usb_control_watch_ranges),(hex(pc),ins.text,hex(address),response,'CPU watchpoint window mismatch')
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

def setup(type,request,value=0,index=0,length=0):return struct.pack('<BBHHH',type,request,value,index,length)

def invoke(g,address,args,handlers,observers,bus,terminal=None):
    r=g.remote;v=[0x13579bdf^i*0x01010101 for i in range(21)];v[6:10]=list(args[:4])+[0]*(4-len(args[:4]));v[15]=0;v[16]=address;v[17]=0;v[18]=STACK
    r.write(STACK,w(STOP)+b''.join(w(x)for x in args[4:]));r.write(RET,bytes.fromhex('4006'));r.setregs(v);active=set(handlers)|set(observers);events=[]
    if terminal:active.add(terminal)
    for pc in active:assert r.command(f'Z0,{pc:x},2')=='OK'
    bus.start()
    try:
        while True:
            answer=r.command('c');assert answer.startswith(('T05','S05')),answer;after=r.regs();pc=after[16]
            if'awatch:'in answer:bus.after(after,answer);continue
            if pc==STOP or pc==terminal:break
            if pc in observers:
                events.append(observers[pc](r,after));assert r.command(f'z0,{pc:x},2')=='OK';active.remove(pc);continue
            assert pc in handlers,(hex(address),hex(pc),answer)
            value,event=handlers[pc](r,after);events.append(event);after[4]=value&0xffffffff;after[16]=RET;r.setregs(after)
        if terminal:
            assert pc==terminal;events.append({'kind':'native-terminal-loop','returned':False})
        else:assert after[:4]==v[:4]and after[15]==0 and after[18]==STACK+4,('callee-save/SP',hex(address),list(map(hex,after)))
        events.append(bus.event());return None if address in g.void_entries else after[4],events,after[17]&0x10
    finally:
        bus.finish()
        for pc in active:assert r.command(f'z0,{pc:x},2')=='OK'

def _exercise_core(guests,lookup,out,quick=False):
    rng=random.Random(1139288);counts=collections.Counter();records=[]
    factory_metadata=guests[0].remote.read(0x224d948,52);factory_endpoints=guests[0].remote.read(0x224d954,16)
    with gzip.open(ROOT/'firmware-rebuild/build/baseline/opcode-map.json.gz','rt')as f:op=json.load(f)['entries']
    terminals=[]
    for i,g in enumerate(guests):
        entry=lookup[i]['native_usb_test_mode'];image=Image(g.remote.read(entry,512),entry,entry,entry+512,op)
        loops=[ins.address for ins in image.trace(entry)['instructions'].values()if ins.relative and ins.target==ins.address]
        assert len(loops)==1,loops;terminals.append(loops[0])
    def one(name,args=(),fix=(),label='',reset=True,fifo=(),fault=None,controller=True,reads=None,terminal_path=False):
        if reset:
            ram=bytearray(rng.getrandbits(8)for _ in range(RAMSIZE));ports=bytearray(256);reg=bytes(rng.getrandbits(8)for _ in range(REGSIZE))
            def put(at,b):ram[at-RAM:at-RAM+len(b)]=b
            for o,v in [(0x31,0),(0x32,2),(0x33,2),(0x34,2),(0x35,0),(0x36,0),(0x38,0),(0x54,2),(0x68,0),(0x69,0),(0x76,0),(0x17c,0),(0x181,8),(0x188,0)]:put(DEV+o,bytes([v]))
            put(DEV+0xc,w(REG));put(DEV+0x6c,w(DATA));put(DEV+0x70,h(0)+h(0)+h(0));put(DEV+0x56,h(64)+h(82));put(DEV+0x5c,h(114)+h(118)+h(136)+h(218));put(DEV+0x64,bytes.fromhex('810283'))
            put(DEV+0x182,h(64)+h(64)+h(2));put(BOT,w(DEV+0x1cc)+w(0x10000)+w(512)+w(DATA)+w(0)*3);put(BOT+28,bytes(8));put(BOT+0x824,w(0)+w(0x224d86c)+w(0x224d890)+bytes([12,0,0,0]))
            ports[0x30:0x38]=setup(0x80,8,length=1);ports[0x3f]=8
            for g in guests:
                r=g.remote;r.write(RAM,ram);r.write(REG,reg);r.write(STORAGE,bytes(128));r.write(0x1000000,ports);r.write(0x40200,bytes(256));r.write(0x300f20,bytes(32));r.write(0x23918ec,bytes(4));r.write(0x23918dc,b''.join(w(p)for p in [0x224d8c8,0x224d8cc,0x224d8e0,0x224d934,0x224d8cc]))
                r.write(0x224d948,factory_metadata)
        for g in guests:
            for at,b in fix:g.remote.write(at,b)
        results=[]
        for i,g in enumerate(guests):
            bus=UsbBus(g.remote,list(fifo),trace_dma=True,controller=controller);bus.fault_read=fault
            bus.read_sequences={p:list(values)for p,values in(reads or{}).items()}
            # Real platform access values/order are observed as well.
            bus.windows.extend([(0x40200,bytearray(g.remote.read(0x40200,256))),(0x300f20,bytearray(g.remote.read(0x300f20,32)))])
            try:value,events,ie=invoke(g,lookup[i][name],list(args),{}, {},bus,terminals[i]if name=='native_usb_test_mode'or terminal_path else None)
            except BaseException as e:
                (out/'CPU-exception.json').write_text(json.dumps({'name':name,'label':label,'implementation':i,'error':repr(e)},indent=2)+'\n');raise
            r=g.remote;results.append({'return':value,'events':events,'IE':ie,'ram':r.read(RAM,RAMSIZE).hex(),'register_fixture':r.read(REG,REGSIZE).hex(),'storage':r.read(STORAGE,128).hex(),'ports':r.read(0x1000000,256).hex(),'soc':r.read(0x40200,256).hex(),'clock':r.read(0x300f20,32).hex(),'string_table':r.read(0x23918dc,20).hex()})
        if any(x!=results[0]for x in results[1:]):
            diffs=[]
            for i in [1,2]:
                for key,at in [('ram',RAM),('register_fixture',REG),('storage',STORAGE),('ports',0x1000000),('soc',0x40200),('clock',0x300f20),('string_table',0x23918dc)]:
                    a,b=map(bytes.fromhex,[results[0][key],results[i][key]]);diffs.extend({'implementation':i,'region':key,'address':hex(at+j),'original':x,'C':b[j]}for j,x in enumerate(a)if x!=b[j])
            (out/'first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':list(args),'differences':diffs,'results':results},indent=2)+'\n');raise AssertionError(name+' '+label+' differs')
        counts[name]+=1;records.append({'function':name,'label':label,'return':value,'events':events,'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
        if len(records)%20==0:print('EP0/controller three-way PASS',len(records),flush=True)
        return value
    family=[{'name':name}for name in FAMILY_FUNCTIONS]
    for f in family:
        name=f['name']
        one(name,[0]if name in ['native_usb_register_test','native_usb_configure_endpoints']else(),label='entry-'+name)
    if quick:return {'cases':records,'per_function':dict(counts)}
    # Each standard handler's valid shape, state gate and every setup byte.
    valid=[('get_status',setup(0x80,0,length=2)),('clear_feature',setup(0,1,value=1)),('set_feature',setup(0,3,value=1)),
        ('set_address',setup(0,5,value=127)),('get_descriptor',setup(0x80,6,value=0x100,length=18)),
        ('get_configuration',setup(0x80,8,length=1)),('set_configuration',setup(0,9,value=1)),
        ('get_interface',setup(0x81,10,length=1)),('set_interface',setup(1,11))]
    for suffix,packet in valid:
        name='native_usb_'+suffix
        for state in [0,1,2,255]:
            one(name,fix=[(0x1000030,packet),(DEV+0x54,bytes([state])),(DEV+0x70,h(int.from_bytes(packet[6:8],'little')))],label=f'{suffix}-device-state-{state}')
        for offset in range(8):
            altered=bytearray(packet);altered[offset]^=0x80 if offset==0 else 1
            one(name,fix=[(0x1000030,altered),(DEV+0x70,h(int.from_bytes(altered[6:8],'little')))],label=f'{suffix}-setup-byte-{offset}')
    for request in range(256):
        one('native_usb_standard_request',fix=[(0x1000031,bytes([request])),(DEV+0x54,b'\0')],label=f'standard-all-opcodes-{request}')
    for op in [0,6,7,255]:
        for direction in [0,0x80]:
            for length in [0,1,255,256,257,511,512,65535]:
                one('native_usb_vendor_request',fix=[(0x1000030,setup(direction|0x40,op,length=length))],label=f'vendor-{op}-{direction}-{length}')
    # Endpoint feature scan preserves duplicate address matches, STALL gates,
    # toggles, BOT recovery flags and the native two-byte reply bookkeeping.
    for handler,op in [('get_status',0),('clear_feature',1),('set_feature',3)]:
        for address in [0,0x81,2,0x83,255]:
            for halted in [0,1]:
                for command in [0,1,3]:
                    fixes=[(0x1000030,setup(0x82 if op==0 else 2,op,index=address,length=2 if op==0 else 0)),(0x1000040,bytes([halted]*3)),(DEV+0x36,bytes([command]))]
                    one('native_usb_'+handler,fix=fixes,label=f'endpoint-{handler}-{address}-{halted}-{command}')
        one('native_usb_'+handler,fix=[(0x1000030,setup(0x82 if op==0 else 2,op,index=0x81,length=2 if op==0 else 0)),(DEV+0x64,b'\x81'*3),(0x1000040,b'\x01\x00\x01')],label=f'endpoint-{handler}-duplicate-descriptors')
    for dtype in [0,1,2,3,4,255]:
        for index in [0,3,4,5]:
            for length in [0,1,8,18,255,65535]:
                one('native_usb_get_descriptor',fix=[(0x1000030,setup(0x80,6,value=(dtype<<8)|index,length=length)),(DEV+0x70,h(length))],label=f'descriptor-{dtype}-{index}-{length}')
    # Native eight-state transitions, event ordering, retries and new SETUP.
    for state,events in [(2,[0,4,6,7,255]),(3,[0,1,3,255]),(7,[0,1,3,4,6,255])]:
        for event in events:
            for retry in [0,2,3,255]:
                for flags in [0,1]:
                    one('native_usb_ep0_step',fix=[(DEV+0x31,bytes([state])),(DEV+0x17c,bytes([event])),(DEV+0x76,bytes([retry])),(DEV+0x68,bytes([flags])),(0x1000007,b'\x0c')],label=f'ep0-state-{state}-event-{event}-retry-{retry}-setup-{flags}')
    for maximum in [0,1,8,64,255]:
        for length in [0,1,7,8,9,64,65,255]:
            one('native_usb_ep0_in_start',fix=[(DEV+0x181,bytes([maximum])),(DEV+0x74,h(length))],label=f'IN-packet-{maximum}-{length}')
    for length in [0,1,8,65,256]:
        for count in [0,1,8,64,257]:
            fifo=list((j*17+9)&255 for j in range(count))
            one('native_usb_ep0_out_read',fix=[(DEV+0x72,h(length)),(DEV+0x74,h(length))],fifo=fifo,label=f'OUT-packet-{count}-remaining-{length}')
    for destination in [DEV+0x6c,DEV+0x74,DEV+0x70,DATA]:
        one('native_usb_ep0_out_read',fix=[(DEV+0x6c,w(destination)),(DEV+0x74,h(3))],fifo=[0x25],label=f'OUT-output-alias-{destination}')
        one('native_usb_ep0_in_start',fix=[(DEV+0x6c,w(destination)),(DEV+0x74,h(3))],label=f'IN-source-alias-{destination}')
    for command in [0,1,2,3,255]:
        for pattern in [bytes(12),bytes([0x1d,4])+bytes(10),bytes(range(12))]:
            one('native_usb_ep0_command',fix=[(DEV+0x36,bytes([command])),(DEV+0x7c,pattern),(DEV+0x4c,b'\x01')],label=f'command-{command}-{pattern[:2].hex()}')
    for flags in [0,4,0xff]:
        for direction in [0,128]:
            one('native_usb_ep0_status_start',fix=[(DEV+0x68,bytes([flags])),(0x1000039,bytes([direction])),(0x1000007,b'\x27')],label=f'status-direction-{direction}-flags-{flags}')
    for port in [0x18,0x38,0x9c,0x97,0x51,0x83]:
        one('native_usb_register_test',[0],fault=(port,1),label=f'real-selftest-fault-port-{port}')
    for register in [0,2,4,6]:one('native_usb_test_mode',fix=[(0x1000024,bytes([register]))],label=f'test-mode-terminal-{register}')
    one('native_usb_test_mode',reads={0x22:[128,128,0]},label='test-mode-actual-VBUS-loop-to-terminal')
    one('native_usb_ep0_status_wait',fix=[(DEV+0x17c,b'\x04'),(DEV+0x68,b'\x08')],reads={0x22:[128,0]},terminal_path=True,label='status-completion-calls-real-nonreturning-test-mode')
    for handler,op in [('clear_feature',1),('set_feature',3)]:
        one('native_usb_'+handler,fix=[(0x1000030,setup(0,op,value=1)),(0x224d94f,b'\xe0'),(DEV+0x68,b'\xff')],label=handler+'-explicit-remote-wakeup-capability-metadata-fixture')
    for state in [0,1,2,255]:
        for protocol in [0x50,0]:
            fix=[(DEV+0x54,bytes([state])),(0x224d96b,bytes([protocol])),(0x224d970,w(0x27b1000)),(0x27b1000,factory_endpoints+bytes.fromhex('0705830302000100'))]
            one('native_usb_configure_endpoints',[0],fix=fix,label=f'endpoint-metadata-protocol-{protocol}-device-state-{state}')
    for host,total,remaining,maximum in [(16,8,0,8),(9,8,0,8),(9,7,0,8),(1,0,0,0),(16,8,1,8),(65535,65534,0,255)]:
        one('native_usb_ep0_in_wait',fix=[(DEV+0x17c,b'\x04'),(DEV+0x70,h(host)+h(total)+h(remaining)),(DEV+0x181,bytes([maximum]))],label=f'IN-completion-short-packet-{host}-{total}-{remaining}-{maximum}')
    # Real initialization -> setup -> all data/status transitions -> detach ->
    # reinitialize. Host events are explicit inputs, not an enumeration claim.
    for repeat in range(2):
        one('native_usb_init',label=f'lifecycle-{repeat}-real-controller-init')
        one('native_usb_get_descriptor',fix=[(0x1000030,setup(0x80,6,value=0x100,length=18)),(DEV+0x70,h(18))],reset=False,label=f'lifecycle-{repeat}-descriptor-request')
        one('native_usb_ep0_in_start',reset=False,label=f'lifecycle-{repeat}-descriptor-SRAM-arm')
        one('native_usb_detach',reset=False,label=f'lifecycle-{repeat}-detach')
        one('native_usb_init',reset=False,label=f'lifecycle-{repeat}-reinitialize')
    for kind,packet in [('address',setup(0,5,value=42)),('configuration',setup(0,9,value=1)),('get-configuration',setup(0x80,8,length=1)),('vendor-out',setup(0x40,6,length=12)),('ADSC',setup(0x21,0,length=12))]:
        fixes=[(0x1000030,packet),(DEV+0x31,b'\0'),(DEV+0x69,b'\x01'if kind=='ADSC'else b'\0'),(DEV+0x54,b'\x01'if kind=='address'else b'\x02')]
        one('native_usb_ep0_step',fix=fixes,label='chain-'+kind+'-real-SETUP-dispatch')
        if packet[6:8]!=b'\0\0':
            if packet[0]&128:
                one('native_usb_ep0_step',reset=False,label='chain-'+kind+'-real-IN-start')
                one('native_usb_ep0_step',fix=[(DEV+0x17c,b'\x04')],reset=False,label='chain-'+kind+'-IN-completed')
            else:
                # Start OUT with the first packet directly in the controller FIFO.
                one('native_usb_ep0_step',reset=False,fifo=list(range(12)),label='chain-'+kind+'-actual-OUT-FIFO')
                one('native_usb_ep0_step',reset=False,label='chain-'+kind+'-commit-OUT')
        one('native_usb_ep0_step',reset=False,label='chain-'+kind+'-status-arm')
        one('native_usb_ep0_step',fix=[(DEV+0x17c,b'\x04')],reset=False,label='chain-'+kind+'-status-complete')
    return {'cases':records,'per_function':dict(counts)}
def _release_mmio_watches(guests):
    for g in guests:
        ranges=getattr(g.remote,'_usb_control_watch_ranges',None)
        if ranges:
            for base,size in ranges:assert g.remote.command(f'z4,{base:x},{size:x}')=='OK'
            del g.remote._usb_control_watch_ranges
def exercise(guests,lookup,out,only=None):
    try:
        result=_exercise_core(guests,lookup,out)
        assert len(result['cases'])==sum(result['per_function'].values())==977
        result.update({'result':'PASS','case_count':977,'function_calls':977,'intentional_differences':[]})
        return result
    finally:
        # Per-byte watches persist across this family's cases only. Remove
        # them before other families reuse the private stopped guests.
        _release_mmio_watches(guests)
