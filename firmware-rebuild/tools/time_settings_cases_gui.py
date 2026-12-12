from time_settings_oracle_common import *
import time_settings_gui_fixture as F
import time_settings_gui_runtime as GUI
from time_settings_sdk_probe import build_probe
from time_settings_image_inputs import validate_and_save_SDK_words,restore_SDK_words
HEAP=0x2730000
HEAP_SIZE=0x24000
FRAMEBUFFER=0x27c4000
FRAMEBUFFER_SIZE=160*240//4
TIME=bytes([23,59,58,0])+struct.pack("<2H",999,36525)
DATE=struct.pack("<H4B",2000,2,29,2,0)
FILTER=None
class TimeGuiGuest(TimeGuest):

    def __init__(self, *args):
        super().__init__(*args)
        # The real synchronous DMA leaf unconditionally enables IE at return.
        # A normal running GUI task enters with IE enabled. Keep the strict
        # caller PSR check unchanged; pure Time cases retain their old PSR=0.
        self.initial_PSR = 0x10
        self.confirm = 6
        self.created = []
        self.callback_fields = []
        self.local_pointers = []
        self.input_groups = {}
        self.widgets = {}
        self.handlers, self.observers = GUI.make_handlers(self, self.lookup)
        self.observers = {}
        self.handlers.update({33574708: self.rtc_get, 33574592: self.rtc_set, 33975494: self.alarm_recompute, 34169524: self.format, 33728010: self.messagebox, GUI.EXTERNAL_LIST: self.listbox})
        from rtc_provider_scope import bind_Time_component_RTC
        allowed,self.RTC_component_contracts=bind_Time_component_RTC(self.lookup,self.handlers,self.index)
        from time_alarm_provider_scope import bind_Time_component_Alarm
        alarm_allowed,self.Alarm_component_contracts=bind_Time_component_Alarm(self.lookup,self.handlers,self.index)
        allowed|=alarm_allowed
        from format_provider_scope import actual_format_contract,remove_old_format_fixture
        self.formatter_contract=actual_format_contract(self.lookup,self.index)
        self.formatter_entries=[]
        remove_old_format_fixture(self.handlers,self.formatter_contract)
        for pc in self.handlers:
            assert pc not in self.lookup.values()or pc in allowed,'fixture would replace undeclared C provider'

    def run(self,address,args):
        if self.formatter_contract is not None:
            self.observers[self.formatter_contract['primary']]=self.observe_real_formatter
        return super().run(address,args)

    def observe_real_formatter(self,remote,registers):
        from format_provider_scope import entry_observation
        self.formatter_entries.append(entry_observation(remote,registers))
        return None

    def cstring(self, address, limit=4096):
        result = bytearray()
        while len(result) < limit:
            b = self.remote.read(address + len(result), min(64, limit - len(result)))
            if 0 in b:
                return bytes(result) + b[:b.index(0)]
            result.extend(b)
        raise AssertionError(('unbounded interface string', hex(address)))

    def rtc_get(self, r, v):
        r.write(v[6], TIME)
        r.write(v[7], DATE)
        return (0, {'backend': 'RTC-Get', 'TimeInfo8': TIME.hex(), 'DateInfo6': DATE.hex()})

    def rtc_set(self, r, v):
        raw = r.read(v[18] + 4, 14)
        return (0, {'backend': 'RTC-Set-by-value', 'TimeInfo8': raw[:8].hex(), 'DateInfo6': raw[8:].hex()})

    def alarm_recompute(self, r, v):
        return (0, {'backend': 'unrestored-native-GetNewestAlarmInfo', 'arguments': []})

    def format(self, r, v):
        fmtptr = F.u32(r, v[18] + 4)
        fmt = self.cstring(fmtptr)
        cursor = v[18] + 8
        result = bytearray()
        arguments = []
        last = 0
        for m in re.finditer(b'%([0 ]?)(\\d*)[du]', fmt):
            result += fmt[last:m.start()]
            value = F.u32(r, cursor)
            cursor += 4
            kind = m.group()[-1:]
            signed = value if kind == b'u' or value < 2147483648 else value - 4294967296
            text = str(signed).encode()
            width = int(m[2] or b'0')
            pad = m[1] or b' '
            if len(text) < width:
                if text.startswith(b'-') and pad == b'0':
                    text = b'-' + pad * (width - len(text)) + text[1:]
                else:
                    text = pad * (width - len(text)) + text
            result += text
            arguments.append(value)
            last = m.end()
        result += fmt[last:]
        assert b'%' not in re.sub(b'%[0 ]?\\d*[du]', b'', fmt), fmt
        r.write(v[6], bytes(result) + b'\x00')
        return (len(result), {'backend': 'sprintf-two-fixed', 'format': fmt.hex(), 'arguments': arguments, 'output': bytes(result).hex()})

    def text(self, r, v):
        length = F.u32(r, v[18] + 4)
        text = self.cstring(v[9])
        if length != 4294967295:
            text = text[:length]
        return (0, {'backend': 'unrestored-TextOutLen', 'dc': v[6], 'x': v[7], 'y': v[8], 'length': length, 'text': text.hex()})

    def messagebox(self, r, v):
        return (self.confirm, {'backend': 'MessageBox', 'window': v[6], 'text': self.cstring(v[7]).hex(), 'caption': self.cstring(v[8]).hex(), 'style': v[9], 'reply': self.confirm})

    def move(self, r, v):
        a = list(v[6:10]) + [F.u32(r, v[18] + 4), F.u32(r, v[18] + 8)]
        return (1, {'backend': 'unrestored-MoveWindow', 'arguments': a})

    def listbox(self, r, v):
        window, message, wp, lp = v[6:10]
        obj = self.widgets.setdefault(window, {'items': [], 'selected': 0})
        a = [window, message, wp, lp]
        if message in [37, 38]:
            if wp:
                a[2] = r.read(wp, 16).hex()
            if lp and message == 38:
                a[3] = r.read(lp, 16).hex()
        if message in [176, 178] and lp:
            a[3] = r.read(lp, 16).hex()
        event = {'backend': 'unrestored-native-listbox', 'arguments': a}
        if message == 61824:
            text = self.cstring(lp)
            a[3] = {'string': text.hex()}
            obj['items'].append(text)
            return (len(obj['items']) - 1, event)
        if message == 61854:
            obj['selected'] = wp
        if message == 61855:
            return (obj['selected'], event)
        return (0, event)

    def natural_inputs(self, groups):
        self.input_groups = {k: list(v) for k, v in groups.items()}
        for name, pc in self.lookup.items():
            if name not in self.trace_subjects:
                continue

            def entered(r, v, name=name, pc=pc):
                self.entry_log.append({'provider': name, 'entry': hex(pc), 'machine_first8': r.read(pc, 8).hex(), 'registers': v, 'caller_PC': hex(F.u32(r, v[18]))})
            self.observers[pc] = entered
            self.one_shot.add(pc)

        def observe(r, v):
            window = v[7]
            callback = F.u32(r, window + 116)
            names = [n for n in ['native_time_WindowProc', 'native_time_FormatWindowProc'] if self.lookup[n] == callback]
            assert len(names) == 1, (hex(window), hex(callback))
            name = names[0]
            self.callback_fields.append((window + 116, name))
            posted = []
            if name == 'native_time_WindowProc':
                pointer = F.u32(r, window + 108)
                if (window + 108, pointer) not in self.local_pointers:
                    self.local_pointers.append((window + 108, pointer))
            queue = self.input_groups.get(name, [])
            if queue:
                group = queue.pop(0)
                for message, wp, lp in group:
                    result, events = GUI.run_actual(self, self.lookup['native_gui_PostMessage'], [window, message, wp, lp], self.handlers, {}, stack=41869312, stop=41939040)
                    assert result == 0
                    posted.append({'message': message, 'wp': wp, 'lp': lp, 'return': result, 'events': events})
                r.setregs(v)
            return {'observe': 'natural-GetMessage-input', 'window': window, 'callback': name, 'posted': posted}
        self.observers[self.lookup['native_gui_GetMessage']] = observe

