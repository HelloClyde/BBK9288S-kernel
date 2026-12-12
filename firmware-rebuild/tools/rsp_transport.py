"""Generic stopped-QEMU RSP transport; no board adaptation or SD model.

Remote protocol handling and chunk/register primitives retain the original
tested implementation. Physical device serial ports are never opened here.
"""
from __future__ import annotations
import socket,struct
SENTINEL=0x027ff000
STACK=0x00003e00
RET=0x027ff020
STOP=0x027ff040
DATA=0x027e0000
class Remote:
    def __init__(self, port):
        self.sock = socket.create_connection(('127.0.0.1', port), timeout=5)
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.command('qSupported')

    def recv_exact(self, size):
        # Read ahead without changing RSP framing, ACK or checksum handling.
        # A response commonly arrives as one packet; recv(1) needlessly makes
        # thousands of socket calls for each memory/register response.
        pending = getattr(self, '_recv_pending', b'')
        while len(pending) < size:
            part = self.sock.recv(max(4096, size - len(pending)))
            if not part:
                raise RuntimeError('QEMU GDB connection closed')
            pending += part
        self._recv_pending = pending[size:]
        return pending[:size]

    _chunked_recv_exact = recv_exact

    def command(self, command):
        raw = command.encode()
        self.sock.sendall(b'$' + raw + b'#' + f'{sum(raw) & 255:02x}'.encode())
        assert self.recv_exact(1) == b'+'
        while self.recv_exact(1) != b'$':
            pass
        if getattr(self.recv_exact, '__func__', None) is not Remote._chunked_recv_exact:
            # Existing private fixtures may supply their own buffered receiver.
            # Its buffer is opaque here; honor that receiver's byte contract.
            payload = bytearray()
            while True:
                byte = self.recv_exact(1)
                if byte == b'#':
                    break
                payload.extend(byte)
            assert int(self.recv_exact(2), 16) == sum(payload) & 255
            self.sock.sendall(b'+')
            return payload.decode()
        # Scan complete received chunks instead of slicing/copying each byte.
        # Keep the existing ACK, checksum and read-ahead framing contract.
        parts = []
        while True:
            pending = getattr(self, '_recv_pending', b'')
            delimiter = pending.find(b'#')
            if delimiter >= 0:
                parts.append(pending[:delimiter])
                self._recv_pending = pending[delimiter + 1:]
                break
            if pending:
                parts.append(pending)
            self._recv_pending = b''
            chunk = self.sock.recv(65536)
            if not chunk:
                raise RuntimeError('QEMU GDB connection closed')
            self._recv_pending = chunk
        payload = b''.join(parts)
        assert int(self.recv_exact(2), 16) == sum(payload) & 255
        self.sock.sendall(b'+')
        return payload.decode()

    def write(self, addr, data):
        reply = self.command(f'M{addr:x},{len(data):x}:' + data.hex())
        assert reply == 'OK', (hex(addr), reply)

    def read(self, addr, size=1):
        return bytes.fromhex(self.command(f'm{addr:x},{size:x}'))

    def invoke(self, address, argument=0, return_to=SENTINEL):
        self.write(STACK, struct.pack('<I', return_to))
        values = [0] * 21
        values[6] = argument
        values[16], values[18] = address, STACK
        assert self.command('G' + struct.pack('<21I', *values).hex()) == 'OK'
        assert self.command(f'Z0,{return_to:x},2') == 'OK'
        stop = self.command('c')
        assert stop.startswith(('T05', 'S05')), stop
        registers = struct.unpack('<21I', bytes.fromhex(self.command('g')))
        assert registers[16] == return_to, registers[16]
        assert self.command(f'z0,{return_to:x},2') == 'OK'
        return registers


class TestRemote(Remote):
    def read(self,addr,size=1):
        return b''.join(super(TestRemote,self).read(addr+off,min(512,size-off))for off in range(0,size,512))

    def write(self,addr,data):
        for offset in range(0,len(data),512):super().write(addr+offset,data[offset:offset+512])

    def regs(self):return list(struct.unpack('<21I',bytes.fromhex(self.command('g'))))
    def setregs(self,values):assert self.command('G'+struct.pack('<21I',*values).hex())=='OK'

    def invoke4(self,entry,args=(),stop=STOP,disk=None,handlers=None,psr=0):
        if disk is not None:raise ValueError('SD fixture is outside the original-restoration transport')
        values=[0]*21;values[6:6+min(len(args),4)]=args[:4]
        values[16]=entry;values[17]=psr;values[18]=STACK
        self.write(STACK,struct.pack('<I',stop)+struct.pack('<'+'I'*len(args[4:]),*args[4:]));self.setregs(values)
        assert self.command(f'Z0,{stop:x},2')=='OK'
        io=[]
        while True:
            answer=self.command('c')
            assert answer.startswith(('T05','S05')),answer
            values=self.regs();pc=values[16]
            if pc==stop:break
            if handlers and pc in handlers:
                handled=handlers[pc](values)
                values[4]=handled&0xffffffff
                values[16]=RET;self.setregs(values);continue
            raise AssertionError(f'unexpected PC {pc:#x}; no implicit physical-storage model in generic RSP transport')
        assert self.command(f'z0,{stop:x},2')=='OK'
        return values[4],io
