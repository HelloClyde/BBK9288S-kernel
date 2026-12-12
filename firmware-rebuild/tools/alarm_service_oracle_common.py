"""Local alarm oracle adapter; actual C/RTC can be observed without substitutes."""
import collections,gzip,hashlib,json,re,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
from test_c_recovery import config,STACK,STOP,ROOT
from test_system_c import OracleGuest,RET
from test_runtime_fs_traversal import ReservedRemote
from native_flow import Image
from fs_stream_oracle_common import REQUIRED_GUEST_QEMU_ARGS
DATA=0x27a0000;SIZE=0x1000;SDK_BASE=0x27d0000
PORTS=tuple(range(0x40151,0x4015b))+(0x40277,0x40287)
FLAGS=0x2380000
from rtc_driver_oracle_common import opcode_entries
def word(x):return struct.pack('<I',x&0xffffffff)
def words(*x):return b''.join(map(word,x))
class RtcBus:
    """After-access QEMU watches. No MMIO response/result/PC emulation."""
    def __init__(self,remote,stimulus=None):
        self.r=remote;self.stimulus=stimulus;self.operations=[];self.instructions=[];self.inputs=[];self.read_count=0
        self.shadow={a:remote.read(a,1)[0]for a in PORTS};self.active=[]
    def start(self):
        for a in PORTS:assert self.r.command(f'Z4,{a:x},1')=='OK';self.active.append(a)
    def close(self):
        for a in reversed(self.active):assert self.r.command(f'z4,{a:x},1')=='OK'
        self.active=[]
    def sync(self):self.shadow={a:self.r.read(a,1)[0]for a in PORTS}
    def after(self,registers,response):
        match=re.search(r'awatch:([0-9a-fA-F]+);',response);assert match,response
        address=int(match[1],16);assert address in PORTS
        pc=registers[16];image=Image(self.r.read(pc-8,16),pc-8,pc-8,pc+8,opcode_entries());ins=image.previous(pc)
        assert ins is not None,hex(pc)
        kind=ins.word&0xff00;base=(ins.word>>4)&15;value_register=ins.word&15
        assert kind in [0x2000,0x2400,0x3400,0xac00,0xb000],(hex(pc),ins.text,ins.ext,address)
        offset=ins.ext[0]if len(ins.ext)==1 else(ins.ext[0]<<13)|ins.ext[1]if ins.ext else 0
        if not(kind in[0x2000,0x2400]and base==value_register):
            assert (registers[base]+offset)&0xffffffff==address,(hex(pc),ins.text,address,list(map(hex,registers)))
        self.instructions.append({'pc_after':hex(pc),'access_instruction':hex(ins.address),'opcode':hex(ins.word),'EXT':list(ins.ext),'instruction':ins.text,'address':hex(address)})
        if kind in [0x2000,0x2400]:
            value=registers[value_register]&255;self.operations.append(['read',hex(address),value,1]);self.shadow[address]=value;self.read_count+=1
            if self.stimulus:self.stimulus(self,address)
        elif kind==0x3400:
            value=registers[value_register]&255;self.operations.append(['write',hex(address),value,1])
            if address==0x40151:self.sync()
            else:self.shadow[address]=self.r.read(address,1)[0]
        else:
            old=self.shadow[address];bit=1<<value_register;value=old|bit if kind==0xb000 else old&~bit
            self.operations.extend([['read',hex(address),old,1],['write',hex(address),value&255,1]])
            if address==0x40151:self.sync()
            else:self.shadow[address]=self.r.read(address,1)[0]

