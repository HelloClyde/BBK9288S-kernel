"""Observe actual console entries and packet returns without replacing results."""
import struct
class ConsoleTrace:
    def __init__(self,remote,lookup,legacy=()):
        self.remote=remote;self.lookup=lookup;self.legacy=set(legacy);self.entries={lookup[n]:n for n in ('native_runtime_printf','native_runtime_fprintf','native_format_core','native_format_emit_packet')};self.returns={};self.events=[];self.spans=[];self.owned=set()
        for at in self.legacy|self.entries.keys():self.add(at)
    def __getattr__(self,name):return getattr(self.remote,name)
    def add(self,at):
        assert self.remote.command(f'Z0,{at:x},2')=='OK';self.owned.add(at)
    def remove(self,at):
        assert at in self.owned and self.remote.command(f'z0,{at:x},2')=='OK';self.owned.remove(at)
    def step(self,at):
        self.remove(at);response=self.remote.command('s');assert response.startswith(('T05','S05'))
        self.add(at);return response
    def command(self,command):
        response=self.remote.command(command)
        if command!='c':return response
        while response.startswith(('T05','S05')):
            regs=list(self.remote.regs());pc=regs[16]
            assert pc not in self.legacy,('old console/formatter body reached',hex(pc))
            if pc in self.returns:
                span=self.returns.pop(pc);span['packet_after']=self.remote.read(0x2292284,65).hex();span['actual_return_registers']=regs
                self.remove(pc);response=self.remote.command('s');assert response.startswith(('T05','S05'));response=self.remote.command('c');continue
            if pc not in self.entries:break
            name=self.entries[pc];event={'function':name,'actual_entry':hex(pc),'raw21':regs,'entry_stack64':self.remote.read(regs[18],64).hex(),'first6':self.remote.read(pc,6).hex(),'result_PC_SP_substituted':False};self.events.append(event)
            if name in ('native_runtime_printf','native_runtime_fprintf'):
                fmt=struct.unpack('<I',self.remote.read(regs[18]+4,4))[0];event['format_at_entry_SP_plus4']=hex(fmt);event['format_bytes']=self.remote.read(fmt,1024).split(b'\0',1)[0].hex()
            if name=='native_format_core':
                assert regs[6]==ord('S'),'console uses the real stream-mode core'
                self.stream_descriptor=struct.unpack('<I',self.remote.read(regs[7]+4,4))[0]
                event['actual_stream_pointer']=hex(regs[7]);event['actual_stream_descriptor']=self.stream_descriptor
            if name=='native_format_emit_packet':
                count=regs[8];assert count<4096,('normal span bound',count)
                ret=struct.unpack('<I',self.remote.read(regs[18],4))[0];assert ret not in self.returns and ret not in self.entries and ret not in self.legacy
                # Incoming R6 is dead in the complete original emitter CFG:
                # count0 returns without it; otherwise020087FC definesR6=1
                # before any read. Preserve its raw value, compare the actual
                # stream descriptor observed at the core's live R7 argument.
                span={'descriptor':self.stream_descriptor,'unused_descriptor_register_raw':regs[6],'source_pointer_raw':hex(regs[7]),'count':count,'payload':self.remote.read(regs[7],count).hex(),'packet_before':self.remote.read(0x2292284,65).hex(),'actual_return_PC':hex(ret)}
                self.spans.append(span);self.returns[ret]=span;self.add(ret)
            self.step(pc);response=self.remote.command('c')
        return response
    def close(self):
        assert not self.returns,'unretired real packet call'
        for at in tuple(self.owned):self.remove(at)
