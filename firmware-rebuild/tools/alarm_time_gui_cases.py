from alarm_time_oracle_common import *
import alarm_time_gui_fixture as F
import alarm_time_gui_runtime as GUI
HEAP = 41091072

HEAP_SIZE = 147456

FRAMEBUFFER = 41697280

FRAMEBUFFER_SIZE = 160 * 240 // 4

class TimeGuiGuest(TimeGuest):

    def cstring(self, address, limit=4096):
        result = bytearray()
        while len(result) < limit:
            b = self.remote.read(address + len(result), min(64, limit - len(result)))
            if 0 in b:
                return bytes(result) + b[:b.index(0)]
            result.extend(b)
        raise AssertionError(('unbounded interface string', hex(address)))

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
        g.run(lookup[i]['native_gui_caption_pool_init'], [])
        GUI.register_external(g, lookup[i], g.handlers, {}, 35852124, GUI.EXTERNAL_LIST)
