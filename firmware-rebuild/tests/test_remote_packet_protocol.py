"""RSP packet boundaries, ACKs, checksums and buffered trailing replies."""
from pathlib import Path
import sys,unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
from rsp_transport import Remote

class Socket:
    def __init__(self,chunks):self.chunks=list(chunks);self.sent=[]
    def recv(self,size):
        if not self.chunks:return b''
        value=self.chunks.pop(0)
        if len(value)>size:self.chunks.insert(0,value[size:]);value=value[:size]
        return value
    def sendall(self,value):self.sent.append(value)

def packet(payload):return b'+$'+payload+b'#'+f'{sum(payload)&255:02x}'.encode()
def remote(chunks):
    result=object.__new__(Remote);result.sock=Socket(chunks);return result

class RemotePacketProtocolTests(unittest.TestCase):
    def test_legacy_receiver_override_keeps_its_private_buffer_contract(self):
        class LegacyRemote(Remote):
            def recv_exact(self,size):
                pending=getattr(self,'_legacy_pending',b'')
                while len(pending)<size:
                    part=self.sock.recv(4096)
                    if not part:raise RuntimeError('QEMU GDB connection closed')
                    pending+=part
                self._legacy_pending=pending[size:]
                return pending[:size]
        r=object.__new__(LegacyRemote);r.sock=Socket([packet(b'large'*1024)+packet(b'next')])
        self.assertEqual(r.command('q'),'large'*1024)
        self.assertEqual(r.command('q'),'next')
        self.assertEqual(r.sock.sent,[b'$q#71',b'+',b'$q#71',b'+'])
        self.assertEqual(r._legacy_pending,b'')

    def test_fragmented_and_large_replies_preserve_exact_payload_and_ACK(self):
        for payload in [b'',b'OK',b'E01',b'T05thread:1;',b'0123456789abcdef'*1024,b'x}\x03z']:
            raw=packet(payload)
            for size in [1,2,7,len(raw)]:
                with self.subTest(bytes=len(payload),fragment=size):
                    r=remote([raw[i:i+size]for i in range(0,len(raw),size)])
                    self.assertEqual(r.command('q'),payload.decode())
                    self.assertEqual(r.sock.sent,[b'$q#71',b'+'])
                    self.assertEqual(r._recv_pending,b'')

    def test_coalesced_next_reply_remains_available_for_next_command(self):
        second=packet(b'next');r=remote([packet(b'OK')+second])
        self.assertEqual(r.command('q'),'OK')
        self.assertEqual(r._recv_pending,second)
        self.assertEqual(r.command('q'),'next')
        self.assertEqual(r.sock.sent,[b'$q#71',b'+',b'$q#71',b'+'])

    def test_header_noise_does_not_change_valid_response(self):
        r=remote([b'+noise$OK#9a'])
        self.assertEqual(r.command('q'),'OK')
        self.assertEqual(r.sock.sent,[b'$q#71',b'+'])

    def test_bad_ACK_checksum_and_truncated_response_are_rejected(self):
        for raw,error in [(b'-$OK#9a',AssertionError),(b'+$OK#00',AssertionError),
                (b'+$OK#9',RuntimeError),(b'+$OK',RuntimeError),(b'',RuntimeError)]:
            with self.subTest(raw=raw):
                r=remote([raw])
                with self.assertRaises(error):r.command('q')
                self.assertEqual(r.sock.sent,[b'$q#71'])

    def test_non_text_payload_keeps_existing_decode_failure(self):
        r=remote([packet(b'\xff')])
        with self.assertRaises(UnicodeDecodeError):r.command('q')
        self.assertEqual(r.sock.sent,[b'$q#71',b'+'])

if __name__=='__main__':unittest.main()
