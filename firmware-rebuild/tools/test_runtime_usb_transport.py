"""Complete BOT/SCSI/class and bulk packet policy. Real decoded-CBW C,
state/command/status/packet/DMA-register algorithms execute. Explicit block,
status W1C, FIFO byte, tick and IRQ/task-front-end completion fixtures only.
No host enumeration, DMA engine, USB wire, physical device, NAND or complete
reconnect/standard-EP0/USB-IRQ-front-end claim. Native valid state/object domains;
diagnostic HALT continuations outside typed state tables are not equivalence inputs.
"""
import collections,gzip,hashlib,json,random,struct
from test_c_recovery import ROOT,config,STACK,STOP
from test_system_c import RET
from native_flow import Image
from build_system_c import immediate_value
_OP=None
FAMILY_FUNCTIONS=('native_usb_tick_reset', 'native_usb_tick_finish', 'native_usb_trace_noop', 'native_usb_clear_sense', 'native_usb_sense_length', 'native_usb_sense_opcode', 'native_usb_sense_lba', 'native_usb_sense_field', 'native_usb_sense_lun', 'native_usb_sense_parameter', 'native_usb_sense_saving', 'native_usb_sense_changed', 'native_usb_sense_reset', 'native_usb_raw_read', 'native_usb_raw_write', 'native_usb_tick_expired', 'native_usb_check', 'native_usb_test_ready', 'native_usb_request_sense', 'native_usb_inquiry', 'native_usb_read_capacity', 'native_usb_read_format_capacities', 'native_usb_mode_select', 'native_usb_prevent_allow', 'native_usb_unknown_command', 'native_usb_read10', 'native_usb_seek10', 'native_usb_start_stop', 'native_usb_verify10', 'native_usb_write10', 'native_usb_commit_mode_select', 'native_usb_compare_mode_page', 'native_usb_mode_sense', 'native_usb_find_mode_page', 'native_usb_bot_step', 'native_usb_bot_wait_cbw', 'native_usb_bot_dispatch', 'native_usb_bot_wait_data', 'native_usb_bot_wait_csw', 'native_usb_prepare_csw', 'native_usb_bot_init', 'native_usb_setup_dma', 'native_usb_stop_dma', 'native_usb_class_request', 'native_usb_bot_reset_request', 'native_usb_adsc_request', 'native_usb_send_diagnostic', 'native_usb_bulk_in', 'native_usb_bulk_in_start', 'native_usb_bulk_in_wait', 'native_usb_bulk_out', 'native_usb_bulk_out_start', 'native_usb_bulk_out_wait', 'native_usb_commit_write')
VOID_CONTRACTS=('native_usb_tick_reset', 'native_usb_tick_finish', 'native_usb_trace_noop', 'native_usb_clear_sense', 'native_usb_sense_length', 'native_usb_sense_opcode', 'native_usb_sense_lba', 'native_usb_sense_field', 'native_usb_sense_lun', 'native_usb_sense_parameter', 'native_usb_sense_saving', 'native_usb_sense_changed', 'native_usb_sense_reset', 'native_usb_find_mode_page', 'native_usb_bot_step', 'native_usb_bot_wait_cbw', 'native_usb_bot_dispatch', 'native_usb_bot_wait_data', 'native_usb_bot_wait_csw', 'native_usb_prepare_csw', 'native_usb_bot_init', 'native_usb_setup_dma', 'native_usb_stop_dma', 'native_usb_bulk_in', 'native_usb_bulk_in_start', 'native_usb_bulk_in_wait', 'native_usb_bulk_out', 'native_usb_bulk_out_start', 'native_usb_bulk_out_wait', 'native_usb_commit_write')
EXPECTED_COUNTS={'exercise':{'cases':962,'function_calls':962},'exercise_DMA_IRQ_ABI':{'cases':4,'function_calls':8},'exercise_state_byte_view':{'cases':5,'function_calls':5}}
REQUIRED_C_PROVIDERS=('native_usb_ie_clear','native_fs_block_read','native_fs_block_write','native_usb_dma_irq')
EXTRA_EXERCISES=('exercise_DMA_IRQ_ABI','exercise_state_byte_view')
RAM=0x2308b00;RAMSIZE=0x10b00;DEV=0x2308c00;BOT=0x2318dcc;DATA=BOT+36
REG=0x27a0000;REGSIZE=0x9000;STORAGE=0x2268200;FIFO=0x1000083
class UsbBus:
    def __init__(self,remote,fifo_input=None,trace_dma=False):
        global _OP
        if _OP is None:
            with gzip.open(ROOT/'firmware-rebuild/build/baseline/opcode-map.json.gz','rt')as f:_OP=json.load(f)['entries']
        self.r=remote;self.shadow=bytearray(remote.read(0x1000000,256));self.operations=[];self.input=list(fifo_input or[]);self.used=0;self.last_regs=None;self.last_pc=None
        self.windows=[(0x1000000,self.shadow)]
        if trace_dma:self.windows.append((0x27a0000,bytearray(remote.read(0x27a0000,0x9000))))
    def start(self):
        for base,memory in self.windows:assert self.r.command(f'Z4,{base:x},{len(memory):x}')=='OK'
    def finish(self):
        for base,memory in self.windows:assert self.r.command(f'z4,{base:x},{len(memory):x}')=='OK'
    def store_effect(self,address,value,width,memory,index):
        old=int.from_bytes(memory[index:index+width],'little');actual=self.r.read(address,width)
        if width==1 and address-0x1000000 in {0,1,3,4,7,8,9,10,11}:
            # Pinned QEMU exposes flat register storage. Model the independent
            # project hardware fixture's status W1C after observing write intent.
            assert actual==bytes([value&255]),('QEMU status-register behavior changed',hex(address),actual,value)
            actual=bytes([old&~value&255]);self.r.write(address,actual)
        memory[index:index+width]=actual
    def after(self,registers):
        # QEMU stops AFTER the access and reports nextPC, as separately proved.
        # Do not single-step or skip any original/C business instruction.
        r=self.r;pc=registers[16];image=Image(r.read(pc-128,144),pc-128,pc-128,pc+16,_OP);ins=image.previous(pc)
        assert ins is not None,hex(pc)
        word=ins.word;base=(word>>4)&15;value_register=word&15
        offset=ins.ext[0]if len(ins.ext)==1 else(ins.ext[0]<<13)|ins.ext[1]if ins.ext else 0
        kind=word&0xff00
        assert kind in [0x2000,0x2400,0x3000,0x3400,0x3c00,0xb000,0xac00,0xa800],(hex(pc),ins.text,ins.ext)
        address=(registers[base]+offset)&0xffffffff
        if kind in [0x2000,0x2400,0x3000]and base==value_register:
            # The executed load overwrote its own pointer register. Recover
            # only straight-line LI/MOV/ADD/SUB address construction, with a
            # backwards register-value map. Never guess a matching word.
            known=list(registers[:16]);known[base]=None;wanted=base;delta=offset;at=ins.address;address=None
            if self.last_regs is not None and self.last_pc<=at:
                # Reuse the actual earlier CPU value only after proving no
                # intervening instruction can change that pointer register.
                cursor=at;unchanged=True
                while cursor>self.last_pc:
                    prior=image.previous(cursor)
                    if prior is None:unchanged=False;break
                    store='['in prior.text and'['in prior.text.split(',',1)[0]
                    writes=prior.base in ['ld.w','ld.ub','ld.uh','ld.b','ld.h','add','sub','and','or','xor','not','sll','srl','sra']and not store
                    if(writes and(prior.word&15)==base)or prior.base in ['call','call.d','ret','reti','popn']:
                        unchanged=False;break
                    cursor=prior.address
                if unchanged and cursor==self.last_pc:address=(self.last_regs[base]+offset)&0xffffffff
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
            assert address is not None,(hex(pc),ins.text,'unresolved pre-load pointer construction')
        window=next(((origin,memory)for origin,memory in self.windows if origin<=address<origin+len(memory)),None)
        assert window is not None,(hex(pc),ins.text,hex(address),list(map(hex,registers)))
        origin,memory=window;index=address-origin;width=4 if kind in [0x3000,0x3c00]else 1;mask=(1<<(width*8))-1
        if kind in [0x2000,0x2400,0x3000]:
            value=registers[value_register]&mask
            if address==0x1000083 and self.input:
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
        assert not self.input or self.used==len(self.input),('unused FIFO bytes',self.used,len(self.input))
        return{'kind':'MMIO-transactions','operations':self.operations,'FIFO_fixture_bytes_consumed':self.used,
            'policy':'Actual instructions execute; post-load FIFO bytes and status W1C effects are explicit bus fixtures. Every read/write value, width and order is compared; optional DMA register fixture is watched too.'}

