import gzip,hashlib,json
from pathlib import Path
from alarm_service_oracle_common import *
import alarm_service_fs_fixture as FS
from alarm_time_gui_cases import TimeGuiGuest,TimeGuest,GUI,F,initialize,HEAP,HEAP_SIZE,FRAMEBUFFER,FRAMEBUFFER_SIZE,state
from alarm_time_native_bridges import actual_native_GDI_C_calls
class AlarmTimeGuest(TimeGuiGuest):

    def __init__(self, *args):
        TimeGuest.__init__(self, *args)
        self.confirm = 6
        self.created = []
        self.callback_fields = []
        self.local_pointers = []
        self.input_groups = {}
        self.widgets = {}
        self.handlers, self.observers = GUI.make_handlers(self, self.lookup)
        self.observers = {}
        self.handlers.update({34169524: self.format, 33715572: self.text, 33728010: self.messagebox, 33754958: self.move, GUI.EXTERNAL_LIST: self.listbox})
        self.negative = self.guards
        self.events = []
        self.last_block_events = []
        self.boundary_handlers = {}
        self.trace_subjects |= {n for n in self.lookup if n.startswith(('native_time_', 'native_alarm_', 'native_rtc_'))}
        self.trace_subjects -= {'native_time_settings_API','native_rtc_read_calendar_words','native_rtc_read_calendar'}
        for pc in self.handlers:
            assert pc not in self.lookup.values()

def exercise(guests, lookup, out, spec):
    out = Path(out)
    out.mkdir(exist_ok=True)
    adapters = []
    values = []
    traces = []
    try:
        for i, g in enumerate(guests):
            adapters.append(AlarmTimeGuest(g, lookup[i], lookup[0], i, spec))
        data = FS.payload(daily=[FS.time(6, 0, attr=129), FS.time(), FS.time()])
        for i, g in enumerate(adapters):
            FS.mount(g, lookup[i], FS.disk_image(data))

            def block(remote, v, g=g):
                start = len(g.events)
                value = FS.CacheGuestAdapter.block(g, v)
                g.last_block_events.extend(g.events[start:])
                return (value, {'physical_block': g.events[-1]})
            g.handlers.update({FS.BLOCK_READ: block, FS.BLOCK_WRITE: block})
        initialize(adapters, lookup)
        with actual_native_GDI_C_calls(adapters, lookup, out):
            for i, g in enumerate(adapters):
                (out / 'active-case.json').write_text(json.dumps({'function': 'native_time_settings', 'guest': i}))
                g.natural_inputs({'native_time_WindowProc': [[(16, 28, 0)]]})
                g.last_block_events = []
                ret, events = g.run(lookup[i]['native_time_settings'], [305419896])
                assert ret == 0
                required = {'native_time_settings', 'native_time_WriteClock', 'native_rtc_SetCurrDateTime', 'native_alarm_GetNewestAlarmInfo', 'native_alarm_OpenSettings', 'native_alarm_ValidateRecord', 'native_rtc_GetCurrDateTime'}
                hit = {row['provider'] for row in g.entry_log}
                assert required <= hit, ('real commit chain absent', required - hit)
                assert not any((row.get('backend', '').startswith(('RTC-', 'unrestored-native-GetNewestAlarmInfo')) for row in events))
                memory = []
                fields = g.callback_fields + g.pixel_fields
                for at, size in [(F.BASE, F.SIZE), (F.G, F.GS), (F.K, F.KS), (HEAP, HEAP_SIZE), (36728824, 40), (16349, 1), (FRAMEBUFFER, FRAMEBUFFER_SIZE)]:
                    data = bytearray(g.remote.read(at, size))
                    for field, provider in fields:
                        if at <= field <= at + size - 4:
                            assert F.u32(g.remote, field) == lookup[i][provider]
                            data[field - at:field - at + 4] = word(lookup[0][provider])
                    for field, pointer in g.local_pointers:
                        if at <= field <= at + size - 4 and F.u32(g.remote, field) == pointer:
                            assert STACK - 4096 <= pointer < STACK
                            data[field - at:field - at + 4] = word(41877504)
                    memory.append(data.hex())
                values.append({'return': ret, 'events': events, 'GUI_memory_exact_named_pointer_identities': memory, 'FS_globals': g.remote.read(FS.GLOBALS, FS.GLOBALS_SIZE).hex(), 'disk': {str(k): hashlib.sha256(v).hexdigest() for k, v in sorted(g.model['disk'].items())}, 'selected_Time8': g.remote.read(16320, 8).hex(), 'actual_block_events': g.last_block_events})
                traces.append({'guest': i, 'actual_entries': g.entry_log, 'required_real_C_chain': sorted(required)})
            if values[1:] != values[:1] * 2:
                (out / 'first-difference.json').write_text(json.dumps({'values': values, 'different_fields': [[k for k in values[0] if values[0][k] != v[k]] for v in values[1:]]}, indent=2))
                raise AssertionError('actual Time/Alarm chain differs')
        row = {'function': 'native_time_settings', 'label': 'normal-natural-Time-commit-real-Alarm-FS-RTC', 'return': 0, 'digest': hashlib.sha256(json.dumps(values[0], sort_keys=True).encode()).hexdigest()}
        result = {'result': 'PASS', 'case_count': 1, 'cases': [row], 'per_function': {'native_time_settings': 1}, 'scope': 'ordinary natural application input uses actual GUI queue/heap/dispatch and actual C RTC/Alarm/FS; only explicit existing renderer/control and physical block boundaries', 'actual_entries': traces}
        (out / 'validation.json').write_text(json.dumps(result, indent=2) + '\n')
        with gzip.open(out / 'cases.json.gz', 'wt') as f:
            json.dump([row], f)
        return result
    finally:
        for g in adapters:
            g.close()
