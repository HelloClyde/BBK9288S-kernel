"""Three additional GUI APIs on real windows; inherited row ownership proof."""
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
NEW=('native_gui_BlinkCaret','native_gui_ChangeCaretSize','native_gui_SendDlgItemMessage')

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
                for name in NEW + ('native_runtime_malloc', 'native_runtime_free', 'native_gui_CreateMainWindow', 'native_gui_DestroyMainWindow', 'native_gui_MainWindowCleanup', 'native_gui_CreateWindowEx', 'native_gui_DestroyControl', 'native_gui_SendMessage', 'native_gui_static_proc'):
                    a.remote.positive[lookup[i][name]] = name
                    a.remote.add(lookup[i][name])
                a.remote.guards({0x14,0x74,0x1584}|{U(a.remote,0x2000000+4*v)for v in (42,64,70)})
                if i:
                    a.remote.guards({lookup[0][f['name']] for f in spec['functions']})

            def compare(label, action, expected_calls):
                values = []
                for i, a in enumerate(observers):
                    n = lookup[i]
                    initialize(a, n, spec, i)
                    a.lifecycle_known_classes = {}
                    a.caret_dialog_controls = []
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
                    actual_subjects=dict(collections.Counter(e['function']for e in entries if e['function']in NEW))
                    assert actual_subjects==expected_calls,(label,i,actual_subjects,expected_calls)
                    freed = [r['register_args'][0] for r in entries if r['function'] == 'native_runtime_free']
                    assert all((at in freed for at in allocated + [window]))
                    memory = snapshot(a, n, spec)
                    heap = bytearray.fromhex(memory['private_heap'])
                    with gzip.open(out/f'{label}-{i}-raw-final-memory.json.gz','wt')as stream:json.dump(memory,stream)
                    callback_identities=[]
                    for child in a.caret_dialog_controls:
                        at=child+116
                        actual=U(a.remote,at)
                        if actual==n['native_gui_static_proc']:
                            assert HEAP<=at<=HEAP+len(heap)-4
                            struct.pack_into('<I',heap,at-HEAP,lookup[0]['native_gui_static_proc'])
                            callback_identities.append({'object':child,'field':116,'actual':actual,'canonical':lookup[0]['native_gui_static_proc'],'producer':'real CreateWindowEx copies registered static class callback; field asserted before DestroyWindow','host_comparison_only':True})
                    (out/f'{label}-{i}-retired-callback-identities.json').write_text(json.dumps(callback_identities,indent=2)+'\n')
                    at = window + 116
                    if U(a.remote, at) == n['native_gui_DefaultMainWinProc']:
                        struct.pack_into('<I', heap, at - HEAP, lookup[0]['native_gui_DefaultMainWinProc'])
                    memory['private_heap'] = heap.hex()
                    memory['GUI_globals'] = a.remote.normalize(36250880, bytes.fromhex(memory['GUI_globals'])).hex()
                    values.append({'trace': trace, 'memory': memory, 'actual_allocations_freed': allocated + [window], 'subject_entry_counts':actual_subjects})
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
                print('CARET_DIALOG_CASE',len(rows),label,'strict='+str(not padding),flush=True)

            def absent(a,n,w,call):
                assert call('BlinkCaret',w)==0
                for width,height in ((-1,16),(0,16),(1,16),(-2147483648,2147483647)):
                    assert call('ChangeCaretSize',w,width&0xffffffff,height&0xffffffff)==0
            compare('absent-caret-valid-window',absent,{'native_gui_BlinkCaret':1,'native_gui_ChangeCaretSize':4})
            def hidden(a,n,w,call):
                assert call('CreateCaret',w,0,8,16)==1
                assert call('BlinkCaret',w)==0
                assert call('ChangeCaretSize',w,8,16)==1
                for width,height in ((0,4),(9,4),(4,17),(-1,4),(4,-1)):
                    assert call('ChangeCaretSize',w,width&0xffffffff,height&0xffffffff)==0
                for width,height in ((4,8),(1,16),(8,1),(8,16)):
                    assert call('ChangeCaretSize',w,width,height)==1
                    c=U(a.remote,w+104)
                    assert a.remote.read(c+20,20)==W(8,16,width*height,width,height)
            compare('hidden-resize-bounds-and-original-capacity',hidden,{'native_gui_BlinkCaret':1,'native_gui_ChangeCaretSize':10})
            def visible(a,n,w,call):
                assert call('CreateCaret',w,0,8,16)==1
                assert call('ShowCaret',w)==1
                assert call('ChangeCaretSize',w,4,8)==1
                assert call('BlinkCaret',w)==1
                assert call('ChangeCaretSize',w,2,4)==1
                for unused in range(2):assert call('BlinkCaret',w)==1
                assert call('HideCaret',w)==1
                assert call('ChangeCaretSize',w,1,16)==1
                assert call('ShowCaret',w)==1
                for unused in range(2):assert call('BlinkCaret',w)==1
            compare('visible-drawn-and-undrawn-resize-restore',visible,{'native_gui_BlinkCaret':5,'native_gui_ChangeCaretSize':3})
            def narrow(a,n,w,call):
                assert call('CreateCaret',w,0,2,16)==1
                assert call('ChangeCaretSize',w,1,16)==1
                assert call('ShowCaret',w)==1
                for unused in range(4):assert call('BlinkCaret',w)==1
                assert call('ChangeCaretSize',w,2,16)==1
                assert call('ChangeCaretSize',w,0,16)==0
            compare('one-pixel-edit-caret-resize-and-blink',narrow,{'native_gui_BlinkCaret':4,'native_gui_ChangeCaretSize':3})
            def bitmap(a,n,w,call):
                b=INPUT+1024;pixels=INPUT+1100
                a.remote.write(pixels,bytes(range(21)))
                a.remote.write(b,W(0,3,7,3)+bytes((1,8,0,0))+W(pixels,0))
                assert call('CreateCaret',w,b,99,88)==1
                assert call('ShowCaret',w)==1
                assert call('BlinkCaret',w)==1
                assert call('ChangeCaretSize',w,1,4)==1
                assert call('BlinkCaret',w)==1
                assert call('ChangeCaretSize',w,3,7)==1
                assert call('BlinkCaret',w)==1
                assert call('HideCaret',w)==1
                assert call('ChangeCaretSize',w,2,2)==1
            compare('bitmap-backed-caret-retains-capacity-and-pixels',bitmap,{'native_gui_BlinkCaret':3,'native_gui_ChangeCaretSize':3})
            def control(a,n,w,call,id):
                a.remote.write(INPUT+512,b'static\0');a.remote.write(INPUT+544,b'Alpha\0')
                child=call('CreateWindowEx',INPUT+512,INPUT+544,0x08010000,0,id,4,8,64,16,w,0)
                assert child not in (0,0xffffffff)
                assert U(a.remote,child+116)==n['native_gui_static_proc'],'real static class callback field differs'
                a.caret_dialog_controls.append(child)
                return child
            def single(a,n,w,call):
                for id in (0,42,0xffffffff):assert call('SendDlgItemMessage',w,id,0xf173,0,0)==0xffffffff
                child=control(a,n,w,call,42)
                assert call('SendDlgItemMessage',w,42,0xf173,0x80000001,0)==U(a.remote,child+112)
                a.remote.write(INPUT+600,b'Beta via LPARAM\0')
                call('SendDlgItemMessage',w,42,0x134,0xa5a55a5a,INPUT+600)
                caption,_=a.run(n['native_gui_GetWindowCaption'],[child])
                assert a.remote.read(caption,16)==b'Beta via LPARAM\0'
                assert call('SendDlgItemMessage',w,43,0xf173,0,0)==0xffffffff
                assert call('DestroyControl',child)==1
                assert call('SendDlgItemMessage',w,42,0xf173,0,0)==0xffffffff
            compare('actual-static-child-five-argument-forwarding',single,{'native_gui_SendDlgItemMessage':7})
            def duplicate(a,n,w,call):
                first=control(a,n,w,call,42);second=control(a,n,w,call,42)
                selected,_=a.run(n['native_gui_GetDlgItem'],[w,42]);assert selected in (first,second)
                assert call('SendDlgItemMessage',w,42,0xf173,0,0)==U(a.remote,selected+112)
                a.remote.write(INPUT+600,b'first match\0')
                call('SendDlgItemMessage',w,42,0x134,0xffffffff,INPUT+600)
                caption,_=a.run(n['native_gui_GetWindowCaption'],[selected]);assert a.remote.read(caption,12)==b'first match\0'
                assert call('DestroyControl',selected)==1
                remaining=second if selected==first else first
                assert call('SendDlgItemMessage',w,42,0xf173,0,0)==U(a.remote,remaining+112)
                assert call('DestroyControl',remaining)==1
                assert call('SendDlgItemMessage',w,42,0xf173,0,0)==0xffffffff
            compare('duplicate-id-uses-real-sibling-search-and-removal',duplicate,{'native_gui_SendDlgItemMessage':4})
            def natural(a,n,w,call):
                assert call('CreateCaret',w,0,1,16)==1
                assert call('ShowCaret',w)==1
                c=U(a.remote,w+104)
                for expected in (0,1):
                    call('SendMessage',w,0x145,0,0)
                    assert U(a.remote,c+44)==expected
                    assert U(a.remote,0x22932ec)==0
            compare('default-window-message-145-real-blink-consumer',natural,{'native_gui_BlinkCaret':2})

            report = {'result': 'C3_EIGHT_COMPLETE_INPUT_SCENARIOS_WITH_RAW_COMPARISONS', 'case_records': len(rows), 'ordinary_full_state_PASS': sum((r['strict_full_state_PASS'] for r in rows)), 'inactive_padding_observations_not_ordinary_PASS': sum((r['defined_behavior_and_inactive_padding_observation'] for r in rows)), 'new_function_entry_counts': [dict(collections.Counter((e['function'] for e in a.remote.real_entries if e['function'] in NEW))) for a in observers], 'whole_MultiEditProc_C': False, 'three_actual_VMs': True, 'result_handlers': False, 'whole_system_acceptance': False, 'setup_data_boundary': 'root true Data1 producer with actual per-VM module; no output RAM backfill'}
            (out / 'validation.json').write_text(json.dumps(report, indent=2))
            print(json.dumps(report, indent=2))
    finally:
        for g in guests:
            del g.fillbox_inputs
    return (rows, report)