def w(v):return struct.pack('<I',v&0xffffffff)

def h(v):return struct.pack('<H',v&65535)

def u32(r,a):return struct.unpack('<I',r.read(a,4))[0]

def invoke(g,address,args,handlers,observers,bus=None):
    r=g.remote;v=[0x13579bdf^i*0x01010101 for i in range(21)];v[6:10]=list(args[:4])+[0]*(4-len(args[:4]));v[15]=0;v[16]=address;v[17]=0;v[18]=STACK
    r.write(STACK,w(STOP)+b''.join(w(x)for x in args[4:]));r.write(RET,bytes.fromhex('4006'));r.setregs(v)
    active=set(handlers)|set(observers);events=[]
    for pc in active:assert r.command(f'Z0,{pc:x},2')=='OK'
    if bus:bus.start()
    try:
        while True:
            answer=r.command('c');assert answer.startswith(('T05','S05')),answer
            after=r.regs();pc=after[16]
            if pc==STOP:break
            if'awatch:'in answer:
                assert bus is not None;bus.after(after);continue
            if pc in observers:
                events.append(observers[pc](r,after));assert r.command(f'z0,{pc:x},2')=='OK';active.remove(pc);continue
            assert pc in handlers,(hex(address),hex(pc),answer)
            result,event=handlers[pc](r,after);events.append(event);after[4]=result&0xffffffff;after[16]=RET;r.setregs(after)
        assert after[:4]==v[:4]and after[15]==0 and after[18]==STACK+4,('callee-save/SP',hex(address),list(map(hex,after)))
        if bus:events.append(bus.event())
        return None if address in g.void_entries else after[4],events,after[17]&0x10
    finally:
        if bus:
            try:bus.finish()
            except(ConnectionError,OSError):pass
        for pc in active:
            try:assert r.command(f'z0,{pc:x},2')=='OK'
            except(ConnectionError,OSError):pass

