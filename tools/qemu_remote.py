"""C33 GDB transport, from the companion kernel project (Apache-2.0)."""
import socket,struct
SENTINEL=0x027ff000
STACK=0x00003e00
class Remote:
    def __init__(self, port):
        self.sock = socket.create_connection(('127.0.0.1', port), timeout=5)
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.command('qSupported')

    def recv_exact(self, size):
        result = b''
        while len(result) < size:
            part = self.sock.recv(size - len(result))
            if not part:
                raise RuntimeError('QEMU GDB connection closed')
            result += part
        return result

    def command(self, command):
        raw = command.encode()
        self.sock.sendall(b'$' + raw + b'#' + f'{sum(raw) & 255:02x}'.encode())
        assert self.recv_exact(1) == b'+'
        while self.recv_exact(1) != b'$':
            pass
        payload = b''
        while True:
            byte = self.recv_exact(1)
            if byte == b'#':
                break
            payload += byte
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
