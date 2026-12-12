"""Protocol and per-instance restoration negatives; no guest or firmware input."""
from pathlib import Path
import json,struct,sys,tempfile,types,unittest
HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
for root in HERE.parents:
    tools=root/'firmware-rebuild/tools'
    if (tools/'rsp_transport.py').is_file():sys.path.insert(0,str(tools));sys.path.insert(0,str(root/'firmware-rebuild/tools'));break
from rsp_transport import Remote
from timeout_observer import install

def packet(body,valid=True):
    body=body.encode();return b'$'+body+b'#'+(f'{sum(body)&255:02x}'.encode()if valid else b'00')

class Socket:
    def __init__(self,mode='normal',fragment=17):
        self.mode=mode;self.fragment=fragment;self.pending=bytearray();self.sent=[]
        self.timeout=5;self.failure=TimeoutError('original five-second command timeout')
    def sendall(self,data):
        self.sent.append(bytes(data))
        if data==b'+':return
        if data==b'\x03':
            first='S05'if self.mode=='late-stop'else'T05core:01;'if self.mode=='late-core-stop'else'T02'
            self.pending.extend(packet(first,self.mode!='bad-checksum'));return
        assert data.startswith(b'$')and b'#'in data,data
        command=data[1:data.index(b'#')].decode()
        if command=='c':
            self.pending.extend(b'+')
            if self.mode=='normal':self.pending.extend(packet('S05'))
            elif self.mode=='partial':self.pending.extend(b'$T0')
            return
        if command=='?':body='T05core:01;'if self.mode=='query-core-stop'else'T05thread:01;'if self.mode=='query-thread-stop'else'S05'if self.mode=='query-simple-trap'else'S02'
        elif command=='g':body=struct.pack('<21I',*self.registers).hex()
        elif command.startswith('m'):body='00'*int(command.split(',')[1],16)
        else:raise AssertionError('diagnostic attempted unexpected command '+command)
        self.pending.extend(b'+'+packet(body))
    def recv(self,size):
        if not self.pending:raise self.failure
        size=min(size,self.fragment,len(self.pending));value=bytes(self.pending[:size]);del self.pending[:size];return value
    def gettimeout(self):return self.timeout
    def close(self):self.closed=True

class FakeRemote(Remote):
    def __init__(self,socket):
        self.sock=socket;socket.registers=list(range(21));socket.registers[16]=0x2701234
        socket.registers[17]=0x51f;socket.registers[18]=0x27fe000
    def regs(self):return list(struct.unpack('<21I',bytes.fromhex(self.command('g'))))

class ObserverTests(unittest.TestCase):
    def setUp(self):self.out=Path(tempfile.mkdtemp(prefix='C841-timeout-observer-unit-'))
    def run_failure(self,mode,custom=False):
        sock=Socket(mode,fragment=1);remote=FakeRemote(sock)
        if custom:remote.recv_exact=types.MethodType(lambda self,n:Remote.recv_exact(self,n),remote)
        guest=types.SimpleNamespace(remote=remote);handle=install(guest,self.out,mode,implementation=2)
        try:
            with self.assertRaises(TimeoutError)as raised:remote.command('c')
            self.assertIs(raised.exception,sock.failure)
            report=json.loads((self.out/(mode+'-timeout-state.json')).read_text())
            self.assertEqual(report['implementation'],2);self.assertFalse(report['PC_register_frame_or_interrupt_writes'])
            self.assertEqual(sock.timeout,5)
            self.assertFalse(any(x.startswith((b'$G',b'$P',b'$M',b'$X'))for x in sock.sent))
            return report,sock
        finally:handle.close();self.assertIs(remote.sock,sock);self.assertNotIn('command',remote.__dict__)
    def test_normal_transport_bytes_buffer_and_method_restored(self):
        a=Socket();plain=FakeRemote(a);expected=plain.command('c')
        b=Socket();remote=FakeRemote(b);handle=install(types.SimpleNamespace(remote=remote),self.out,'normal',implementation=0)
        receiver=remote.recv_exact.__func__
        self.assertEqual(remote.command('c'),expected);self.assertEqual(a.sent,b.sent)
        self.assertIs(remote.recv_exact.__func__,receiver);self.assertEqual(a.pending,b.pending)
        handle.close();self.assertIs(remote.sock,b);self.assertNotIn('command',remote.__dict__)
        self.assertEqual(list(self.out.glob('*')),[])
    def test_timeout_captures_real_full21_after_validated_stop(self):
        report,sock=self.run_failure('timeout')
        self.assertTrue(report['CPU_captured']);self.assertEqual(report['registers'],sock.registers)
        self.assertEqual(report['PC'],'0x2701234');self.assertIn('stack128',report)
        self.assertEqual(len(report['regions']),5)
    def test_partial_old_packet_retained_without_CPU_claim(self):
        report,sock=self.run_failure('partial')
        self.assertTrue(report['original_packet_incomplete_or_invalid']);self.assertFalse(report['CPU_captured'])
        consumed=b''.join(bytes.fromhex(e['bytes'])for e in report['original_command_socket_events']if e['direction']=='recv')
        self.assertIn(b'$T0',consumed);self.assertFalse(any(x.startswith(b'$g')for x in sock.sent))
    def test_bad_stop_checksum_without_CPU_claim(self):
        report,sock=self.run_failure('bad-checksum')
        self.assertFalse(report['CPU_captured']);self.assertIn('checksum',report['diagnostic_error'])
    def test_ambiguous_late_original_stop_without_CPU_claim(self):
        report,sock=self.run_failure('late-stop')
        self.assertFalse(report['CPU_captured']);self.assertIn('ambiguous',report['diagnostic_error'])
    def test_custom_receiver_buffering_is_not_assumed_known(self):
        report,sock=self.run_failure('timeout',custom=True)
        self.assertFalse(report['CPU_captured']);self.assertFalse(report['standard_pending_receiver'])
    def test_proven_QEMU_query_core_stop_after_SIGINT_is_accepted(self):
        report,sock=self.run_failure('query-core-stop')
        self.assertTrue(report['state_dump_complete']);self.assertEqual(report['interrupt_stop'],'T02')
        self.assertEqual(report['stop_query_reply'],'T05core:01;')
        self.assertEqual(report['registers'],sock.registers)
    def test_first_core_trap_still_rejected_before_query(self):
        report,sock=self.run_failure('late-core-stop')
        self.assertFalse(report['CPU_captured']);self.assertIn('ambiguous',report['diagnostic_error'])
        self.assertFalse(any(x.startswith(b'$?')for x in sock.sent))
    def test_unproved_thread_query_trap_is_rejected(self):
        report,sock=self.run_failure('query-thread-stop')
        self.assertFalse(report['CPU_captured']);self.assertFalse(any(x.startswith(b'$g')for x in sock.sent))
    def test_simple_query_trap_is_not_generalized_from_QEMU_core_reply(self):
        report,sock=self.run_failure('query-simple-trap')
        self.assertFalse(report['CPU_captured']);self.assertFalse(any(x.startswith(b'$g')for x in sock.sent))

if __name__=='__main__':unittest.main(verbosity=2)