def initialize(guests, lookup):
    F.make_fixture(guests, lookup, normal=(F.PARENT,), style=134217728)
    for i, g in enumerate(guests):
        g.observers.clear()
        g.one_shot.clear()
        g.entry_log.clear()
        g.created.clear()
        g.callback_fields.clear()
        g.local_pointers.clear()
        g.input_groups.clear()
        g.widgets.clear()
        g.confirm = 6
        r = g.remote
        r.write(HEAP, bytes([106]) * HEAP_SIZE)
        r.write(STATE, state())
        r.write(16349, b'\x80')
        r.write(36728824, word(0))
        gc = bytearray(168)
        gc[:72] = words(160, 240, 160, 240, 1, 2, 40, FRAMEBUFFER_SIZE, 1, 3, 0, 0, 0, 160, 240, 4, 0, FRAMEBUFFER)
        r.write(F.GC, gc)
        r.write(FRAMEBUFFER, bytes([27]) * FRAMEBUFFER_SIZE)
        r.write(37226196, word(160))
        r.write(36254444, word(0))
        g.pixel_fields = [(F.GAL + 68, 'native_gui_gal_SetClipping'), (F.GAL + 84, 'native_gui_gal_GetFgColor'), (F.GAL + 88, 'native_gui_gal_SetFgColor'), (F.GAL + 92, 'native_gui_gal_MapColor'), (F.GAL + 96, 'native_gui_gal_UnmapPixel'), (F.GAL + 176, 'native_gui_gal_DrawPixel'), (F.GAL + 180, 'native_gui_gal_GetPixel'), (F.GC + 108, 'native_gui_fb2_DrawPixel'), (F.GC + 112, 'native_gui_fb2_ReadPixel')]
        for field, name in g.pixel_fields:
            r.write(field, word(lookup[i][name]))
        for index in range(17):
            r.write(F.PIXELS + index * 4, word(index & 3))
        r.write(37224448, bytes(16))
        r.write(36668756, r.read(35719580, 28))
        r.write(36805120, bytes(2816))
        r.write(36806136, F.w(F.BASE + 31232))
        r.write(36806144, b'\x00\x00')
        for sem in [36806352, 36806388]:
            r.write(sem, word(sem) + word(sem) + bytes([1, 1, 0, 0]))
        value, _ = g.run(lookup[i]['native_heap_init'], [HEAP + 256, HEAP + HEAP_SIZE - 256])
        assert value == 0
        from gui_actual_font_input import initialize as initialize_actual_font
        initialize_actual_font(g,lookup[i],F,GUI.run_actual)
        from gui_actual_font_input import initialize_copy_methods
        initialize_copy_methods(g,lookup[i],F)
        g.pixel_fields += g.actual_font_fields
        g.run(lookup[i]['native_gui_caption_pool_init'], [])
        GUI.register_external(g, lookup[i], g.handlers, {}, 35852124, GUI.EXTERNAL_LIST)