def _usb_block_targets(lookup):
    # The C adapters call the linked FS providers. Stop at those providers,
    # not at the original addresses left behind by the overlapping ROM.
    keys=('native_fs_block_read','native_fs_block_write')
    targets=[tuple(values[name]for name in keys)for values in lookup]
    original=(0x2081e62,0x2081ec0)
    if len(targets)!=3 or targets[0]!=original:
        raise ValueError('USB block reference requires the original and two C layouts')
    for pair in targets[1:]:
        if len(set(pair))!=2 or set(pair)&set(original) or any(not x or x&1 for x in pair):
            raise ValueError('USB block fixture requires distinct relocated C entries')
    return targets

def _exercise_core(guests,lookup,out,bus_only=False):
    blocks=_usb_block_targets(lookup)
    rng=random.Random(9288);counts=collections.Counter();records=[]
    pages=guests[0].remote.read(0x224d86c,36)
    def one(name,args=(),fix=(),label='',reset=True,opcode=0,interface=0,host=0,length=0,flags=0,media=0,block_result=0,clock=True,busy=False,trace_bus=False,fifo_input=None,trace_dma=False):
        if reset:
            ram=bytearray(rng.getrandbits(8)for _ in range(RAMSIZE));reg=bytes(rng.getrandbits(8)for _ in range(REGSIZE));storage=bytes(128);ports=bytearray(256)
            def put(at,data):ram[at-RAM:at-RAM+len(data)]=data
            for off,value in [(0x32,2),(0x33,2),(0x34,0),(0x35,0),(0x36,2),(0x38,0),(0x3d,1),(0x4c,0),(0x54,2),(0x69,interface),(0x77,0),(0x78,0),(0x17d,0),(0x17e,0)]:put(DEV+off,bytes([value]))
            put(DEV+0x0c,w(REG));put(DEV+0x44,w(0));put(DEV+0x48,w(DATA+8));put(DEV+0x182,h(64));put(DEV+0x1bc,bytes([opcode])+bytes(15))
            put(DEV+0x1c8,bytes(3));put(DEV-0x20,w(0));put(DEV-8,w(0x31415926))
            put(BOT,b''.join(w(x)for x in [DEV+0x1cc,0x10000,512,DATA,host,length,length]));put(BOT+28,bytes([media,0,0,0,flags,0,0,0]))
            put(BOT+0x824,w(0)+w(0x224d86c)+w(0x224d890)+bytes([12,0,0,0]));put(DATA,bytes(8)+pages+bytes(2048-44))
            cbw=struct.pack('<4sIIBBB',b'USBC',0x12345678,host,0x80 if flags&0x40 else 0,0,12)+bytes([opcode])+bytes(15);put(DEV+0x18c,cbw)
            ports[0x30:0x38]=bytes.fromhex('a1fe000000000100');ports[0x83]=0x5a;ports[0x84]=0;ports[0x85]=32;ports[0x92]=0x80 if busy else 0
            for g in guests:g.remote.write(RAM,ram);g.remote.write(REG,reg);g.remote.write(STORAGE,storage);g.remote.write(0x1000000,ports);g.remote.write(0x23918ec,b'\0')
        for g in guests:
            for at,data in fix:g.remote.write(at,data)
        results=[]
        for i,g in enumerate(guests):
            bus=UsbBus(g.remote,fifo_input,trace_dma)if trace_bus else None
            def block(kind):
                def call(r,v):
                    a=list(v[6:10]);size=min((a[2]*512)&0xffffffff,4096)
                    event={'kind':kind,'args':a,'busy':u32(r,DEV-0x20),'return':block_result}
                    if kind=='block-read'and not block_result:r.write(a[3],bytes((j*17+a[1])&255 for j in range(size)))
                    if kind=='block-write':event['input_sha256']=hashlib.sha256(r.read(a[3],size)).hexdigest()
                    return block_result,event
                return call
            handlers={blocks[i][0]:block('block-read'),blocks[i][1]:block('block-write')}
            def advance_clock(r,v):
                r.write(DEV+0x3d,b'\x01')
                if bus:bus.operations.append(['hardware-tick',1])
                return{'kind':'hardware-tick','value':1,'actual_tick_body_executed':True}
            def abort_done(r,v):
                old=r.read(0x1000092,1)[0];r.write(0x1000092,bytes([old&0x7f]))
                if bus:bus.shadow[0x92]=old&0x7f;bus.operations.append(['hardware-DMA-abort-completed',old,old&0x7f])
                return{'kind':'hardware-DMA-abort-completed','before':old,'after':old&0x7f,'actual_CPU_bridge_executed':True}
            observers={lookup[i]['native_usb_tick_expired']:advance_clock}if clock else{}
            if busy:observers[lookup[i]['native_usb_ie_clear']]=abort_done
            try:value,events,ie=invoke(g,lookup[i][name],[x&0xffffffff for x in args],handlers,observers,bus)
            except BaseException as error:
                (out/'CPU-exception.json').write_text(json.dumps({'function':name,'label':label,'implementation':i,'error':repr(error)},indent=2)+'\n');raise
            results.append({'return':value,'events':events,'IE':ie,'ram':g.remote.read(RAM,RAMSIZE).hex(),'register_fixture':g.remote.read(REG,REGSIZE).hex(),
                'storage':g.remote.read(STORAGE,128).hex(),'ports':g.remote.read(0x1000000,256).hex(),'capacity_seen':g.remote.read(0x23918ec,1).hex()})
        if any(x!=results[0]for x in results[1:]):
            differences=[]
            for i in [1,2]:
                for key,start in [('ram',RAM),('register_fixture',REG),('storage',STORAGE),('ports',0x1000000),('capacity_seen',0x23918ec)]:
                    a,b=map(bytes.fromhex,[results[0][key],results[i][key]])
                    differences.extend({'implementation':i,'region':key,'address':hex(start+j),'original':x,'C':b[j]}for j,x in enumerate(a)if x!=b[j])
            (out/'first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':list(args),'differences':differences,'results':results},indent=2)+'\n')
            raise AssertionError(name+' '+label+' differs; retained first-difference.json')
        counts[name]+=1;records.append({'function':name,'label':label,'return':value,'events':results[0]['events'],'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
        if len(records)%25==0:print('USB three-way PASS',len(records),flush=True)
        return value
    def bus_cases():
        ack=[(0x1000008,bytes.fromhex('cba55a'))]
        for flags in [0,0x40]:
            for size in [0,1,0xffffffff]:one('native_usb_setup_dma',length=size,flags=flags,trace_bus=True,trace_dma=True,label=f'bus-DMA-register-policy-{flags}-{size}')
        for flags in [0,0x80]:
            for packet in [0,1,16,64]:
                for size in [0,1,17,65]:
                    one('native_usb_bulk_in_start',fix=ack+[(DEV+0x182,h(packet))],length=size,flags=flags,trace_bus=True,label=f'bus-IN-{flags}-{packet}-{size}')
            for count in [0,1,3,64,65]:
                for size in [0,3,64,128]:
                    data=[(i*29+7)&255 for i in range(count)]if not flags and count<=size else None
                    one('native_usb_bulk_out_start',fix=ack+[(0x1000084,h(count)[::-1])],length=size,flags=flags,trace_bus=True,fifo_input=data,label=f'bus-OUT-{flags}-{count}-{size}')
        for side,events in [('in',[0,4,6,7,255]),('out',[0,1,3,8,255])]:
            for event in events:
                for interface in [0,1]:
                    for retry in [0,2,3]:
                        fixes=ack+[(DEV+(0x17d if side=='in'else 0x17e),bytes([event])),(DEV+(0x77 if side=='in'else 0x78),bytes([retry])),(STORAGE+8,w(256)+w(1))]
                        one('native_usb_bulk_'+side+'_wait',fix=fixes,interface=interface,trace_bus=True,label=f'bus-{side}-wait-{event}-{interface}-{retry}')
        for busy in [False,True]:
            one('native_usb_bot_reset_request',fix=ack+[(0x1000030,bytes.fromhex('21ff000000000000'))],trace_bus=True,busy=busy,label=f'bus-reset-{busy}')
        for size,flags in [(36,0),(36,0x40),(0,0),(35,0x40)]:
            one('native_usb_bot_dispatch',fix=ack+[(DEV+0x1c0,b'\x24')],opcode=0x12,host=size,flags=flags,trace_bus=True,label=f'bus-phase-mismatch-{size}-{flags}')
        for destination in [BOT+12,BOT+24]:
            one('native_usb_bulk_out_start',fix=[(BOT+12,w(destination)),(0x1000084,h(1)[::-1])],length=1,trace_bus=True,fifo_input=[7],label=f'bus-OUT-destination-alias-{destination}')
        one('native_usb_bulk_in_start',fix=[(BOT+12,w(BOT+12))],length=3,trace_bus=True,label='bus-IN-source-alias-data-pointer')
        # Actual CBW FIFO→decode→command→fragmented IN data→CSW→next command.
        for command in [0x12,0x2a,0x55]:
            one('native_usb_bot_init',fix=[(DEV+0x182,h(16))],trace_bus=True,label=f'chain-{command}-init')
            # Consume the real reset unit-attention through actual SCSI checks.
            one('native_usb_test_ready',reset=False,trace_bus=True,label=f'chain-{command}-unit-attention')
            one('native_usb_test_ready',reset=False,trace_bus=True,label=f'chain-{command}-ready')
            cdb=bytearray(16);cdb[0]=command
            size=36 if command==0x12 else 512 if command==0x2a else 20
            if command==0x12:cdb[4]=36
            elif command==0x2a:cdb[2:6]=(256).to_bytes(4,'big');cdb[8]=1
            else:cdb[8]=20
            cbw=struct.pack('<4sIIBBB',b'USBC',0xabcdef00+command,size,0x80 if command==0x12 else 0,0,12)+cdb
            one('native_usb_bot_step',reset=False,trace_bus=True,label=f'chain-{command}-arm-CBW')
            one('native_usb_bulk_out_start',fix=[(0x1000084,h(31)[::-1])],reset=False,trace_bus=True,fifo_input=list(cbw),label=f'chain-{command}-actual-CBW-FIFO')
            for phase in ['decode','accept-command','dispatch']:
                one('native_usb_bot_step',reset=False,trace_bus=True,label=f'chain-{command}-{phase}')
            if command==0x12:
                for packet in range(3):
                    one('native_usb_bulk_in_start',reset=False,trace_bus=True,label=f'chain-INQUIRY-data-packet-{packet}')
                    one('native_usb_bulk_in_wait',fix=[(DEV+0x17d,b'\x04')],reset=False,trace_bus=True,label=f'chain-INQUIRY-IRQ-completion-{packet}')
            elif command==0x2a:
                one('native_usb_bulk_out_start',reset=False,trace_bus=True,trace_dma=True,label='chain-WRITE10-DMA-register-start')
                payload=bytes((i*7)&255 for i in range(512))
                one('native_usb_bulk_out_wait',fix=[(DEV+0x1cc,payload),(DEV+0x17e,b'\x08')],reset=False,trace_bus=True,trace_dma=True,label='chain-WRITE10-device-DMA-fixture-complete-real-block-commit')
            else:
                payload=bytes(8)+pages[:12]
                for index,data in enumerate([payload[:7],payload[7:14],payload[14:]]):
                    one('native_usb_bulk_out_start',fix=[(0x1000084,h(len(data))[::-1])],reset=False,trace_bus=True,fifo_input=list(data),label=f'chain-MODESELECT-data-packet-{index}')
                    if index<2:one('native_usb_bulk_out_wait',fix=[(DEV+0x17e,b'\x01')],reset=False,trace_bus=True,label=f'chain-MODESELECT-IRQ-completion-{index}')
            one('native_usb_bot_step',reset=False,trace_bus=True,label=f'chain-{command}-finish-data-build-CSW')
            one('native_usb_bulk_in_start',reset=False,trace_bus=True,label=f'chain-{command}-actual-CSW-FIFO')
            one('native_usb_bulk_in_wait',fix=[(DEV+0x17d,b'\x04')],reset=False,trace_bus=True,label=f'chain-{command}-CSW-IRQ-completion')
            one('native_usb_bot_step',reset=False,trace_bus=True,label=f'chain-{command}-accept-next-CBW')
        one('native_usb_bot_reset_request',fix=[(0x1000030,bytes.fromhex('21ff000000000000')),(DEV+0x35,b'\x02')],trace_bus=True,label='reset-mid-data-preserves-stock-BOT-phase')
        one('native_usb_bot_step',reset=False,trace_bus=True,label='after-reset-mid-data-keeps-native-wait-state')
        one('native_usb_bot_step',fix=[(DEV+0x54,b'\0')],reset=False,trace_bus=True,label='configuration-gate-disconnected')
    if bus_only:
        bus_cases();return{'cases':records,'per_function':dict(counts)}
    # Every entry, then meaningful original-protocol edge matrices.
    new=[{'name':name}for name in FAMILY_FUNCTIONS]
    for f in new:
        name=f['name'];args=[0]if name in ['native_usb_find_mode_page','native_usb_check','native_usb_tick_expired','native_usb_trace_noop']else[0x31415926,256,1,DEV+0x1cc]if name in ['native_usb_raw_read','native_usb_raw_write']else[]
        entry_fix=[(DEV+(0x32 if name=='native_usb_bulk_in'else 0x33),b'\0')]if name in ['native_usb_bulk_in','native_usb_bulk_out']else[]
        one(name,args,entry_fix,label='entry-'+name)
    for interface in [0,1,2]:
        for direction in [0,1,255]:
            for host,length,flags,media,op,lun in [(0,0,0,0,0,0),(1,1,0x40,0,0x12,0),(1,1,0,0,0x28,0),(1,2,0,0,0x28,0),(0xffffffff,0xffffffff,0x40,1,3,0),(0,0,0,1,0x28,0),(0,0,0,0,0x28,0xe0)]:
                one('native_usb_check',[direction],[(DEV+0x1bd,bytes([lun]))],interface=interface,host=host,length=length,flags=flags,media=media,opcode=op,label=f'check-{interface}-{direction}-{host}-{length}-{flags}-{media}-{op}-{lun}')
    operations=['native_usb_test_ready','native_usb_request_sense','native_usb_inquiry','native_usb_read_capacity','native_usb_read_format_capacities','native_usb_mode_select','native_usb_prevent_allow','native_usb_unknown_command','native_usb_read10','native_usb_seek10','native_usb_start_stop','native_usb_verify10','native_usb_write10']
    for name in operations:
        for media in [0,1]:
            for count in [0,1,2,0xffff]:
                one(name,fix=[(DEV+0x1c0,b'\x24'),(DEV+0x1c3,bytes([count>>8,count&255]))],interface=1,media=media,label=f'scsi-legacy-{name}-{media}-{count}')
    for page in [0,1,8,0x1b,0x3f,0xff,0x101]:one('native_usb_find_mode_page',[page],label=f'find-page-{page}')
    for page in [0,1,8,0x1b,0x3f]:
        for pc in [0,0x40,0x80,0xc0]:
            for allocation in [0,8,20,44]:
                one('native_usb_mode_sense',fix=[(DEV+0x1be,bytes([page|pc])),(DEV+0x1c3,h(allocation)[::-1])],interface=1,label=f'mode-sense-{page}-{pc}-{allocation}')
    for length in [0,1,7,8,9,12,19,20,32,44,45]:one('native_usb_commit_mode_select',length=length,label=f'mode-select-commit-{length}')
    for status in [0,1,2,3,255]:
        for host,length in [(0,0),(1,2),(0xffffffff,1),(1,0xffffffff)]:one('native_usb_prepare_csw',fix=[(DEV+0x4c,bytes([status]))],host=host,length=length,flags=0xff,label=f'csw-{status}-{host}-{length}')
    for flags in [0,1,0x3f,0x40,0x80,0xff]:one('native_usb_bot_init',flags=flags,label=f'bot-init-{flags}')
    for flags in [0,0x40,0x80,0xc0]:
        for length in [0,1,0xffffffff]:one('native_usb_setup_dma',length=length,flags=flags,label=f'dma-register-{flags}-{length}')
    for name in ['native_usb_raw_read','native_usb_raw_write']:
        for sector in [0,254,255,256,0xffffffff]:
            for count in [0,1,2,257]:one(name,[0x31415926,sector,count,DEV+0x1cc],label=f'block-adapter-{name}-{sector}-{count}')
    for flags in [0,1,2,3,0xff]:
        for interface in [0,1]:
            for complete in [0,1]:one('native_usb_bot_wait_cbw',fix=[(DEV+0x38,bytes([flags]))],interface=interface,flags=complete,label=f'wait-cbw-{flags}-{interface}-{complete}')
    for opcode in range(256):one('native_usb_bot_dispatch',opcode=opcode,interface=1,label=f'dispatch-all-opcodes-{opcode}')
    for busy in [False,True]:
        one('native_usb_bot_reset_request',fix=[(0x1000030,bytes.fromhex('21ff000000000000'))],busy=busy,label=f'BOT-reset-busy-{busy}')
        one('native_usb_send_diagnostic',fix=[(DEV+0x1bd,b'\x04'+b'\xff'*10)],busy=busy,label=f'diagnostic-selftest-reset-busy-{busy}')
    for request,interface,packet in [(0xfe,0,bytes.fromhex('a1fe000000000100')),(0xff,0,bytes.fromhex('21ff000000000000')),(0,1,bytes.fromhex('2100000000000c00'))]:
        one('native_usb_class_request',fix=[(0x1000030,packet)],interface=interface,label=f'class-request-valid-{request}')
        for byte in [0,2,3,4,5,6,7]:
            bad=bytearray(packet);bad[byte]^=0x80 if byte==0 else 1
            one('native_usb_class_request',fix=[(0x1000030,bytes(bad))],interface=interface,label=f'class-request-reject-{request}-{byte}')
        for bm_type in [1,0x21,0x41,0x61,0x81,0xa1,0xc1,0xe1]:
            extra=bytearray(packet);extra[0]=bm_type
            one('native_usb_class_request',fix=[(0x1000030,bytes(extra))],interface=interface,label=f'class-bmRequestType-quirk-{request}-{bm_type}')
    for length in [0,1,12,16,17,33,255]:
        for direction in [0,0x80]:
            raw=struct.pack('<4sIIBBB',b'USBC',0x89abcdef,0xfedcba98,direction,0,length)+bytes((i*11)&255 for i in range(255))
            one('native_usb_decode_cbw',fix=[(DEV+0x18c,raw)],flags=0xa5,label=f'actual-decode-reuse-overlap-{length}-{direction}')
    for signature,lun in [(b'BAD!',0),(b'USBC',1),(b'USBC',255)]:
        raw=struct.pack('<4sIIBBB',signature,0x12345678,36,0x80,lun,6)+bytes.fromhex('120000002400')+bytes(10)
        one('native_usb_decode_cbw',fix=[(DEV+0x18c,raw)],trace_bus=True,label=f'bad-CBW-stall-{signature}-{lun}')
    for counter in [0,2,3,254,255]:one('native_usb_test_ready',fix=[(BOT+0x831,bytes([counter]))],label=f'ready-counter-wrap-{counter}')
    for name in ['native_usb_read10','native_usb_write10','native_usb_verify10']:
        for lba,count,last,sector in [(0,0,0,512),(0xffffffff,2,0,0),(0xffffffff,1,0xffffffff,0x80000000),(1,0xffff,0xffffffff,0xffffffff)]:
            one(name,fix=[(DEV+0x1be,lba.to_bytes(4,'big')),(DEV+0x1c3,count.to_bytes(2,'big')),(BOT+4,w(last)),(BOT+8,w(sector))],interface=1,label=f'wrapped-LBA-and-byte-count-{name}-{lba}-{count}-{last}-{sector}')
    assert one('native_usb_raw_read',[0x31415926,256,1,DEV+0x1cc],block_result=1,label='original-read-adapter-discards-block-failure')==0
    assert one('native_usb_raw_write',[0x31415926,256,1,DEV+0x1cc],block_result=1,label='original-write-adapter-discards-block-failure')==0
    assert one('native_usb_read10',fix=[(DEV+0x1be,(256).to_bytes(4,'big')),(DEV+0x1c3,b'\0\1')],interface=1,block_result=1,label='READ10-retains-success-after-adapter-discards-block-failure')==1
    tail=bytes(range(16));one('native_usb_bot_init',fix=[(DEV+0x1bc,tail),(DEV+0x4c,b'\x02'),(DEV+0x35,b'\x03')],flags=0xff,label='init-clears-12B-CDB-then-overlapping-sense3-preserves-byte15-status-phase')
    for g in guests:
        assert g.remote.read(DEV+0x1bc+12,4)==b'\0\0\0'+tail[15:]and g.remote.read(DEV+0x4c,1)==b'\x02'and g.remote.read(DEV+0x35,1)==b'\x03'and g.remote.read(BOT+32,1)==b'\x3e'
    bus_cases()
    return {'cases':records,'per_function':dict(counts)}
def exercise(guests,lookup,out,only=None):
    result=_exercise_core(guests,lookup,out)
    assert len(result['cases'])==sum(result['per_function'].values())==962
    result.update({'result':'PASS','case_count':962,'function_calls':962,'intentional_differences':[]})
    return result

def exercise_DMA_IRQ_ABI(guests,lookup,out,only=None):
    with gzip.open(ROOT/'firmware-rebuild/build/baseline/opcode-map.json.gz','rt')as f:op=json.load(f)['entries']
    from typed_usb_vectors import audit_cpu_entry
    blocks=_usb_block_targets(lookup)
    if len(guests)!=len(lookup):
        raise ValueError('USB DMA guest/layout mismatch')
    records=[]
    entries=[values['native_usb_dma_irq']for values in lookup]
    if entries[0]!=0x2083956 or entries[0] in entries[1:]:
        raise ValueError('USB DMA IRQ requires its actual linked entry')
    for g,pc,targets in zip(guests,entries,lookup):
        # Execute the real 24-byte provider, including its native CALL.
        # This also works for the independently loaded C probe, which
        # shares the stock vector table but has its own provider address.
        code=Image(g.remote.read(pc,24),pc,pc,pc+24,op)
        audit_cpu_entry(code,pc,pc+24,'usb_irq_register_frame',targets['native_usb_commit_write'])
    for sector,count in [(0,1),(255,2),(256,1),(0xffffffff,0)]:
            results=[]
            for i,g in enumerate(guests):
                r=g.remote;r.write(RAM,bytes(RAMSIZE));r.write(REG,bytes(REGSIZE));r.write(STORAGE,bytes(128));r.write(DEV+0x0c,w(REG));r.write(DEV-8,w(0x31415926));r.write(STORAGE+8,w(sector)+w(count));r.write(DEV+0x1cc,bytes((k*13)&255 for k in range(4096)))
                v=[0x13579bdf^k*0x01010101 for k in range(21)];v[15]=0;v[16]=entries[i];v[17]=0x10;v[18]=STACK;target_psr=0x6f
                r.write(STACK,w(target_psr)+w(STOP));r.write(RET,bytes.fromhex('4006'));r.setregs(v)
                boundary=blocks[i][1]
                observers={lookup[i]['native_usb_commit_write'],lookup[i]['native_usb_raw_write']};stops=observers|{boundary}
                if i:stops|={0x2085bee,0x208206a,0x2081ec0}
                for pc in stops:assert r.command(f'Z0,{pc:x},2')=='OK'
                active=set(stops);events=[];seen=set()
                while True:
                    answer=r.command('c');assert answer.startswith(('T05','S05')),answer
                    got=r.regs();pc=got[16]
                    if pc==STOP:break
                    if i:assert pc not in {0x2085bee,0x208206a,0x2081ec0},('legacy business body reached',hex(pc))
                    if pc in observers:
                        seen.add(pc);assert r.command(f'z0,{pc:x},2')=='OK';active.remove(pc);continue
                    assert pc==boundary
                    args=list(got[6:10]);events.append({'kind':'block-write-boundary','args':args,'busy':struct.unpack('<I',r.read(DEV-0x20,4))[0],
                        'deliberately_clobbered':'caller-savedR4..R14,ALR,AHR and low4CCR; callee-saveR0..R3/R15/SP preserved'})
                    for index in range(4,15):got[index]=0xa5b60000+index
                    got[19]=0x0badf00d;got[20]=0x87654321;got[17]=(got[17]&~15)|11
                    got[4]=0;got[16]=RET;r.setregs(got)
                for pc in active:assert r.command(f'z0,{pc:x},2')=='OK'
                assert seen==observers
                assert len(events)==(0 if sector==0 else 1)
                assert got[:16]==v[:16]and got[19:21]==v[19:21]and got[17]==target_psr and got[18]==STACK+8,(i,'full interrupted context',list(map(hex,got)),list(map(hex,v)))
                results.append({'events':events,'registers_R0_R15':got[:16],'ALR_AHR':got[19:21],'target_PSR':got[17],'SP_delta':got[18]-STACK,
                    'ram':r.read(RAM,RAMSIZE).hex(),'register_fixture':r.read(REG,REGSIZE).hex(),'storage':r.read(STORAGE,128).hex()})
            assert results[0]==results[1]==results[2],(sector,count)
            records.append({'sector':hex(sector),'count':hex(count),'events':results[0]['events'],'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest(),
                'all16_registers_ALR_AHR_full_PSR_restored':True,'RETI_SP_delta':8,'actual_C_commit_and_raw_write_executed':True,'legacy_entries_rejected':True})

    cases=[{**row,'function':'native_usb_commit_write','label':'DMA-IRQ LBA '+row['sector']+' count '+row['count']}for row in records]
    return {'result':'PASS','cases':cases,'case_count':4,'function_calls':8,'per_function':{'native_usb_commit_write':4,'native_usb_raw_write':4},'intentional_differences':[],
        'scope':'Actual DMA IRQ entry and checked CALL for each layout, through commit/raw-write; all16regs/ALR/AHR/PSR/SP+8 strict; block leaf fixture only.'}

def exercise_state_byte_view(guests,lookup,out,only=None):
    records=[];counts=collections.Counter()
    for length in [None,12,16,34,255]:
        results=[]
        name='native_usb_bot_init'if length is None else'native_usb_decode_cbw'
        for i,g in enumerate(guests):
            r=g.remote;r.write(RAM,bytes(RAMSIZE));r.write(DEV+0x1bc,bytes(range(0x10,0x20)));r.write(DATA,b'\xa5');r.write(DATA+2047,b'\x5a')
            r.write(BOT+32,b'\xff');r.write(DEV+0x4c,b'\x02');r.write(DEV+0x35,b'\x03')
            windows=[(DEV+0x1bc,16)]
            if length is None:windows.extend([(DATA,1),(DATA+2047,1)])
            else:
                raw=struct.pack('<4sIIBBB',b'USBC',0x12345678,36,0x80,0,length)+bytes((k+0x10)&255 for k in range(255))
                r.write(DEV+0x18c,raw);r.write(DEV+0x1c8,bytes.fromhex('aabbcc'))
            before=[r.read(at,size)for at,size in windows];previous=list(before);events=[]
            v=[0x13579bdf^k*0x01010101 for k in range(21)];v[15]=0;v[16]=lookup[i][name];v[17]=0;v[18]=STACK
            r.write(STACK,w(STOP));r.setregs(v)
            for at,size in windows:assert r.command(f'Z2,{at:x},{size:x}')=='OK'
            try:
                while True:
                    packet=r.command('c');assert packet.startswith(('T05','S05')),packet
                    got=r.regs()
                    if got[16]==STOP:break
                    assert'watch:'in packet,packet
                    changed=[]
                    for index,(at,size)in enumerate(windows):
                        now=r.read(at,size);changed.extend([hex(at+j),now[j]]for j,old in enumerate(previous[index])if old!=now[j]);previous[index]=now
                    assert len(changed)==1,('unexpected grouped/same-byte write',length,i,changed)
                    events.append(changed[0])
                assert got[:4]==v[:4]and got[15]==0 and got[18]==STACK+4
            finally:
                for at,size in windows:assert r.command(f'z2,{at:x},{size:x}')=='OK'
            if length is None:
                expected=[[hex(DEV+0x1bc+k),0]for k in range(12)]+[[hex(DATA),0],[hex(DATA+2047),0]]+[[hex(DEV+0x1bc+k),0]for k in range(12,15)]
                assert events==expected
                assert r.read(DEV+0x1bc,16)==bytes(15)+b'\x1f'
                assert r.read(DEV+0x4c,1)==b'\x02'and r.read(DEV+0x35,1)==b'\x03'and r.read(BOT+32,1)==b'\x3e'
                result=None
            else:
                expected=bytes((k%33+0x10)&255 for k in range(length));assert r.read(DEV+0x1bc,length)==expected
                if length==12:assert r.read(DEV+0x1c8,3)==bytes.fromhex('aabbcc')
                if length>=15:assert r.read(DEV+0x1c8,3)==bytes.fromhex('1c1d1e')
                assert got[4]==DEV+0x1bc+length-1
                result=got[4]
            memory=r.read(RAM,RAMSIZE);results.append({'return':result,'writes':events,'CDB16':r.read(DEV+0x1bc,16).hex(),'sense3':r.read(DEV+0x1c8,3).hex(),'state_sha256':hashlib.sha256(memory).hexdigest()})
        assert results[0]==results[1]==results[2],length
        counts[name]+=1;records.append({'function':name,'label':'whole-state byte view '+str(length),'return':results[0]['return'],'events':results[0]['writes'],'CDB16':results[0]['CDB16'],'sense3':results[0]['sense3'],
            'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
    return{'result':'PASS','cases':records,'case_count':len(records),'function_calls':len(records),'per_function':dict(counts),'intentional_differences':[],
        'scope':'Whole-state byte views, not12B subarray traversal.17 ordered init writes observed(CDB12,data endpoints,sense3), decode12/16/34/255 preserves raw forward overlap33B apart and sense aliases. No business instruction is skipped.'}
