"""RSP stream framing and receive-call budget; no hardware or QEMU required."""
from pathlib import Path
import sys,unittest
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'firmware-rebuild/tools/rsp_transport.py').exists())
sys.path.insert(0,str(Path(__file__).parent))
sys.path.insert(1,str(ROOT/'firmware-rebuild/tools'))
from rsp_transport import Remote

class StreamSocket:
    def __init__(self,data,chunk=65536):
        self.data=data;self.chunk=chunk;self.receives=0;self.sent=[]
    def recv(self,size):
        self.receives+=1;take=min(size,self.chunk,len(self.data))
        value=self.data[:take];self.data=self.data[take:];return value
    def sendall(self,data):self.sent.append(data)

def reply(payload):
    raw=payload.encode();return b'+$'+raw+b'#'+f'{sum(raw)&255:02x}'.encode()
def remote(data,chunk=65536):
    r=Remote.__new__(Remote);r.sock=StreamSocket(data,chunk);return r

class RSPTransportTests(unittest.TestCase):
    def test_split_and_coalesced_responses(self):
        for chunk in [1,2,3,7,4096]:
            with self.subTest(chunk=chunk):
                r=remote(reply('OK')+reply('000102030405')+reply('T05thread:01;'),chunk)
                self.assertEqual(r.command('qSupported'),'OK')
                self.assertEqual(r.command('m27d0000,6'),'000102030405')
                self.assertEqual(r.command('c'),'T05thread:01;')
                self.assertEqual(r.sock.sent,[b'$qSupported#37',b'+',b'$m27d0000,6#5c',b'+',b'$c#63',b'+'])
    def test_large_packet_preserves_bytes_and_bounds_receive_calls(self):
        payload=bytes(range(256)).hex()*32;r=remote(reply(payload))
        self.assertEqual(r.command('m27d0000,2000'),payload)
        self.assertLess(r.sock.receives,10)
    def test_empty_reply_preserves_next_reply(self):
        r=remote(reply('')+reply('OK'))
        self.assertEqual(r.command('qUnsupported'),'')
        self.assertEqual(r.command('qSupported'),'OK')
    def test_rejects_invalid_checksum(self):
        with self.assertRaises(AssertionError):remote(b'+$OK#00').command('qSupported')
    def test_rejects_negative_ack(self):
        with self.assertRaises(AssertionError):remote(b'-$OK#9a').command('qSupported')
    def test_reports_disconnect_in_partial_packet(self):
        for data in [b'',b'+',b'+$O',b'+$OK#9']:
            with self.subTest(data=data):
                with self.assertRaises(RuntimeError):remote(data).command('qSupported')
    def test_skips_noise_before_packet_start(self):
        r=remote(b'+++noise$OK#9a')
        self.assertEqual(r.command('qSupported'),'OK')

if __name__=='__main__':unittest.main()
