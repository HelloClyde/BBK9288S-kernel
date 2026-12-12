"""Actual entry/return execution, full raw21 diagnostics and temporary old guards."""
import collections,gzip,hashlib,json,struct,re
from pathlib import Path
from test_c_recovery import config,STACK,STOP,ROOT
from test_system_c import RET
from test_runtime_fs_traversal import ReservedRemote
from fs_stream_oracle_common import REQUIRED_GUEST_QEMU_ARGS
DATA=0x27a0000;SIZE=0x2000;FMT=DATA+0x1000;ARGS=DATA+0x1200;TEXT=DATA+0x1400;STATE=DATA+0x1600;BUFFER=DATA+0x1700
def word(x):return struct.pack('<I',x&0xffffffff)
def words(*x):return b''.join(map(word,x))
def double(x):return struct.unpack('<II',struct.pack('<d',x))

class FormatGuest:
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
        assert not trace and stimulus is None,"formatter has no RTC/MMIO read model"
        bus=None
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
