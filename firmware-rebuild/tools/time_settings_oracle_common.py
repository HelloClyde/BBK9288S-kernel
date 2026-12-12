from pathlib import Path
import collections,gzip,hashlib,json,random,re,struct
from test_c_recovery import ROOT,config,STACK,STOP
from test_system_c import RET
from test_runtime_fs_traversal import ReservedRemote
HERE=Path(__file__).resolve().parent
DATA=0x27c0000
STATE=0x2306ffc
def word(x):
    return struct.pack('<I', x & 4294967295)

def words(*x):
    return b''.join(map(word, x))

def state(year=2000, month=1, day=1, hour=12, minute=0, second=0, hover=255, pressed=255, field=0, digits=0, commit=0, ampm=1, keypad=0, editing=0):
    return words(year, month, day, hour, minute, second) + bytes([hover, pressed, field, digits]) + struct.pack('<4h', commit, ampm, keypad, editing)

class TimeGuest:

    def __init__(self, raw, lookup, original, index, spec):
        self.raw = raw
        self.remote = ReservedRemote(raw.remote)
        self.lookup = lookup
        self.index = index
        self.void_entries = set(getattr(raw, 'void_entries', set())) | {lookup[f['name']] for f in spec['functions'] if f['return'] == 'void'}
        self.trace_subjects = {f['name'] for f in spec['functions'] if f['name'].startswith('native_time_')}
        self.guards = {v for n, v in original.items() if index and lookup[n] != v}
        self.old_guard_entries = self.guards
        self.persistent_guards = True
        for pc in self.guards:
            assert self.remote.command(f'Z0,{pc:x},2') == 'OK'
        self.handlers = {}
        self.observers = {}
        self.one_shot = set()
        self.entry_log = []

    def run(self, address, args):
        r = self.remote
        before = [324508639 ^ i * 16843009 for i in range(21)]
        before[6:10] = list(args[:4]) + [0] * (4 - len(args[:4]))
        before[15] = 0
        before[16] = address
        before[17] = getattr(self, 'initial_PSR', 0)
        before[18] = STACK
        r.write(STACK, word(STOP) + words(*args[4:]))
        r.write(RET, b'@\x06')
        r.setregs(before)
        events = []
        stops = set(self.handlers) | set(self.observers)
        for pc in stops:
            assert pc not in self.guards and r.command(f'Z0,{pc:x},2') == 'OK'
        try:
            for _ in range(20000):
                reply = r.command('c')
                if reply.startswith('W'):
                    self.raw.process.wait(timeout=10)
                assert reply.startswith(('T05', 'S05')), reply
                regs = r.regs()
                pc = regs[16]
                if pc == STOP:
                    break
                assert pc not in self.guards, ('old recovered provider reached', hex(pc), list(map(hex, regs)))
                if pc in self.observers:
                    assert r.command(f'z0,{pc:x},2') == 'OK'
                    event = self.observers[pc](r, regs)
                    if event is not None:
                        events.append(event)
                    if pc in self.one_shot:
                        self.one_shot.remove(pc)
                        stops.remove(pc)
                        self.observers.pop(pc)
                    assert r.command('s').startswith(('T05', 'S05'))
                    for target in stops:
                        if target not in r.active:
                            assert r.command(f'Z0,{target:x},2') == 'OK'
                    continue
                assert pc in self.handlers, ('unexpected PC', hex(pc), list(map(hex, regs)))
                value, event = self.handlers[pc](r, regs)
                events.append(event)
                regs[4] = value & 4294967295
                regs[16] = RET
                r.setregs(regs)
            else:
                raise AssertionError('unchanged 20000 stop budget exhausted')
            after = r.regs()
            assert after[16] == STOP
            assert after[:4] == before[:4] and after[15] == 0 and (after[18] == STACK + 4) and (after[17] & ~79 == before[17] & ~79), ('ABI', after, before)
            return (None if address in self.void_entries else after[4], events)
        except TimeoutError:
            r.sock.sendall(b'\x03')
            while r.recv_exact(1) != b'$':
                pass
            payload = bytearray()
            while True:
                byte = r.recv_exact(1)
                if byte == b'#':
                    break
                payload.extend(byte)
            assert int(r.recv_exact(2), 16) == sum(payload) & 255
            r.sock.sendall(b'+')
            paused = r.regs()
            self.timeout_observation = {'reply': payload.decode(), 'registers': paused, 'stack': r.read(paused[18], 160).hex(), 'events': events}
            raise
        finally:
            if self.raw.process.poll() is not None:
                r.active.clear()
            else:
                for pc in stops:
                    if pc in r.active:
                        assert r.command(f'z0,{pc:x},2') == 'OK'

    def close(self):
        if self.raw.process.poll() is not None:
            self.remote.active.clear()
        else:
            self.remote.close()
