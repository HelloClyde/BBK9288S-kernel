FAMILY_FUNCTIONS = ('native_filedlg_MainProc', 'native_gui_FileDialog', 'native_filedlg_ClassifyPath', 'native_filedlg_ScanDirectory', 'native_filedlg_PrepareFilter', 'native_filedlg_HandlePointer', 'native_filedlg_CreatePathNode', 'native_filedlg_AppendPathNode', 'native_gui_FDlg_MemFree', 'native_filedlg_SyncSelectedNames', 'native_filedlg_CommitSelection', 'native_filedlg_AccessPath', 'native_gui_FDlg_GetPathNameLen', 'native_gui_FDlg_GetPathName', 'native_gui_FDlg_GetFileName', 'native_gui_FDlg_GetFileExt', 'native_gui_FDlg_GetFileTitle', 'native_gui_FDlg_GetStatPosition', 'native_gui_FDlg_GetNextPathName', 'native_gui_FDlg_GetNextPathNameLen', 'native_gui_FDlg_GetFPathHead', 'native_filedlg_Lowercase', 'native_filedlg_NameProc', 'native_filedlg_RunNameDialog', 'native_gui_FileDlgInit')
from file_dialog_layout import STATE_BASE,validate_layout
P = STATE_BASE
NODE = 41746432
OUT = NODE + 256
HEAP = 41091072
w = lambda x: struct.pack('<I', x & 4294967295)
from pathlib import Path
import collections, gzip, hashlib, json, struct
from fs_stream_oracle_common import actual_RTC_bridges
from settings_native_bridges import actual_native_GDI_C_calls
from test_c_recovery import STACK
from test_system_c import RET
import file_dialog_oracle as O

