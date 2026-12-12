"""Caller-owned real GUI caret cases. No build, load or VM construction."""
from pathlib import Path
from contextlib import ExitStack
import collections,gzip,hashlib,json,struct
from test_system_c import OracleGuest
from test_c_recovery import STOP
from gui_lifecycle_scope import owned_scope
from gui_lifecycle_cases import initialize,snapshot,HEAP,INPUT,U,W
from gui_lifecycle_natural import active_gui
from gui_bitmap_trace import BitmapRemote
from gui_fillbox_trace import COPY,STATE,PUT,SOLID
from test_gui_fillbox import frame_contracts
from run_progressbar_actual import stop_observer
NEW=tuple('native_gui_'+n for n in('CreateCaret','ActiveCaret','DestroyCaret','SetCaretBlinkTime','HideCaret','ShowCaret','SetCaretPos','PutSavedBoxOnDC','ClipRectIntersect','SaveScreenBox'))
class ObservationRemote(BitmapRemote):

    def __init__(self, *args, **kwargs):
        self.provenance = []
        super().__init__(*args, **kwargs)

    def entry(self, name, v):
        super().entry(name, v)
        if name == PUT:
            self.active[-1]['actual_stride'] = U(self, v[18] + 12)
        if name == SOLID:
            self.active[-1]['actual_stride'] = v[9]
        if name == COPY:
            source = U(self, STATE + 132)
            owner = self.current
            self.provenance.append({'COPY_SP': v[18], 'COPY_return_PC': U(self, v[18]), 'state_before': self.read(STATE, 140).hex(), 'source': source, 'source72': self.read(source, owner['temporary_bytes']).hex(), 'owner_frame': {k: owner[k] for k in ('id', 'owner_function', 'entry_SP', 'frame_first', 'frame_end', 'return_PC', 'temporary_bytes', 'actual_stride')}})

class BitmapGuest(OracleGuest):

    def __init__(self, g, lookup, frame, prior):
        self.remote = ObservationRemote(g.remote, lookup, frame, prior)
        self.void_entries = set(g.void_entries)

def state(a, n, window):
    c = U(a.remote, window + 104)
    return {'caret': c, 'record': a.remote.read(c, 56).hex() if c else None, 'row_state': a.remote.normalize(STATE, a.remote.read(STATE, 140)).hex(), 'copy_count': len(a.remote.provenance), 'front': a.remote.read(3941760, 9600).hex(), 'shadow': a.remote.read(3932160, 9600).hex()}

