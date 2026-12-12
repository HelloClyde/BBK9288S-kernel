"""Read-only GUI entry observation for the subsystem runtime runner.

This module never writes guest registers/code and never transfers a caller PC.
Positive breakpoints are one-shot; selected ROM entry guards stay until finish.
"""
from pathlib import Path
import hashlib
import json
import struct

HERE = Path(__file__).resolve().parent


class ProviderTrace:
    def __init__(self, remote, out, kernel, symbols, case, manifest=None):
        self.remote, self.out, self.symbols = remote, Path(out), symbols
        self.manifest = manifest or json.loads((HERE.parent/'tests/fixtures/gui-provider-trace.json').read_text())
        self.kernel_sha256 = hashlib.sha256(Path(kernel).read_bytes()).hexdigest()
        self.case = case
        self.context = {'phase': 'before first ABI call', 'injected_address': None}
        self.positive, self.negative, self.events = {}, {}, []
        self.active_positive, self.active_negative = set(), set()
        self.negative_hits = []
        self.closed = False
        for row in self.manifest['providers']:
            name = row['name']
            address, original = symbols[name], int(row['original_start'], 16)
            assert 0x2396000 <= address < 0x2400000, (name, hex(address))
            assert address not in self.positive and original not in self.negative
            self.positive[address] = name
            self.negative[original] = name
        assert not (set(self.positive) & set(self.negative))
        for pc in self.positive:
            assert remote.command(f'Z0,{pc:x},2') == 'OK'
            self.active_positive.add(pc)
        for pc in self.negative:
            assert remote.command(f'Z0,{pc:x},2') == 'OK'
            self.active_negative.add(pc)
        self.save('armed; runtime not complete')

    def set_context(self, phase, name=None, address=None):
        self.context = {'phase': phase, 'requested_function': name,
                        'injected_address': address}

    def save(self, status):
        data = self.summary(status)
        (self.out/'gui-provider-entry-trace.json').write_text(
            json.dumps(data, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')

    def handle(self, registers):
        pc = registers[16]
        if pc in self.negative:
            self.negative_hits.append({'name': self.negative[pc], 'pc': hex(pc),
                                       'registers': list(map(hex, registers)),
                                       'context': dict(self.context)})
            self.save('FAIL: entered selected original ROM entry')
            raise AssertionError('runtime entered retained legacy GUI provider: '+
                                 self.negative[pc]+' '+hex(pc))
        if pc not in self.active_positive:
            return False
        # Remove before memory reads/recording and resume without single step.
        # All selected original entry guards remain installed.
        assert self.remote.command(f'z0,{pc:x},2') == 'OK'
        self.active_positive.remove(pc)
        def word(address):
            return struct.unpack('<I', self.remote.read(address, 4))[0]
        injected = (self.context.get('phase') == 'executing host-injected ancestor' and
                    self.context.get('injected_address') == pc)
        event = {'name': self.positive[pc], 'pc': hex(pc),
                 'registers': list(map(hex, registers)),
                 'stack_return_word': hex(word(registers[18])),
                 'tick': word(self.symbols['native_system_tick']),
                 'current_tcb': hex(word(self.symbols['native_current_tcb'])),
                 'context': dict(self.context),
                 'reach_kind': 'host-injected selected entry' if injected else
                               'CPU path below injected ancestor or GUI dispatch',
                 'selected_entry_PC_injected': injected,
                 'positive_breakpoint_removed_before_resume': True,
                 'negative_guards_still_installed': len(self.active_negative)}
        self.events.append(event)
        self.save('running; runtime not complete')
        response = self.remote.command('c')
        assert response.startswith(('T05', 'S05')), response
        return True

    def summary(self, status):
        seen = {event['name']: event for event in self.events}
        providers = []
        for row in self.manifest['providers']:
            name = row['name']
            event = seen.get(name)
            providers.append({**row, 'C_entry': hex(self.symbols[name]),
                'first_hit_observed': int(event is not None),
                'natural_CPU_path_first_hit': bool(event and not event['selected_entry_PC_injected']),
                'later_hit_count': 'not measured: breakpoint removed at first hit'})
        return {'status': status, 'case': self.case, 'kernel_sha256': self.kernel_sha256,
                'scope': 'selected GUI entries during existing subsystem runtime only; '
                         'no startup or whole-profile coverage claim',
                'providers': providers, 'events': self.events,
                'legacy_negative_hits': self.negative_hits,
                'legacy_guards': {name: hex(pc) for pc, name in self.negative.items()},
                'positive_entry_stops_consumed': len(self.events),
                'negative_guards_active': len(self.active_negative),
                'drive_budget': 10000, 'drive_budget_changed': False,
                'guest_code_or_register_writes_by_tracer': False,
                'caller_PC_transfer_by_tracer': False,
                'unobserved_providers_reported_as_zero': True}

    def finish(self):
        assert not self.negative_hits
        by_name = {event['name']: event for event in self.events}
        required = [row['name'] for row in self.manifest['providers']
                    if self.case == 'abi-ros' and row['required_for_abi_ros']]
        missing = [name for name in required if name not in by_name or
                   by_name[name]['selected_entry_PC_injected']]
        assert not missing, ('required natural GUI provider entries absent', missing)
        self.save('PASS: original ABI checks and selected entry requirements complete')
        return self.summary('PASS')

    def close(self):
        for pc in sorted(self.active_positive | self.active_negative):
            assert self.remote.command(f'z0,{pc:x},2') == 'OK'
        self.active_positive.clear()
        self.active_negative.clear()
        self.closed = True