def raw_paths(guests, look, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    records = []
    counts = collections.Counter()

    def setup(size=32768):
        validate_layout(live_heap=(HEAP,HEAP+size))
        for i, g in enumerate(guests):
            r = g.remote
            r.write(0, bytes(256))
            r.write(HEAP, bytes(32768))
            r.write(NODE, b'\xa5' * 1024)
            r.write(36665856, b'Z' * 2048)
            r.write(37285600, b'\xa5' * 16)
            r.write(36078200, w(0))
            r.write(STACK - 4096, bytes(4096))
            sem = 36806340 + 48
            r.write(sem, w(sem) + w(sem) + b'\x01\x01\x00\x00')
            r.write(36806144, b'\x00\x00')
            assert g.run(look[i]['native_heap_init'], [HEAP, HEAP + size])[0] == 0

    def case(name, args, label, reset=True, init=(), heap_size=32768):
        if reset:
            setup(heap_size)
        rows = []
        compared = max([1024] + [len(b) + 1024 for a, b in init if a == P])
        for i, g in enumerate(guests):
            # setup initialized only the first1024 bytes. The long cases
            # compare up to66562 bytes, including untouched guard storage.
            # Make that complete private tail an explicit, equal input.
            if compared>1024:
                assert reset
                from file_dialog_path_guard_inputs import initialize_long_path_guard_tails
                initialize_long_path_guard_tails(g.remote,compared)
            for a, b in init:
                g.remote.write(a, b)
            value, events = g.run(look[i][name], args)
            rows.append({'value': value, 'events': events, 'node_output': g.remote.read(NODE, compared).hex(), 'input_strings': g.remote.read(P, compared).hex(), 'paths_global': g.remote.read(36665856, 2048).hex(), 'classifier': g.remote.read(37285600, 16).hex(), 'heap': g.remote.read(HEAP, 32768).hex(), 'heap_globals': g.remote.read(36808592, 20).hex(), 'errno': g.remote.read(36078200, 4).hex()})
        if any((r != rows[0] for r in rows[1:])):
            (out / 'first-difference.json').write_text(json.dumps({'name': name, 'label': label, 'args': list(map(hex, args)), 'rows': rows}, indent=2) + '\n', encoding='utf-8')
            raise AssertionError((name, label))
        counts[name] += 1
        records.append({'function': name, 'label': label, 'value': rows[0]['value'], 'digest': hashlib.sha256(json.dumps(rows[0], sort_keys=True).encode()).hexdigest()})
        return rows[0]['value']
    strings = [b'', b'bare', b'file.txt', b'A:\\file.txt', b'A:\\dir\\file.tar.gz', b'A:\\dir.name\\bare', b'A:\\', b'A:\\.hidden', b'A:\\last.', b'A:\\a..b', b'A:/no-backslash.ext', bytes.fromhex('413a5cb6c1d0b42e747874')]
    funcs = ['native_gui_FDlg_GetPathNameLen', 'native_gui_FDlg_GetPathName', 'native_gui_FDlg_GetFileName', 'native_gui_FDlg_GetFileExt', 'native_gui_FDlg_GetFileTitle']
    for data in strings:
        initial = [(P, data + b'\x00'), (NODE, struct.pack('<H2xII', len(data), P, 0))]
        for name in funcs:
            args = [NODE] if name.endswith('Len') else [OUT, NODE]
            case(name, args, data.hex(), init=initial)
            if not name.endswith('Len'):
                case(name, [P, NODE], 'in-place-' + data.hex(), init=initial)
        case('native_filedlg_CreatePathNode', [P], 'allocate-' + data.hex(), init=[(P, data + b'\x00')])
        case('native_filedlg_ClassifyPath', [P], 'classify-' + data.hex(), init=[(P, data + b'\x00')])
    for name in funcs:
        case(name, [0] if name.endswith('Len') else [OUT, 0], 'null-head')
        if not name.endswith('Len'):
            case(name, [0, NODE], 'null-output')
    for size in [16, 32, 48]:
        case('native_filedlg_CreatePathNode', [P], 'real-heap-capacity-' + str(size), init=[(P, b'A:\\long-name.txt\x00')], heap_size=size)
    case('native_filedlg_CreatePathNode', [0], 'null-source')
    case('native_filedlg_ClassifyPath', [0], 'null-source-observed-ROM0-byte-zero')
    for data in [b'A:\\\x00', b'A:\\dir\\\x00', b'NO-SEPARATOR\x00']:
        case('native_filedlg_ClassifyPath', [0], 'null-source-mapped-nonempty-' + data.hex(), init=[(0, data)])
    case('native_filedlg_ClassifyPath', [P], 'real-classifier-allocation-failure', init=[(P, b'A:\\long-name.txt\x00')], heap_size=16)
    for data in [b'', b'AbZ09az', bytes(range(1, 256))]:
        case('native_filedlg_Lowercase', [P], data.hex(), init=[(P, data + b'\x00')])
    for length in [65535, 65536, 65537]:
        data = b'A:\\' + b'a' * (length - 7) + b'.ext'
        assert len(data) == length
        init = [(P, data + b'\x00'), (NODE, struct.pack('<H2xII', length & 65535, P, 0))]
        for name in ['native_gui_FDlg_GetPathNameLen', 'native_gui_FDlg_GetFileExt', 'native_gui_FDlg_GetFileTitle']:
            case(name, [NODE] if name.endswith('Len') else [OUT, NODE], '16bit-length-' + str(length), init=init)
    init = [(P, b'A:\\a.txt\x00'), (P + 32, b'B:\\b.bin\x00'), (NODE, struct.pack('<H2xII', 8, P, NODE + 12)), (NODE + 12, struct.pack('<H2xII', 8, P + 32, 0))]
    case('native_gui_FDlg_GetStatPosition', [NODE], 'set-cursor', init=init)
    case('native_gui_FDlg_GetNextPathNameLen', [], 'first-length', reset=False)
    case('native_gui_FDlg_GetNextPathName', [OUT], 'first-copy-has-next', reset=False)
    case('native_gui_FDlg_GetNextPathNameLen', [], 'second-length', reset=False)
    case('native_gui_FDlg_GetNextPathName', [OUT], 'last-copy-returns-minus-one', reset=False)
    case('native_gui_FDlg_GetNextPathNameLen', [], 'exhausted-length', reset=False)
    case('native_gui_FDlg_GetNextPathName', [OUT], 'exhausted-copy', reset=False)
    case('native_gui_FDlg_GetStatPosition', [0], 'null-cursor-input-does-not-clear', reset=False)
    case('native_gui_FDlg_GetNextPathName', [0], 'null-next-output', reset=False)
    case('native_gui_FDlg_GetFPathHead', [], 'head-getter', init=[(36667508, w(NODE))])
    case('native_gui_FileDlgInit', [], 'real-RET-empty-function')
    for head, node in [(0, 0), (0, NODE), (NODE, 0), (NODE, NODE + 24)]:
        case('native_filedlg_AppendPathNode', [head, node], 'head-%x-node-%x' % (head, node), init=[(NODE, struct.pack('<H2xII', 1, P, 0)), (NODE + 24, struct.pack('<H2xII', 1, P, 0))])
    head = case('native_filedlg_CreatePathNode', [P], 'ownership-node-1', init=[(P, b'A:\\first.txt\x00')])
    tail = case('native_filedlg_CreatePathNode', [P + 64], 'ownership-node-2', reset=False, init=[(P + 64, b'A:\\second.txt\x00')])
    case('native_filedlg_AppendPathNode', [head, tail], 'ownership-real-append', reset=False)
    case('native_gui_FDlg_MemFree', [head], 'ownership-real-free-both', reset=False, init=[(36667508, w(head))])
    case('native_gui_FDlg_MemFree', [0], 'null-free-preserves-head', init=[(36667508, w(NODE))])
    with gzip.open(out / 'cases.json.gz', 'wt', encoding='utf-8') as stream:
        json.dump(records, stream)
    result = {'result': 'PATH_COMPONENT_PASS_NOT_FULL_FAMILY', 'records': len(records), 'per_function': dict(counts), 'C_providers_execute': True, 'real_heap_ROS_string_providers': True, 'NAND_opened': False, 'caller_owned_guests_not_closed': True}
    (out / 'validation.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, indent=2))
    return result | {'cases': records, 'case_count': len(records), 'function_calls': sum(counts.values())}

def raw_messages(guests, lookup, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    records = []
    counts = collections.Counter()
    subjects = collections.Counter()
    direct = []
    extra_phase = False
    extra_only = False
    family = set(FAMILY_FUNCTIONS)

    def case(label, *, directory=b'A:\\', filter=b'*.*||', open=1, flags=2, limit=0, confirm=6, kind='main', action=None, name=b'test', prepare=None, host=O.F.PARENT):
        if extra_only and (not extra_phase):
            return
        adapters = O.initialize(guests, lookup)
        values = []
        with actual_RTC_bridges(adapters, lookup, out), actual_native_GDI_C_calls(adapters, lookup, out):
            for index, a in enumerate(adapters):
                O.add_medium_files(a)
                r = a.remote
                a.confirm = confirm
                if prepare:
                    prepare(a)
                r.write(O.DIRECTORY, directory + b'\x00')
                r.write(O.FILTER, (filter or b'') + b'\x00')
                r.write(O.NAME, name + b'\x00')
                r.write(O.INFO, struct.pack('<3IB3x4I', limit, open, flags, 55, O.DIRECTORY, O.FILTER if filter is not None else 0, 0, 0))
                history = []
                seen = []
                steps = []
                stack_slots = []
                stack_evidence = []
                inside = []
                visited = set()

                def call(n, args, v):
                    result, events = a.nested(r, v, n, args)
                    steps.append({'function': n, 'return': result, 'events': events})
                    counts[n] += index == 0
                    if n in family:
                        direct.append({'label': label, 'implementation': index, 'function': n, 'address': hex(lookup[index][n]), 'arguments': args, 'invocation': 'explicit-entry-invocation-with-live-dialog-suspended'})
                        subjects[n] += index == 0
                    return result

                def get_message(remote, v):
                    window = v[7]
                    callback = O.F.u32(r, window + 116)
                    which = next((n for n in ('native_filedlg_MainProc', 'native_filedlg_NameProc') if lookup[index][n] == callback))
                    template = 37285616 if which == 'native_filedlg_MainProc' else 37285896
                    pointer = O.F.u32(r, template + 44)
                    assert 41877504 <= pointer < STACK and O.F.u32(r, window + 108) == template
                    first = window not in visited
                    visited.add(window)
                    if first:
                        assert O.F.u32(r, pointer) == 2
                    for field in (template + 44,):
                        stack_slots.append((field, pointer, 'DialogBoxIndirectParam automatic int result'))
                        stack_evidence.append({'implementation': index, 'field': hex(field), 'actual_pointer': hex(pointer), 'live_value': 2, 'producer': 'actual DialogBoxIndirectParam: window+108->template; template+44->automatic int result'})
                    history.extend(O.callback_fields(a, window))
                    seen.append({'window': window, 'procedure': which})
                    child = lambda item: call('native_gui_GetDlgItem', [window, item], v)

                    def send(message, wp=0, lp=0):
                        return call('native_gui_SendMessage', [window, message, wp, lp], v)
                    closed = action(a, window, which, v, call, send, child) if action and first else not first
                    inside.append(O.snapshot(a, lookup[0], history, stack_slots))
                    if not closed and O.F.u32(r, window) & 65535 == 1:
                        send(102, 2, 0)
                    return {'observe': 'real-dialog-loop-after-controlled-messages', 'window': window, 'procedure': which}
                a.observers[lookup[index]['native_gui_GetMessage']] = get_message
                if kind == 'main':
                    entry = 'native_gui_FileDialog'
                    args = [host, O.INFO]
                else:
                    entry = 'native_filedlg_RunNameDialog'
                    args = [host, O.NAME, O.FILTER]
                result, events = a.run(lookup[index][entry], args)
                counts[entry] += index == 0
                subjects[entry] += index == 0
                direct.append({'label': label, 'implementation': index, 'function': entry, 'address': hex(lookup[index][entry]), 'arguments': args, 'invocation': 'explicit-modal-entry'})
                post = []
                if result == 1 and kind == 'main':
                    head, called = a.run(lookup[index]['native_gui_FDlg_GetFPathHead'], [])
                    counts['native_gui_FDlg_GetFPathHead'] += index == 0
                    value, called = a.run(lookup[index]['native_gui_FDlg_MemFree'], [head])
                    counts['native_gui_FDlg_MemFree'] += index == 0
                    post.append({'head': head, 'free_return': value, 'events': called})
                values.append({'return': result, 'events': events, 'dialog_callbacks': seen, 'steps': steps, 'inside': inside, 'post': post, 'state': O.snapshot(a, lookup[0], history, stack_slots)})
                with (out / 'typed-stack-slot-evidence.jsonl').open('a', encoding='utf-8') as stream:
                    for row in stack_evidence:
                        stream.write(json.dumps({'label': label, **row}) + '\n')
            if values[1:] != [values[0]] * 2:
                (out / 'first-difference.json').write_text(json.dumps({'label': label, 'values': values}, indent=2) + '\n')
                raise AssertionError((label, 'threeway message difference'))
        records.append({'label': label, 'result': values[0]['return'], 'digest': hashlib.sha256(json.dumps(values[0], sort_keys=True).encode()).hexdigest()})
        with gzip.open(out / (str(len(records)).zfill(3) + '-values.json.gz'), 'wt', encoding='utf-8') as stream:
            json.dump(values, stream)
        (out / 'progress.json').write_text(json.dumps(records, indent=2) + '\n')
        print('FileDialog messages PASS', len(records), label, flush=True)
    case('natural-cancel-open-multiple')
    case('natural-cancel-save', open=0)
    case('filtered-files', filter=b'*.txt|*.bda||')
    case('subdirectory-real-enumeration', directory=b'A:\\' + bytes.fromhex('cfb5cdb3') + b'\\')
    case('name-dialog-natural-cancel', kind='name')

    def selections(indices):

        def action(a, window, which, v, call, send, child):
            assert which == 'native_filedlg_MainProc'
            box = child(103)
            edit = child(101)
            model = a.lists[box]
            directories = O.F.u32(a.remote, 36667512)
            selected = [directories + x if x >= 0 else -x - 1 for x in indices]
            assert all((x < len(model['items']) for x in selected)), (indices, model)
            model['selection'] = selected
            model['current'] = selected[0] if selected else -1
            call('native_filedlg_SyncSelectedNames', [box, edit], v)
        return action
    for indices in [[], [-1], [0], [0, 1], [-1, 0, 1]]:
        for limit in [0, 1, 2]:
            case('sync-' + str(indices) + '-limit-' + str(limit), limit=limit, action=selections(indices))

    def commit(typed, selected=(), accept=False):

        def action(a, window, which, v, call, send, child):
            box = child(103)
            edit = child(101)
            model = a.lists[box]
            directories = O.F.u32(a.remote, 36667512)
            model['selection'] = [directories + x if x >= 0 else -x - 1 for x in selected]
            model['current'] = model['selection'][0] if model['selection'] else -1
            a.edits[edit] = typed
            result = call('native_filedlg_CommitSelection', [window, 36667464], v)
            if accept and result == 2:
                send(102, 1, 0)
                return True
            return False
        return action
    case('commit-typed-existing', action=commit(b'README.TXT', accept=True))
    case('commit-quoted-two-existing', action=commit(b'"README.TXT" "DATA.BDA"', accept=True))
    case('commit-unclosed-quote', action=commit(b'"README.TXT'))
    case('commit-missing-open', action=commit(b'MISSING.TXT'))
    case('commit-save-new', open=0, action=commit(b'NEW.TXT', accept=True))
    case('commit-save-existing-confirm', open=0, action=commit(b'README.TXT', accept=True))
    case('commit-save-existing-reject', open=0, confirm=7, action=commit(b'README.TXT'))
    case('commit-empty-no-selection', action=commit(b''))
    case('commit-empty-selected-first-file', action=commit(b'', (0,), True))
    case('commit-empty-selected-two-files-native-first-only', action=commit(b'', (0, 1), True))
    case('commit-directory-navigation', action=commit(b'', (-1,)))

    def main_messages(messages):

        def action(a, window, which, v, call, send, child):
            for message, wp, lp in messages:
                send(message, wp, lp)
        return action
    case('main-explicit-paint', action=main_messages([(177, 0, 0)]))
    for open, flags in [(1, 2), (1, 0), (0, 0)]:
        case('main-help-' + str(open) + '-' + str(flags), open=open, flags=flags, action=main_messages([(2045, 0, 0)]))
        for x, y in [(10, 190), (50, 190), (75, 190), (105, 190), (120, 190), (154, 197), (159, 200)]:
            packed = y << 16 | x
            case('pointer-' + str((open, flags, x, y)), open=open, flags=flags, action=main_messages([(1, 0, packed), (80, 0, 0), (2, 0, packed)]))
    case('checkbox-release-outside-native-toggle', action=main_messages([(1, 0, 190 << 16 | 10), (2, 0, 20 << 16 | 159)]))

    def key_enter(a, window, which, v, call, send, child):
        a.edits[child(101)] = b'README.TXT'
        send(16, 28)
        send(18, 28)
        return True
    case('main-key-enter-real-accept', action=key_enter)
    case('main-key-release-without-down', action=main_messages([(18, 28, 0)]))
    case('main-mismatched-key-release-clears-latch', action=main_messages([(16, 28, 0), (18, 27, 0), (18, 28, 0)]))

    def double_click(a, window, which, v, call, send, child):
        box = child(103)
        index = O.F.u32(a.remote, 36667512)
        a.lists[box]['selection'] = [index]
        a.lists[box]['current'] = index
        a.edits[child(101)] = b''
        send(288, 7 << 16 | 103)
        send(288, 7 << 16 | 103)
        return True
    case('main-doubleclick-post-message-real-queue', action=double_click)

    def name_enter(a, window, which, v, call, send, child):
        a.edits[child(102)] = b'hello'
        send(16, 28)
        return True
    case('name-enter-append-selected-extension', kind='name', filter=b'*.txt|*.bda||', action=name_enter, name=b'hello')
    for character in [92, 47, 42, 63, 34, 60, 62, 124, 58, 65]:
        case('name-input-character-' + str(character), kind='name', action=main_messages([(17, character, 0)]))

    def name_bad_dot(a, window, which, v, call, send, child):
        a.edits[child(102)] = b'.hidden'
        send(16, 28)
    case('name-enter-leading-dot-warning', kind='name', action=name_bad_dot)
    from file_dialog_extra_scenarios import add_cases
    extra_phase = True
    add_cases(case)
    with gzip.open(out / 'cases.json.gz', 'wt', encoding='utf-8') as f:
        json.dump(records, f)
    (out / 'direct-entry-addresses.json').write_text(json.dumps(direct, indent=2) + '\n')
    (out / 'validation.json').write_text(json.dumps({'result': 'PRIVATE_MESSAGE_CASES_PASS', 'cases': len(records), 'per_function': dict(counts), 'direct_subjects_only': dict(subjects), 'direct_address_invocations': len(direct)}, indent=2) + '\n')
    entry_by_label = {row['label']: row['function'] for row in direct if row['implementation'] == 0 and row['invocation'] == 'explicit-modal-entry'}
    for row in records:
        row['function'] = entry_by_label[row['label']]
    return {'result': 'PASS', 'cases': records, 'case_count': len(records), 'function_calls': sum(subjects.values()), 'per_function': dict(subjects), 'explicit_entry_invocations': direct}