class RtcGuest:
    def __init__(self,raw,lookup,original,index,spec):
        self.raw=raw;self.remote=ReservedRemote(raw.remote);self.lookup=lookup;self.index=index
        self.void_entries=set(getattr(raw,'void_entries',set()))|{lookup[f['name']]for f in spec['functions']if f['return']=='void'}
        self.negative={a for n,a in original.items()if index and lookup[n]!=a}
        for a in self.negative:assert self.remote.command(f'Z0,{a:x},2')=='OK'
        self.entry_trace=[];self.raw_registers=[];self.boundary_handlers={};self.last_block_events=[];self.return_observers={}
    def run(self,address,args,*,trace=False,stimulus=None,psr=0,subject=None,observe=()):
        self.last_block_events=[]
        r=self.remote;before=[0x13579bdf^i*0x01010101 for i in range(21)]
        before[6:10]=list(args[:4])+[0]*(4-len(args[:4]));before[15]=0;before[16]=address;before[17]=psr;before[18]=STACK
        r.write(STACK,word(STOP)+words(*args[4:]));r.write(RET,b'\x40\x06');r.setregs(before)
        bus=RtcBus(r,stimulus)if trace else None
        positive={self.lookup[n]:n for n in [*observe,*([subject]if subject else[])]};required=subject
        if bus:bus.start()
        for at in positive:assert at not in self.negative and r.command(f'Z0,{at:x},2')=='OK'
        extra=set(self.return_observers)
        for at in extra:assert at not in self.negative and at not in positive and r.command(f'Z0,{at:x},2')=='OK'
        try:
            for _ in range(20000):
                response=r.command('c')
                if response.startswith('W'):self.raw.process.wait(timeout=10)
                assert response.startswith(('T05','S05')),response
                after=r.regs();pc=after[16]
                if pc==STOP:break
                assert pc not in self.negative,('old recovered body reached',hex(pc),list(map(hex,after)))
                if pc in extra:
                    self.return_observers[pc](r,after);assert r.command(f'z0,{pc:x},2')=='OK';extra.remove(pc)
                    response=r.command('s');assert response.startswith(('T05','S05'))
                    if 'awatch:'in response:assert bus is not None;bus.after(r.regs(),response)
                    continue
                if pc in self.boundary_handlers:
                    after[4]=self.boundary_handlers[pc](self,after);after[16]=RET;r.setregs(after);continue
                if 'awatch:'in response:assert bus is not None;bus.after(after,response);continue
                assert pc in positive,('unexpected stop',hex(pc),response)
                name=positive.pop(pc)
                self.entry_trace.append({'subject':name,'actual_entry':hex(pc),'first8':r.read(pc,8).hex(),'registers':after,'entry_stack32':r.read(after[18],32).hex(),'return_PC':hex(struct.unpack('<I',r.read(after[18],4))[0])})
                assert r.command(f'z0,{pc:x},2')=='OK'
                if name==required:required=None
                response=r.command('s');assert response.startswith(('T05','S05'))
                if 'awatch:'in response:assert bus is not None;bus.after(r.regs(),response)
            else:raise AssertionError('RTC stop budget 20000 exhausted')
            after=r.regs();assert after[16]==STOP
            if subject:assert required is None,('actual subject entry was never executed',subject)
            assert after[:4]==before[:4]and after[15]==0 and after[18]==STACK+4 and after[17]&~0x4f==psr&~0x4f,('ordinary C ABI',after,before)
            self.raw_registers.append({'before':before,'after':after})
            self.last_bus_instructions=bus.instructions if bus else[];self.last_stimuli=bus.inputs if bus else[]
            return None if address in self.void_entries else after[4],bus.operations if bus else[]
        except TimeoutError:
            r.sock.sendall(b'\x03')
            while r.recv_exact(1)!=b'$':pass
            payload=bytearray()
            while True:
                byte=r.recv_exact(1)
                if byte==b'#':break
                payload.extend(byte)
            assert int(r.recv_exact(2),16)==sum(payload)&255;r.sock.sendall(b'+')
            regs=r.regs();self.timeout_observation={'registers':regs,'stack':r.read(regs[18],160).hex(),'operations':bus.operations if bus else[]}
            raise
        finally:
            if self.raw.process.poll()is not None:r.active.clear()
            else:
                for at in extra:
                    if at in r.active:assert r.command(f'z0,{at:x},2')=='OK'
                for at in positive:
                    if at in r.active:assert r.command(f'z0,{at:x},2')=='OK'
                if bus:bus.close()
    def close(self):
        if self.raw.process.poll()is not None:self.remote.active.clear()
        else:self.remote.close()

def hardware_snapshot(g):return {hex(a):g.remote.read(a,1)[0]for a in PORTS}
def initialize(guests,lookup,minute=34,hour=5,days=44984):
    for i,g in enumerate(guests):
        g.remote.write(DATA,bytes([0xa5])*SIZE);g.remote.write(FLAGS,bytes([0x5a])*16)
        g.remote.write(FLAGS+13,b'\x01')
        # Complete actual-device preconditions: disable RTC sources and use a
        # nonmatching alarm while the counter is reset. Clear real W1C flags,
        # never synthesize an interrupt or replace a hardware read response.
        g.remote.write(0x40152,b'\0');g.remote.write(0x40159,b'\x3b');g.remote.write(0x4015a,b'\x17')
        g.run(lookup[i]['native_rtc_WriteCounters'],[12,minute,hour,days])
        # A stopped, explicitly programmed counter is the input to each case.
        # Subjects which start it still execute their actual control writes.
        g.remote.write(0x40151,b'\0');g.remote.write(0x40152,b'\x03')
        g.remote.write(0x40153,b'\xff');g.remote.write(0x40287,b'\x02')
        g.remote.write(FLAGS+10,b'\xa5')