def exercise_component(guests, lookup, out, spec):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    observers = []
    for i, g in enumerate(guests):
        g.fillbox_inputs = {'profile': spec, 'module': g.gui_lifecycle_inputs['module']}
    try:
        frames = frame_contracts(guests, lookup)
        with owned_scope(guests, lookup, out) as (owners, _, contexts), ExitStack() as cleanup:
            for i, g in enumerate(owners):
                a = BitmapGuest(g, lookup[i], frames[i], {STOP})
                a.initialized_data_module = contexts[i]['module']
                a.lifecycle_known_classes = {}
                observers.append(a)
                cleanup.callback(stop_observer, a)
                for name in NEW + ('native_runtime_malloc', 'native_runtime_free', 'native_gui_CreateMainWindow', 'native_gui_DestroyMainWindow', 'native_gui_MainWindowCleanup'):
                    a.remote.positive[lookup[i][name]] = name
                    a.remote.add(lookup[i][name])
                if i:
                    a.remote.guards({lookup[0][f['name']] for f in spec['functions']})

            def compare(label, action):
                values = []
                for i, a in enumerate(observers):
                    n = lookup[i]
                    initialize(a, n, spec, i)
                    a.lifecycle_known_classes = {}
                    active_gui(a, n, i, spec, out, label)
                    a.remote.write(INPUT, b'Caret parent\x00')
                    descriptor = INPUT + 256
                    a.remote.write(descriptor, W(134217728, 0, INPUT, 0, 0, 0, n['native_gui_DefaultMainWinProc'], 0, 0, 159, 239, 0, 0))
                    window, events = a.run(n['native_gui_CreateMainWindow'], [descriptor])
                    assert not events and window not in (0, 4294967295)
                    start = len(a.remote.real_entries)
                    trace = []
                    a.remote.provenance.clear()

                    def call(name, *args):
                        value, events = a.run(n['native_gui_' + name], list(args))
                        assert not events
                        trace.append({'function': name, 'arguments': list(args), 'return': value, 'state': state(a, n, window)})
                        (out / f'{label}-{i}-provenance.json').write_text(json.dumps(a.remote.provenance, indent=2))
                        return value
                    action(a, n, window, call)
                    c = U(a.remote, window + 104)
                    if c:
                        allocated = [c, U(a.remote, c + 8), U(a.remote, c + 12)]
                        call('HideCaret', window)
                        call('DestroyCaret', window)
                    else:
                        allocated = []
                    assert a.run(n['native_gui_DestroyMainWindow'], [window])[0] == 1
                    a.run(n['native_gui_MainWindowCleanup'], [window])
                    a.run(n['native_gui_TerminateGUI'], [])
                    entries = a.remote.real_entries[start:]
                    freed = [r['register_args'][0] for r in entries if r['function'] == 'native_runtime_free']
                    assert all((at in freed for at in allocated + [window]))
                    memory = snapshot(a, n, spec)
                    heap = bytearray.fromhex(memory['private_heap'])
                    at = window + 116
                    if U(a.remote, at) == n['native_gui_DefaultMainWinProc']:
                        struct.pack_into('<I', heap, at - HEAP, lookup[0]['native_gui_DefaultMainWinProc'])
                    memory['private_heap'] = heap.hex()
                    memory['GUI_globals'] = a.remote.normalize(36250880, bytes.fromhex(memory['GUI_globals'])).hex()
                    values.append({'trace': trace, 'memory': memory, 'actual_allocations_freed': allocated + [window]})
                    (out / f'{label}-{i}-final-provenance.json').write_text(json.dumps(a.remote.provenance, indent=2))
                padding = []
                if values[1:] != [values[0], values[0]]:
                    raw = {'label': label, 'values': values}
                    with gzip.open(out / f'{label}-strict-full-state-DIFF.json.gz', 'wt') as stream:
                        json.dump(raw, stream)
                    proof = [json.loads((out / f'{label}-{i}-final-provenance.json').read_text()) for i in range(3)]
                    assert len(proof[0]) == len(proof[1]) == len(proof[2]), 'actual CopyRow invocation count differs'
                    for row_index, triple in enumerate(zip(*proof)):
                        strides = [v['owner_frame']['actual_stride'] for v in triple]
                        assert strides[1:] == strides[:1] * 2
                        stride = strides[0]
                        assert 0 < stride <= 160
                        packed = [bytes.fromhex(v['source72']) for v in triple]
                        if triple[0]['owner_frame']['temporary_bytes'] == 62:
                            assert packed[1:] == packed[:1] * 2, 'fully initialized Solid62 differs'
                        for n in range(min(map(len, packed))):
                            valid = max(0, min(8, 2 * stride - 8 * n))
                            mask = 255 << 8 - valid & 255 if valid else 0
                            assert len({q[n] & mask for q in packed}) == 1, ('defined packed source pixel bits differ', row_index, n)
                        for v in triple:
                            owner = v['owner_frame']
                            assert owner['frame_first'] <= v['source'] and v['source'] + owner['temporary_bytes'] <= owner['frame_end']

                    def check_scratch(before, current, traces, phase):
                        x, y, z = [bytes.fromhex(v) for v in current]
                        differences = [n for n in range(140) if len({q[n] for q in (x, y, z)}) > 1]
                        assert all((56 <= n < 120 for n in differences)), (phase, 'not only scratch padding', differences)
                        consumed = []
                        for i, rowbytes in enumerate((x, y, z)):
                            count = traces[i]['copy_count']
                            assert count > 0
                            entry = proof[i][count - 1]
                            incoming = bytes.fromhex(entry['state_before'])
                            sx = struct.unpack_from('<h', incoming, 124)[0]
                            source_phase = incoming[136]
                            if sx & 3 == 0 and source_phase == 0:
                                active = set()
                            else:
                                carry = struct.unpack_from('<i', rowbytes, 36)[0]
                                last = struct.unpack_from('<i', rowbytes, 16)[0]
                                assert 0 <= carry <= last < 64
                                active = set(range(56 + carry, 56 + last + 1))
                            consumed.append(sorted(active))
                            assert not active.intersection(differences), (phase, 'changed scratch byte consumed by pixel output', differences, sorted(active))
                        padding.append({'phase': phase, 'scratch_difference_offsets': differences, 'raw_bytes': [[q[n] for n in differences] for q in (x, y, z)], 'actual_CopyRow_consumed_scratch_offsets': consumed, 'strict_full_state_equal': False, 'defined_pixel_bits_and_actual_owner_bounds_proven': True})
                    for step, traces in enumerate(zip(*(v['trace'] for v in values))):
                        assert len({q['function'] for q in traces}) == 1 and len({q['return'] for q in traces}) == 1
                        for key in traces[0]['state']:
                            vs = [q['state'][key] for q in traces]
                            if vs[1:] == vs[:1] * 2:
                                continue
                            assert key == 'row_state', ('non-row observable differs', step, key)
                            check_scratch(None, vs, [q['state'] for q in traces], f"trace-{step}-{traces[0]['function']}")
                    for key in values[0]['memory']:
                        vs = [q['memory'][key] for q in values]
                        if vs[1:] == vs[:1] * 2:
                            continue
                        assert key == 'GUI_globals', ('non-GUI snapshot differs', key)
                        blobs = [bytes.fromhex(v) for v in vs]
                        diff = [n for n in range(len(blobs[0])) if len({q[n] for q in blobs}) > 1]
                        assert all((STATE - 36250880 + 56 <= n < STATE - 36250880 + 120 for n in diff))
                        check_scratch(None, [q[STATE - 36250880:STATE - 36250880 + 140].hex() for q in blobs], [v['trace'][-1]['state'] for v in values], 'final-GUI-state')
                    assert values[1]['actual_allocations_freed'] == values[0]['actual_allocations_freed'] == values[2]['actual_allocations_freed']
                    (out / f'{label}-INACTIVE-PADDING-CERTIFICATE.json').write_text(json.dumps({'strict_full_state_result': 'DIFFERS_ANCESTOR_DETERMINISTIC_PACKED72_PADDING', 'not_an_ordinary_full_state_PASS': True, 'raw_values_retained': True, 'all_defined_pixel_bits_identical_for_actual_CopyRow_calls': len(proof[0]), 'observations': padding}, indent=2))
                rows.append({'label': label, 'value': values[0], 'strict_full_state_PASS': not padding, 'defined_behavior_and_inactive_padding_observation': bool(padding)})
                with gzip.open(out / 'partial.json.gz', 'wt') as stream:
                    json.dump(rows, stream)
                print('CARET_ACTUAL_PASS', len(rows), label, flush=True)

            def absent(a, n, w, call):
                for name, args in (('ActiveCaret', (w,)), ('DestroyCaret', (w,)), ('SetCaretBlinkTime', (w, 1)), ('HideCaret', (w,)), ('ShowCaret', (w,)), ('SetCaretPos', (w, 2, 3))):
                    assert call(name, *args) == 0
            compare('no-caret-negative', absent)
            for width, height in ((1, 16), (2, 9), (5, 7)):

                def create(a, n, w, call, width=width, height=height):
                    assert call('CreateCaret', w, 0, width, height) == 1
                    c = U(a.remote, w + 104)
                    assert a.remote.read(c + 20, 20) == W(width, height, width * height, width, height)
                    assert call('CreateCaret', w, 0, 99, 88) == 1 and U(a.remote, w + 104) == c
                    assert call('ActiveCaret', w) == 1
                compare(f'actual-caret-create-{width}x{height}-repeat-active', create)

            def blink(a, n, w, call):
                assert call('CreateCaret', w, 0, 1, 16) == 1
                for interval in (0, 1, 39, 40, 200, 2147483647, 2147483648, 4294967295):
                    assert call('SetCaretBlinkTime', w, interval) == 1
                    assert U(a.remote, U(a.remote, w + 104) + 52) == max(interval, 40)
            compare('unsigned-blink-boundaries', blink)
            for hidden in (True, False):

                def position(a, n, w, call, hidden=hidden):
                    assert call('CreateCaret', w, 0, 2, 16) == 1
                    if not hidden:
                        assert call('ShowCaret', w) == 1
                        assert call('ShowCaret', w) == 0
                    for x, y in ((0, 0), (3, 5), (-2, -10), (2, 225), (2, 235), (2, 240), (2, -16)):
                        assert call('SetCaretPos', w, x & 4294967295, y & 4294967295) == 1
                    assert call('HideCaret', w) == (0 if hidden else 1)
                    assert call('HideCaret', w) == 0
                    assert call('ShowCaret', w) == 1
                    assert call('HideCaret', w) == 1
                compare('hidden-position-clamp' if hidden else 'visible-position-save-restore', position)

            def bitmap(a, n, w, call):
                b = INPUT + 1024
                pixels = INPUT + 1100
                a.remote.write(pixels, bytes(range(21)))
                a.remote.write(b, W(0, 3, 7, 3) + bytes((1, 8, 0, 0)) + W(pixels, 0))
                assert call('CreateCaret', w, b, 99, 88) == 1
                c = U(a.remote, w + 104)
                assert a.remote.read(c + 20, 20) == W(3, 7, 21, 3, 7)
                assert call('SetCaretPos', w, 5, 8) == 1
                assert call('ShowCaret', w) == 1
                assert call('HideCaret', w) == 1
            compare('bitmap-dimensions-and-XOR-image', bitmap)

            def saved(a, n, w, call):
                dc, events = a.run(n['native_gui_GetClientDC'], [w])
                assert dc and (not events)
                pixels, events = a.run(n['native_runtime_malloc'], [64])
                assert pixels and (not events)
                a.remote.write(pixels, bytes(range(64)))
                call('SaveScreenBox', 4, 7, 8, 8, pixels)
                call('PutSavedBoxOnDC', dc, 4, 7, 8, 8, pixels)
                rectangle = INPUT + 1024
                a.remote.write(rectangle, W(4, 7, 8, 11))
                call('ClipRectIntersect', dc, rectangle)
                call('PutSavedBoxOnDC', dc, 2, 5, 8, 8, pixels)
                a.run(n['native_gui_ReleaseDC'], [dc])
                a.run(n['native_runtime_free'], [pixels])
            compare('actual-client-DC-clip-saved-pixels', saved)
            report = {'result': 'DEFINED_BEHAVIOR_COMPARISON_WITH_SEPARATE_ANCESTOR_PADDING_OBSERVATIONS', 'case_records': len(rows), 'ordinary_full_state_PASS': sum((r['strict_full_state_PASS'] for r in rows)), 'inactive_padding_observations_not_ordinary_PASS': sum((r['defined_behavior_and_inactive_padding_observation'] for r in rows)), 'new_function_entry_counts': [dict(collections.Counter((e['function'] for e in a.remote.real_entries if e['function'] in NEW))) for a in observers], 'whole_MultiEditProc_C': False, 'three_actual_VMs': True, 'result_handlers': False, 'whole_system_acceptance': False, 'setup_data_boundary': 'root true Data1 producer with actual per-VM module; no output RAM backfill'}
            (out / 'validation.json').write_text(json.dumps(report, indent=2))
            print(json.dumps(report, indent=2))
    finally:
        for g in guests:
            del g.fillbox_inputs
    return (rows, report)