def exercise(guests, lookup, out):
    out = Path(out)
    out.mkdir(exist_ok=True)
    records = []
    counts = collections.Counter()

    def one(short, args, label, raw=None, fmt=128, writes=(), regions=None, setup=None, callbacks=(), entry=None):
        if FILTER and FILTER not in label:
            return
        initialize(guests, lookup)
        if setup:
            setup()
        if regions is None:
            regions = [(F.BASE, F.SIZE), (F.G, F.GS), (F.K, F.KS), (HEAP, HEAP_SIZE), (36808592, 20), (36078200, 4), (36728824, 40), (16349, 1), (DATA, 256), (FRAMEBUFFER, FRAMEBUFFER_SIZE)]
        values = []
        name = 'native_time_' + short
        for i, g in enumerate(guests):
            (out / 'active-case.json').write_text(json.dumps({'function': name, 'label': label, 'guest': i, 'completed': len(records)}))
            g.remote.write(STATE, raw or state())
            g.remote.write(16349, bytes([fmt]))
            g.remote.write(DATA, bytes([165]) * 256)
            for at, data in writes:
                g.remote.write(at, data)
            given = args(i, g) if callable(args) else args
            callargs = [lookup[i][x] if isinstance(x, str) else x for x in given]
            address = entry(i, g) if entry else lookup[i][name]
            result, events = g.run(address, callargs)
            if g.entry_log:
                (out / f'{label}-guest{i}-actual-Time-entry-trace.json').write_text(json.dumps(g.entry_log, indent=2))
            memory = []
            fields = list(callbacks) + g.callback_fields + g.pixel_fields
            for at, size in regions:
                from gui_actual_font_input import normalize as normalize_actual_font
                data = normalize_actual_font(g,lookup[i],lookup[0],at,g.remote.read(at,size))
                for field, provider in fields:
                    if at <= field <= at + size - 4:
                        assert F.u32(g.remote, field) == lookup[i][provider]
                        data[field - at:field - at + 4] = word(lookup[0][provider])
                for field, pointer in g.local_pointers:
                    if at <= field <= at + size - 4 and F.u32(g.remote, field) == pointer:
                        assert STACK - 4096 <= pointer < STACK
                        data[field - at:field - at + 4] = word(41877504)
                memory.append(data.hex())
            from gui_actual_font_input import state as actual_font_state
            values.append({'return': result, 'events': events, 'memory': memory, 'actual_font':actual_font_state(g,lookup[i],lookup[0]), 'widgets': {str(k): {'items': [x.hex() for x in v['items']], 'selected': v['selected']} for k, v in g.widgets.items()}})
        if values[1:] != values[:1] * 2:
            (out / 'first-difference.json').write_text(json.dumps({'function': name, 'label': label, 'args': given, 'regions': regions, 'values': values}, indent=2))
            raise AssertionError((name, label))
        records.append({'function': name, 'label': label, 'args': given, 'return': values[0]['return'], 'digest': hashlib.sha256(json.dumps(values[0], sort_keys=True).encode()).hexdigest()})
        counts[name] += 1
        (out / 'progress.json').write_text(json.dumps(records, indent=2))
        if len(records) % 10 == 0:
            print('time GUI PASS', len(records), flush=True)
    for args in [[58, 59, 23, 29, 2, 2000], [0, 0, 0, 1, 1, 1901], [255, 256, 257, 258, 259, 65537]]:
        one('WriteClock', args, 'rtc-byvalue-' + str(args))
    for ptrs in [[DATA + i * 4 for i in range(6)], [DATA] * 6, [DATA, DATA + 4, DATA, DATA + 8, DATA + 4, DATA]]:
        one('ReadClock', ptrs, 'rtc-output-alias-' + str(ptrs))
    for callback in ['native_time_WindowProc', 'native_time_FormatWindowProc']:
        one('BuildWindow', [DATA, callback, 35852192, 0, 305419896], 'constructor-' + callback, callbacks=[(DATA + 24, callback)])
    for field in [0, 1, 2, 3, 4]:
        for editing, digits in [(0, 0), (1, 1), (1, 2), (1, 3)]:
            one('PaintTimeFields', [F.DC, 10, 12, 22], f'paint-fields-{field}-{editing}-{digits}', state(2000, 2, 29, 12, 59, 58, field=field, editing=editing, digits=digits))
    for selected in [0, 1, -1]:
        one('PaintChoices', [F.DC, 10, 78, 4, 3, selected & 4294967295, 35852140, 35852144], 'radio-eight-arguments-' + str(selected))
    for key in [0, 7, 8, 15, 101, 255]:
        one('PaintKeypad', [F.PARENT, F.DC], f'keypad-{key}', state(hover=key, keypad=1))
    for x, y, field, editing, digits in [(56, 13, 1, 0, 0), (96, 13, 0, 0, 0), (120, 13, 1, 0, 0), (56, 35, 0, 0, 0), (80, 35, 3, 0, 0), (64, 13, 0, 1, 1), (88, 13, 0, 1, 3), (112, 13, 1, 1, 1), (72, 35, 3, 1, 1), (56, 12, 2, 0, 0)]:
        one('SelectFieldAt', [50, 12, x, y, 22], f'select-field-{x}-{y}-{field}-{editing}-{digits}', state(field=field, editing=editing, digits=digits))
    for key in [14, 1, 28, 105, 106, 103, 108, 4294967295]:
        one('ProcessKey', [F.PARENT, key], 'keyboard-' + str(key), state(field=4, digits=2, editing=1))
    one('FinishField', [], 'finish-edit', state(year=2050, digits=3, editing=1))
    one('ActivateEditing', [F.PARENT], 'activate-edit', state(year=2050, digits=3, editing=1, keypad=1))
    for x, y in [(61, 99), (75, 113), (85, 99), (99, 113), (60, 99), (61, 98)]:
        one('SelectAmPmAt', [F.PARENT, x, y], f'AMPM-{x}-{y}', fmt=0)
    for x, y in [(1, 186), (21, 186), (21, 204), (0, 186)]:
        one('MoveDigitHover', [F.PARENT, x, y], f'hover-{x}-{y}', state(pressed=0, keypad=1))
        one('ReleaseDigitKey', [F.PARENT, x, y], f'release-digit-{x}-{y}', state(pressed=0, keypad=1))
    before = words(2000, 1, 1, 12, 0) + bytes([0, 0]) + struct.pack('<3h', 1, 1, 0) + bytes([0, 255]) + struct.pack('<2h', 0, 0)
    one('InvalidateChanges', [F.PARENT, DATA], 'paint-state-change', state(month=2, field=1, keypad=1), writes=[(DATA, before)])

    def root_inputs(groups):
        return lambda: [g.natural_inputs(groups) for g in guests]
    for messages, label in [([[(16, 1, 0)]], 'cancel-unchanged'), ([[(16, 28, 0)]], 'commit-enter'), ([[(177, 0, 0)], [(1, 0, 11 | 80 << 16), (2, 0, 11 | 80 << 16)], [(16, 28, 0)]], 'paint-toggle-24-commit'), ([[(16, 103, 0)], [(16, 1, 0)]], 'change-confirm-yes')]:
        one('settings', [305419896], 'natural-' + label, setup=root_inputs({'native_time_WindowProc': messages}))
    one('RunFormatPicker', [], 'natural-format-picker', setup=root_inputs({'native_time_FormatWindowProc': [[(16, 1, 0)]]}))
    for text in [b'', b'0', b'2000/02/29', b'\x81@A']:
        one('DrawTextCells', [F.DC, DATA, 60, 12], 'text-cells-' + text.hex(), writes=[(DATA, text + b'\x00')])
    for x, y, w, h in [(0, 0, 1, 1), (50, 12, 80, 38), (-1, -2, 0, 0)]:
        one('InvalidateBox', [F.PARENT, x & 4294967295, y & 4294967295, w, h], f'invalidate-box-{x}-{y}-{w}-{h}')
    initial = words(2000, 1, 1, 12, 0) + struct.pack('<hH', 0, 42405) + words(0) + struct.pack('<hH', 1, 1)

    def actual_window(proc='native_time_WindowProc', confirm=6, groups=None):

        def create():
            for i, g in enumerate(guests):
                g.confirm = confirm
                g.run(lookup[i]['native_time_BuildWindow'], [DATA, lookup[i][proc], 35852192, 0, DATA + 128])
                window, _ = g.run(lookup[i]['native_gui_CreateMainWindow'], [DATA])
                assert window != 4294967295
                g.window = window
                g.callback_fields.append((window + 116, proc))
                if groups:
                    g.natural_inputs(groups)
        return create
    for confirm in [0, 6, 7, 4294967295]:
        one('ConfirmClose', lambda i, g: [g.window], 'confirm-' + str(confirm), state(year=2001), writes=[(DATA + 128, initial)], setup=actual_window(confirm=confirm))
    for message, wp, lp in [(4660, 0, 0), (177, 0, 0), (1, 0, 56 | 13 << 16), (2, 0, 56 | 13 << 16), (4, 0, 21 | 186 << 16), (16, 105, 0), (2045, 0, 0), (102, 1, 0)]:
        one('WindowProc', lambda i, g: [g.window, message, wp, lp], 'window-proc-' + str(message), writes=[(DATA + 128, initial)], setup=actual_window())
    for message, wp in [(2045, 0), (102, 0)]:
        one('FormatWindowProc', lambda i, g: [g.window, message, wp, 0], 'format-proc-' + str(message), setup=actual_window('native_time_FormatWindowProc'))
    for key, x, y, fmt in [(101, 11, 80, 0), (102, 11, 99, 128), (201, 12, 142, 128), (202, 12, 161, 128)]:
        one('ReleaseChoice', lambda i, g: [g.window, x, y], f'choice-release-{key}', state(hover=key), fmt, writes=[(DATA + 128, initial)], setup=actual_window(groups={'native_time_FormatWindowProc': [[(16, 1, 0)]]}))
    sdk, sdk_raw = build_probe(out)
    sdk_symbols = {n: int(a, 16) for n, a in sdk['symbols'].items()}
    for caller in ['time_probe_App', 'time_probe_Timesetup']:

        def install(caller=caller):
            for i, g in enumerate(guests):
                g.remote.write(41746432, sdk_raw)
                api = lookup[i]['native_time_settings_API']
                validate_and_save_SDK_words(g, lookup[i], i)
                g.remote.write(33557084, word(api))
                g.remote.write(35556196, word(lookup[i]['native_time_settings']))
                g.natural_inputs({'native_time_WindowProc': [[(16, 1, 0)]]})
        try:
            one('settings', [35556196, 305419896] if caller == 'time_probe_App' else [33555236], caller, setup=install, entry=lambda i, g: sdk_symbols[caller])
        finally:
            for g in guests:
                restore_SDK_words(g)
    for short in ['settings', 'RunFormatPicker']:

        def exhausted():
            for i, g in enumerate(guests):
                value, _ = g.run(lookup[i]['native_heap_init'], [HEAP + 256, HEAP + 384])
                assert value == 0
                g.natural_inputs({'native_time_WindowProc': [[(16, 1, 0)]], 'native_time_FormatWindowProc': [[(16, 1, 0)]]})
        one(short, [0] if short == 'settings' else [], 'OOM-main-window-' + short, setup=exhausted)
        if not FILTER or FILTER in 'OOM-main-window-' + short:
            assert records[-1]['return'] == 4294967295

    def control_exhausted():
        for i, g in enumerate(guests):
            value, _ = g.run(lookup[i]['native_heap_init'], [HEAP + 256, HEAP + 576])
            assert value == 0
            g.natural_inputs({'native_time_FormatWindowProc': [[(16, 1, 0)]]})
    one('RunFormatPicker', [], 'OOM-list-control', setup=control_exhausted)
    result = {'result': 'PASS', 'case_count': len(records), 'per_function': dict(counts), 'cases': records, 'scope': 'actual C GUI/heap/ROS/queue/DC; explicit native RTC/render/control/alarm-service boundaries'}
    with gzip.open(out / 'cases.json.gz', 'wt') as f:
        json.dump(records, f)
    (out / 'validation.json').write_text(json.dumps(result, indent=2) + '\n')
    return result
