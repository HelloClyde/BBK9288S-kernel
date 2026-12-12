"""Portable settings/slider scenarios; caller owns loaded stopped guests.

Scenario records and direct driver calls are counted separately. Existing C
providers are negative guarded. Font/GAL/final raster/format/audio/hardware
and external list/edit controls are explicit interfaces, not restored pixels.
"""
from pathlib import Path
import collections,hashlib,json,random,struct
from settings_gui_runtime import *
import settings_gui_fs_fixture as FS
from fs_stream_oracle_common import actual_RTC_bridges,REQUIRED_GUEST_QEMU_ARGS
BASE=0x27a0000;OBJECT=BASE;OUTPUT=BASE+256;RECORD=BASE+512;GLOBALS=0x22f8554;MASK=0xffffffff
def word(v):return struct.pack('<I',v&MASK)

VOID_CONTRACTS=('native_settings_SliderPaint', 'native_settings_SliderKey', 'native_settings_SliderDown', 'native_settings_SliderMove', 'native_settings_SliderUp', 'native_settings_UnregisterSlider', 'native_settings_SliderEnable', 'native_settings_SliderDisable', 'native_settings_SliderDispose', 'native_settings_SliderGetRange', 'native_settings_SliderSetRangeMin', 'native_settings_SliderSetRangeMax', 'native_settings_SliderSetRange', 'native_settings_SliderGetSelection', 'native_settings_SliderSetSelection', 'native_settings_SliderGetChannelRect', 'native_settings_SliderGetThumbRect', 'native_settings_SliderSetPos', 'native_settings_SliderSetTicFreq', 'native_settings_SliderClearSelection', 'native_settings_SliderVerifyPos', 'native_settings_SliderClearTics', 'native_settings_DrawOptionBitmap', 'native_settings_BuildMain', 'native_settings_BuildOptions', 'native_launcher_select_entry')

# This setup result is intentionally absent from historical scenario records.
# It is an unsigned 0/1 API, not an SDK void contract.
IGNORED_SETUP_RETURN_CONTRACTS=('native_gui_caption_pool_init',)

FAMILY_FUNCTIONS=('native_settings_SliderPaint', 'native_settings_SliderKey', 'native_settings_SliderDown', 'native_settings_SliderMove', 'native_settings_SliderUp', 'native_settings_SliderProc', 'native_settings_RegisterSlider', 'native_settings_UnregisterSlider', 'native_settings_CreateSlider', 'native_settings_SliderEnable', 'native_settings_SliderDisable', 'native_settings_SliderDispose', 'native_settings_SliderGetLineSize', 'native_settings_SliderSetLineSize', 'native_settings_SliderGetPageSize', 'native_settings_SliderSetPageSize', 'native_settings_SliderGetRangeMax', 'native_settings_SliderGetRangeMin', 'native_settings_SliderGetRange', 'native_settings_SliderSetRangeMin', 'native_settings_SliderSetRangeMax', 'native_settings_SliderSetRange', 'native_settings_SliderGetSelection', 'native_settings_SliderSetSelection', 'native_settings_SliderGetChannelRect', 'native_settings_SliderGetThumbRect', 'native_settings_SliderGetPos', 'native_settings_SliderSetPos', 'native_settings_SliderGetNumTics', 'native_settings_SliderGetTicArray', 'native_settings_SliderGetTic', 'native_settings_SliderGetTicPos', 'native_settings_SliderSetTic', 'native_settings_SliderSetTicFreq', 'native_settings_SliderGetBuddy', 'native_settings_SliderSetBuddy', 'native_settings_SliderClearSelection', 'native_settings_SliderVerifyPos', 'native_settings_SliderClearTics', 'native_settings_IndexPoint', 'native_settings_PointIndex', 'native_settings_DrawOptionBitmap', 'native_settings_OptionInit', 'native_settings_MainProc', 'native_settings_BuildMain', 'native_settings_RunMain', 'native_settings_OptionsProc', 'native_settings_BuildOptions', 'native_settings_RunOptions', 'native_settings_EnsureFile', 'native_settings_ReadRecord', 'native_settings_ValidateRecord', 'native_settings_WriteDefaultRecord', 'native_settings_LoadSettings', 'native_settings_WriteRecord', 'native_settings_SetPrimaryEnabled', 'native_settings_GetPrimaryEnabled', 'native_settings_SetSecondaryEnabled', 'native_settings_GetSecondaryEnabled', 'native_settings_SetBacklight', 'native_settings_GetBacklight', 'native_settings_SetBrightness', 'native_settings_ScaleBrightness', 'native_settings_GetBrightness', 'native_settings_SetPrimaryVolume', 'native_settings_GetPrimaryVolume', 'native_settings_SetSecondaryVolume', 'native_settings_SecondaryVolumePercent', 'native_settings_SetKeyTone', 'native_settings_GetKeyTone', 'native_settings_SetBrowse', 'native_settings_GetBrowse', 'native_settings_SetAutoPower', 'native_settings_GetAutoPower', 'native_settings_SetAutoBacklight', 'native_settings_GetAutoBacklight', 'native_settings_SetHandwrite', 'native_settings_GetHandwrite', 'native_settings_SetLanguage', 'native_settings_GetLanguage')

spec={"imports":{'native_launcher_backend_trace': '0x205ea14', 'native_launcher_backend_device_mode': '0x200507c'}}

FAMILY_ROWS=[{'name': 'native_settings_SliderPaint', 'return': 'void'}, {'name': 'native_settings_SliderKey', 'return': 'void'}, {'name': 'native_settings_SliderDown', 'return': 'void'}, {'name': 'native_settings_SliderMove', 'return': 'void'}, {'name': 'native_settings_SliderUp', 'return': 'void'}, {'name': 'native_settings_SliderProc', 'return': 'unsigned'}, {'name': 'native_settings_RegisterSlider', 'return': 'unsigned'}, {'name': 'native_settings_UnregisterSlider', 'return': 'void'}, {'name': 'native_settings_CreateSlider', 'return': 'unsigned'}, {'name': 'native_settings_SliderEnable', 'return': 'void'}, {'name': 'native_settings_SliderDisable', 'return': 'void'}, {'name': 'native_settings_SliderDispose', 'return': 'void'}, {'name': 'native_settings_SliderGetLineSize', 'return': 'int'}, {'name': 'native_settings_SliderSetLineSize', 'return': 'int'}, {'name': 'native_settings_SliderGetPageSize', 'return': 'int'}, {'name': 'native_settings_SliderSetPageSize', 'return': 'int'}, {'name': 'native_settings_SliderGetRangeMax', 'return': 'int'}, {'name': 'native_settings_SliderGetRangeMin', 'return': 'int'}, {'name': 'native_settings_SliderGetRange', 'return': 'void'}, {'name': 'native_settings_SliderSetRangeMin', 'return': 'void'}, {'name': 'native_settings_SliderSetRangeMax', 'return': 'void'}, {'name': 'native_settings_SliderSetRange', 'return': 'void'}, {'name': 'native_settings_SliderGetSelection', 'return': 'void'}, {'name': 'native_settings_SliderSetSelection', 'return': 'void'}, {'name': 'native_settings_SliderGetChannelRect', 'return': 'void'}, {'name': 'native_settings_SliderGetThumbRect', 'return': 'void'}, {'name': 'native_settings_SliderGetPos', 'return': 'int'}, {'name': 'native_settings_SliderSetPos', 'return': 'void'}, {'name': 'native_settings_SliderGetNumTics', 'return': 'unsigned'}, {'name': 'native_settings_SliderGetTicArray', 'return': 'unsigned'}, {'name': 'native_settings_SliderGetTic', 'return': 'int'}, {'name': 'native_settings_SliderGetTicPos', 'return': 'int'}, {'name': 'native_settings_SliderSetTic', 'return': 'unsigned'}, {'name': 'native_settings_SliderSetTicFreq', 'return': 'void'}, {'name': 'native_settings_SliderGetBuddy', 'return': 'int'}, {'name': 'native_settings_SliderSetBuddy', 'return': 'int'}, {'name': 'native_settings_SliderClearSelection', 'return': 'void'}, {'name': 'native_settings_SliderVerifyPos', 'return': 'void'}, {'name': 'native_settings_SliderClearTics', 'return': 'void'}, {'name': 'native_settings_IndexPoint', 'return': 'unsigned'}, {'name': 'native_settings_PointIndex', 'return': 'int'}, {'name': 'native_settings_DrawOptionBitmap', 'return': 'void'}, {'name': 'native_settings_OptionInit', 'return': 'unsigned'}, {'name': 'native_settings_MainProc', 'return': 'unsigned'}, {'name': 'native_settings_BuildMain', 'return': 'void'}, {'name': 'native_settings_RunMain', 'return': 'int'}, {'name': 'native_settings_OptionsProc', 'return': 'unsigned'}, {'name': 'native_settings_BuildOptions', 'return': 'void'}, {'name': 'native_settings_RunOptions', 'return': 'unsigned'}, {'name': 'native_settings_EnsureFile', 'return': 'unsigned'}, {'name': 'native_settings_ReadRecord', 'return': 'unsigned'}, {'name': 'native_settings_ValidateRecord', 'return': 'unsigned'}, {'name': 'native_settings_WriteDefaultRecord', 'return': 'unsigned'}, {'name': 'native_settings_LoadSettings', 'return': 'unsigned'}, {'name': 'native_settings_WriteRecord', 'return': 'unsigned'}, {'name': 'native_settings_SetPrimaryEnabled', 'return': 'unsigned'}, {'name': 'native_settings_GetPrimaryEnabled', 'return': 'unsigned'}, {'name': 'native_settings_SetSecondaryEnabled', 'return': 'unsigned'}, {'name': 'native_settings_GetSecondaryEnabled', 'return': 'unsigned'}, {'name': 'native_settings_SetBacklight', 'return': 'unsigned'}, {'name': 'native_settings_GetBacklight', 'return': 'unsigned char'}, {'name': 'native_settings_SetBrightness', 'return': 'unsigned'}, {'name': 'native_settings_ScaleBrightness', 'return': 'unsigned'}, {'name': 'native_settings_GetBrightness', 'return': 'unsigned char'}, {'name': 'native_settings_SetPrimaryVolume', 'return': 'unsigned'}, {'name': 'native_settings_GetPrimaryVolume', 'return': 'unsigned char'}, {'name': 'native_settings_SetSecondaryVolume', 'return': 'unsigned'}, {'name': 'native_settings_SecondaryVolumePercent', 'return': 'unsigned char'}, {'name': 'native_settings_SetKeyTone', 'return': 'unsigned'}, {'name': 'native_settings_GetKeyTone', 'return': 'unsigned'}, {'name': 'native_settings_SetBrowse', 'return': 'unsigned'}, {'name': 'native_settings_GetBrowse', 'return': 'unsigned char'}, {'name': 'native_settings_SetAutoPower', 'return': 'unsigned'}, {'name': 'native_settings_GetAutoPower', 'return': 'unsigned char'}, {'name': 'native_settings_SetAutoBacklight', 'return': 'unsigned'}, {'name': 'native_settings_GetAutoBacklight', 'return': 'unsigned char'}, {'name': 'native_settings_SetHandwrite', 'return': 'unsigned'}, {'name': 'native_settings_GetHandwrite', 'return': 'unsigned char'}, {'name': 'native_settings_SetLanguage', 'return': 'unsigned'}, {'name': 'native_settings_GetLanguage', 'return': 'unsigned char'}]

def raw_support(guests, lookup, out):
    rows = FAMILY_ROWS
    defined = {n for mapping in lookup for n in mapping}
    counts = collections.Counter()
    records = []
    rng = random.Random(9288740)
    for i, g in enumerate(guests):
        g.void_entries = {lookup[i][n] for n in VOID_CONTRACTS}

    def case(n, args, fix=(), label=''):
        name = 'native_settings_' + n
        raw = bytes((rng.getrandbits(8) for _ in range(1024)))
        state = bytes((rng.getrandbits(8) for _ in range(64)))
        # A restored audio setter owns a real software queue. Give it the
        # normal empty producer state instead of replacing it as hardware.
        audio_actual='native_audio_DriverSetVolume' in lookup[0]
        initial = [(BASE, raw), (GLOBALS, state), (36668989, b'\x08:'), (BASE + 768, bytes(32))] + ([(0x2319a34,bytes(0xa4))]if audio_actual else[]) + list(fix)
        results = []
        for i, g in enumerate(guests):
            r = g.remote
            for a, b in initial:
                r.write(a, b)

            def hardware(remote, regs):
                return (0, {'backend': 'secondary-volume-hardware', 'R6': regs[6]})
            hardware_at = 34123264
            handlers={}
            if not audio_actual:
                assert hardware_at not in set(lookup[i].values()), 'cannotfixture actualC provider'
                handlers[hardware_at]=hardware
            value, events = g.run(lookup[i][name], [x & MASK for x in args], handlers=handlers)
            regions=[(BASE,1024),(GLOBALS,64),(36668989,2)]+([(0x2319a34,0xa4)]if audio_actual else[])
            results.append({'return': value, 'events': events, 'memory': [r.read(a, size).hex() for a, size in regions]})
        if any((v != results[0] for v in results[1:])):
            (out / 'first-difference.json').write_text(json.dumps({'name': name, 'label': label, 'args': args, 'initial': [(hex(a), b.hex()) for a, b in initial], 'results': results}, indent=2) + '\n')
            raise AssertionError((name, label, 'see first-difference.json'))
        counts[name] += 1
        records.append({'name': name, 'label': label, 'sha256': hashlib.sha256(json.dumps(results[0], sort_keys=True).encode()).hexdigest()})
        if len(records) % 100 == 0:
            print('settings support passed', len(records), flush=True)
    defaults = guests[0].remote.read(35719580, 28)
    case('ValidateRecord', [RECORD], [(RECORD, defaults)], 'factory-default')
    for off in [0, 1, 2, 4, 8, 12, 16, 17, 20, 21, 22, 23, 24]:
        for v in [0, 1, 2, 19, 20, 21, 29, 30, 31, 59, 60, 61, 99, 100, 101, 127, 128, 255]:
            b = bytearray(defaults)
            if off in [4, 8, 12]:
                struct.pack_into('<I', b, off, v)
            else:
                b[off] = v
            case('ValidateRecord', [RECORD], [(RECORD, b)], f'field-{off}-{v}')
    for columns in [0, 1, 2, 3, 2147483647, 4294967295]:
        for index in [0, 1, 2, 3, 5, 6, 10, 127, 128, 254, 255, 256, 4294967295]:
            case('IndexPoint', [OUTPUT, index, 28, 64, 49, 80, 82, 80, columns], label=f'index-{index}-columns-{columns}')
    for x0, y0, xs, ys, xc, yc, cols, rows, maximum in [(28, 64, 49, 80, 82, 80, 2, 1, 1), (10, 120, 140, 40, 140, 120, 1, 2, 1), (0, 0, 10, 20, 10, 20, 2, 3, 5), (0, 0, 0, 0, 0, 0, 1, 1, 0), (2147483647, 2147483648, 4294967295, 0, 2147483649, 2, 2, 2, 3)]:
        for x in [0, x0, x0 + 1, xs - 1, xs, xc - 1, xc, xc + 1, 2147483647, 2147483648, 4294967295]:
            for y in [y0, y0 + 1, ys - 1, ys, yc - 1, yc, yc + 1, 4294967295]:
                args = [x, y, x0, y0, xs, ys, xc, yc, cols, rows, maximum]
                case('PointIndex', args, label='point-' + ','.join(map(str, args)))
    for minimum, maximum in [(0, 255), (8, 58), (200, 20)]:
        for value in range(256):
            case('ScaleBrightness', [value], [(36668989, bytes([minimum, maximum]))], f'scale-{minimum}-{maximum}-{value}')
    for n in ['Backlight', 'Brightness', 'PrimaryVolume', 'SecondaryVolume', 'KeyTone', 'Browse', 'AutoPower', 'AutoBacklight', 'Handwrite', 'Language']:
        for value in [0, 1, 2, 19, 20, 29, 30, 59, 60, 99, 100, 127, 128, 255, 256, 4294967295]:
            case('Set' + n, [value, 0], label=f'set-{n}-{value}-nosave')
    for n in ['Backlight', 'Brightness', 'PrimaryVolume', 'KeyTone', 'Browse', 'AutoPower', 'AutoBacklight', 'Handwrite', 'Language', 'SecondaryVolumePercent']:
        name = n if n == 'SecondaryVolumePercent' else 'Get' + n
        for value in [0, 1, 127, 128, 255]:
            case(name, [], [(GLOBALS, bytes([value]) * 64)], f'get-{n}-{value}')
    for n in ['SliderGetLineSize', 'SliderGetPageSize', 'SliderGetRangeMax', 'SliderGetRangeMin', 'SliderGetPos', 'SliderGetNumTics', 'SliderGetTicArray', 'SliderGetTic', 'SliderGetTicPos', 'SliderSetTic', 'SliderSetTicFreq', 'SliderGetBuddy', 'SliderSetBuddy', 'SliderEnable', 'SliderDisable', 'SliderVerifyPos']:
        case(n, [OBJECT], label='direct-object-' + n)
    for n in ['SliderSetLineSize', 'SliderSetPageSize', 'SliderSetSelection', 'SliderGetRange', 'SliderGetSelection', 'SliderGetChannelRect', 'SliderGetThumbRect', 'SliderClearSelection', 'SliderClearTics']:
        for alias in [False, True]:
            args = [OBJECT, OBJECT + 56 if alias else OUTPUT, OBJECT + 60 if alias else OUTPUT + 4]
            if n in ['SliderClearSelection', 'SliderClearTics']:
                args = [OBJECT, 0]
            case(n, args, [(OBJECT + 0, word(BASE + 768))], f'{n}-alias-{alias}')
    for n,offset in [('SliderGetRange',40),('SliderGetSelection',60),('SliderGetChannelRect',76),('SliderGetThumbRect',92)]:
        args=[OBJECT,OBJECT+offset,OUTPUT] if n in ['SliderGetRange','SliderGetSelection'] else [OBJECT,OBJECT+offset]
        case(n,args,label='forward-alias-clobbers-later-read-'+n)
    for n in ['SliderSetRangeMin', 'SliderSetRangeMax', 'SliderSetRange', 'SliderSetPos']:
        for value in [0, 1, 10, 50, 99, 100, 101, 4294967295, 2147483648]:
            state = [0] * 27
            state[0] = BASE + 768
            state[7] = 50
            state[8] = 1
            state[9] = 20
            state[10] = 100
            state[11] = 0
            state[12] = 100
            state[13] = 90
            state[22] = 4
            state[24] = 11
            if n == 'SliderSetRange':
                args = [OBJECT, value, 100, 0]
            elif n == 'SliderSetPos':
                args = [OBJECT, value]
            else:
                args = [OBJECT, value, 0]
            case(n, args, [(OBJECT, struct.pack('<27I', *state))], f'{n}-{value}')
    return {'result': 'SETTINGS_SUPPORT_THREEWAY_PASS', 'case_count': len(records), 'per_function': dict(counts), 'cases': records, 'hardware_only_fixture': None if 'native_audio_DriverSetVolume'in lookup[0]else '208AE00 secondary-volume legacy boundary; not a whole-C proof','actual_software_volume_queue': 'native_audio_DriverSetVolume'in lookup[0]}

def raw_gui(guests, lookup, out, *, smoke=False, options=None, from_option=None):
    
    counts = collections.Counter()
    records = []
    for i, g in enumerate(guests):
        g.void_entries = {lookup[i][n] for n in VOID_CONTRACTS}

    def sequence(index, messages=(), label='', confirm=6):
        if options is not None and index not in options:
            return
        if from_option is not None and index < from_option:
            return
        initialize(guests, lookup)
        results = []
        for i, g in enumerate(guests):
            r = g.remote
            handlers, observers = make_handlers(g, lookup[i], confirm=confirm)
            calls = []

            def invoke(name, args):
                result, events = run_actual(g, lookup[i][name], args, handlers, observers)
                calls.append({'function': name, 'return': result, 'events': events})
                return result
            invoke('native_gui_caption_pool_init', [])
            r.write(STACK - 4096, bytes(4096))
            invoke('native_settings_RegisterSlider', [])
            if index == 10:
                calls.append({'function': 'external-edit-register-via-actual-C', 'return': 1, 'events': register_external(g, lookup[i], handlers, observers, 35748260, EXTERNAL_EDIT)})
            r.write(SELECT, F.w(index))
            invoke('native_settings_BuildOptions', [F.CREATE, F.PARENT, SELECT])
            window = invoke('native_gui_CreateMainWindow', [F.CREATE])
            assert window not in [0, 4294967295], (label, i, 'create failed')
            windows = [(window, 'native_settings_OptionsProc')]
            objects = []
            if index in [0, 1, 3, 4, 5, 6, 8]:
                objects.append(F.u32(r, 37286220))
            if index == 4:
                objects.append(F.u32(r, 37286224))
            history = callback_fields(r, lookup[i], windows, objects, [(F.CREATE, 'native_settings_OptionsProc')])
            closed = False
            snapshots = [snapshot(g, lookup[i], lookup[0], windows=windows, objects=objects, parameters=[(F.CREATE, 'native_settings_OptionsProc')])]
            for operation in messages:
                target = window
                if len(operation) == 4:
                    destination, message, wp, lp = operation
                    target = F.u32(r, objects[0 if destination == 'slider0' else 1])
                else:
                    message, wp, lp = operation
                invoke('native_gui_SendMessage', [target, message, wp, lp])
                if any((e.get('observe') == 'PostQuitMessage' and e['window'] == window for e in calls[-1]['events'])):
                    closed = True
                snapshots.append(snapshot(g, lookup[i], lookup[0], windows=windows, objects=() if closed else objects, parameters=[(F.CREATE, 'native_settings_OptionsProc')], historical_fields=history))
            results.append({'calls': calls, 'states': snapshots, 'window': window})
        if any((v != results[0] for v in results[1:])):
            (out / 'first-difference.json').write_text(json.dumps({'index': index, 'label': label, 'messages': messages, 'results': results}, indent=2) + '\n')
            raise AssertionError((label, index, 'GUI difference'))
        counts[index] += 1
        records.append({'index': index, 'label': label, 'messages': messages, 'driver_calls': dict(collections.Counter(('native_gui_RegisterWindowClass' if c['function']=='external-edit-register-via-actual-C' else c['function']) for c in results[0]['calls'])), 'sha256': hashlib.sha256(json.dumps(results[0], sort_keys=True).encode()).hexdigest()})
        (out / 'progress-records.json').write_text(json.dumps(records, indent=2) + '\n')
        print('settings GUI sequence PASS', len(records), index, label, flush=True)
    sequence(0, label='create-backlight-real-heap-class-DC-region-callbacks')
    if smoke:
        return {'result': 'SMOKE_PASS', 'cases': records}
    for index in [0, 1, 3, 4, 5, 6, 7, 8, 9, 10]:
        sequence(index, [(177, 0, 0)], label='create-paint')
        sequence(index, [(18, 1, 0)], label='release-without-press')
        for key in [0, 103, 105, 106, 108, 4294967295]:
            sequence(index, [(16, key, 0), (18, key, 0)], label='key-pair-' + hex(key))
        sequence(index, [(16, 1, 0), (18, 1, 0)], label='escape-real-close')
        sequence(index, [(16, 28, 0), (18, 28, 0)], label='enter-real-close')
        if index in [0, 1, 3, 4, 5, 6, 8]:
            sequence(index, [('slider0', 16, 106, 0), ('slider0', 16, 105, 0), (177, 0, 0)], label='actual-slider-key-notification-preview')
            sequence(index, [('slider0', 16, 106, 0), (102, 0, 0)], label='changed-close-confirm-yes', confirm=6)
            sequence(index, [('slider0', 16, 106, 0), (102, 0, 0)], label='changed-close-confirm-no', confirm=7)
        for point in [(0, 0), (30, 65), (83, 65), (150, 200)]:
            lp = point[0] | point[1] << 16
            sequence(index, [(1, 0, lp), (2, 0, lp)], label='mouse-pair-' + str(point))
    return {'result': 'SETTINGS_GUI_MESSAGES_PASS', 'cases': records, 'per_option': dict(counts), 'physical_device': False}

def raw_constructor(guests, lookup, out):
    
    records = []
    for i, g in enumerate(guests):
        g.void_entries = {lookup[i][n] for n in VOID_CONTRACTS}

    def case(style=0, background=0, thumb=0, rectangle=(10, 40, 140, 80), heap_bytes=None):
        initialize(guests, lookup)
        values = []
        for i, g in enumerate(guests):
            r = g.remote
            handlers, observers = make_handlers(g, lookup[i])
            calls = []

            def call(n, a):
                value, events = run_actual(g, lookup[i][n], a, handlers, observers)
                calls.append({'function': n, 'return': value, 'events': events})
                return value
            call('native_gui_caption_pool_init', [])
            r.write(STACK - 4096, bytes(4096))
            call('native_settings_RegisterSlider', [])
            r.write(F.RECT, F.rect(rectangle))
            r.write(F.RECT2, F.rect((3, 4, 13, 18)))
            if heap_bytes is not None:
                call('native_heap_init', [F.BASE + 57344, F.BASE + 57344 + heap_bytes])
            a = call('native_settings_CreateSlider', [style, F.RECT, background, thumb, F.BITMAP, F.BITMAP + 16, F.PARENT, 117])
            history = callback_fields(r, lookup[i])
            window = 0
            if a:
                window = F.u32(r, a)
                for j, short in enumerate(METHODS):
                    name = 'native_settings_' + short
                    assert F.u32(r, a + 108 + j * 4) == lookup[i][name]
                    history.append((a + 108 + j * 4, name))
                if window not in [0, 4294967295]:
                    history.extend(callback_fields(r, lookup[i], windows=[(window, 'native_settings_SliderProc')]))
                    call('native_gui_SendMessage', [window, 177, 0, 0])
                    call('native_gui_SendMessage', [window, 16, 106, 0])
                    call('native_gui_SendMessage', [window, 1, 0, 45 << 16 | 15])
                    call('native_gui_SendMessage', [window, 4, 0, 45 << 16 | 25])
                    call('native_gui_SendMessage', [window, 2, 0, 45 << 16 | 25])
            state = snapshot(g, lookup[i], lookup[0], historical_fields=history)
            if a:
                call('native_settings_SliderDispose', [a])
            call('native_settings_UnregisterSlider', [])
            values.append({'return': a, 'window': window, 'calls': calls, 'before_dispose': state, 'after_dispose': snapshot(g, lookup[i], lookup[0], historical_fields=history)})
        if values[1:] != [values[0]] * 2:
            (out / 'first-difference.json').write_text(json.dumps({'style': style, 'background': background, 'thumb': thumb, 'rectangle': rectangle, 'heap_bytes': heap_bytes, 'values': values}, indent=2) + '\n')
            raise AssertionError('SDK constructor difference')
        records.append({'style': style, 'background': background, 'thumb': thumb, 'rectangle': rectangle, 'heap_bytes': heap_bytes, 'driver_calls': dict(collections.Counter(c['function'] for c in values[0]['calls'])), 'return': values[0]['return'], 'window': values[0]['window'], 'digest': hashlib.sha256(json.dumps(values[0], sort_keys=True).encode()).hexdigest()})
        print('SDK creator real class/heap PASS', len(records), flush=True)
    for style in [0, 4194304, 67108864, 4294967295]:
        for background in [0, F.BITMAP]:
            for thumb in [0, F.RECT2]:
                case(style, background, thumb)
    for rectangle in [(10, 40, 10, 40), (140, 80, 10, 40)]:
        case(rectangle=rectangle)
    case(heap_bytes=128)
    case(heap_bytes=320)
    return {'result': 'SDK_CREATOR_8ARG_AND_LIFECYCLE_PASS', 'cases': records, 'strict_register_tail': 'factory additional word0; unused mask initialized0 inC', 'physical_device': False}

def raw_modal(guests, lookup, out):
    
    records = []
    for i, g in enumerate(guests):
        g.void_entries = {lookup[i][n] for n in VOID_CONTRACTS}

    def sequence(kind, index=0, reply=6, change=False):
        initialize(guests, lookup)
        values = []
        for i, g in enumerate(guests):
            r = g.remote
            handlers, observers = make_handlers(g, lookup[i], confirm=reply)
            handlers.update(FS.mount(g, r.read(36668756, 28)))
            history = []
            loops = []
            steps = []

            def call(n, a, **kw):
                result, events = run_actual(g, lookup[i][n], a, handlers, observers, **kw)
                steps.append({'function': n, 'return': result, 'events': events})
                return result
            call('native_gui_caption_pool_init', [])
            r.write(STACK - 4096, bytes(4096))
            call('native_settings_RegisterSlider', [])
            register_external(g, lookup[i], handlers, observers, 35748024, EXTERNAL_LIST)
            register_external(g, lookup[i], handlers, observers, 35748260, EXTERNAL_EDIT)

            def get_message(remote, v):
                window = v[7]
                proc = F.u32(r, window + 116)
                is_main = proc == lookup[i]['native_settings_MainProc']
                assert is_main or proc == lookup[i]['native_settings_OptionsProc']
                history.append((window + 116, 'native_settings_MainProc' if is_main else 'native_settings_OptionsProc'))
                obj = []
                if not is_main and index in [0, 1, 3, 4, 5, 6, 8]:
                    obj = [F.u32(r, 37286220)] + ([F.u32(r, 37286224)] if index == 4 else [])
                    history.extend(callback_fields(r, lookup[i], objects=obj))
                saved = list(v)
                nested = []

                def send(message, wp=0, lp=0, target=window):
                    result, events = run_actual(g, lookup[i]['native_gui_SendMessage'], [target, message, wp, lp], handlers, observers, stack=v[18] - 8192, stop=STOP + 32)
                    nested.append({'message': message, 'return': result, 'events': events})
                if is_main and kind in ['main-option', 'main-screen-action']:
                    send(61854, index, 0, F.u32(r, 36668788))
                    send(288, 7 << 16, 0)
                if not is_main and change and obj:
                    send(16, 106, 0, F.u32(r, obj[0]))
                send(102)
                r.setregs(saved)
                loops.append({'main': is_main, 'window': window, 'nested': nested})
                return {'observe': 'actual-GetMessage-after-input', 'main': is_main, 'window': window}
            observers[lookup[i]['native_gui_GetMessage']] = get_message
            r.write(SELECT, F.w(index))
            r.write(37226312, F.w(0))
            r.write(37226412, F.w(0))
            r.write(37226308, F.w(0))
            if kind == 'option':
                result = call('native_settings_RunOptions', [F.PARENT, SELECT])
            elif kind in ['main', 'main-option', 'main-screen-action']:
                result = call('native_settings_RunMain', [F.PARENT])
            elif kind == 'home':
                original = r.read(35555160, 344)
                r.write(35555164, F.w(lookup[i]['native_settings_RunMain']))
                assert r.read(35555160, 4) + r.read(35555168, 336) == original[:4] + original[8:]
                r.write(37226704, F.w(35555160))
                call('native_launcher_select_entry', [9 << 16, 0])
                assert r.read(36334640, 344) == r.read(35555160, 344)
                for n, count in [('native_launcher_backend_trace', 1), ('native_launcher_backend_device_mode', 1)]:
                    pc = int(spec['imports'][n], 16)
                    if n=='native_launcher_backend_device_mode'and 'native_resource_SetStandbyEnabled'in lookup[0]:
                        assert lookup[0]['native_resource_SetStandbyEnabled']==pc
                        assert not i or lookup[i]['native_resource_SetStandbyEnabled']!=pc
                        continue  # actual stock/C standby body executes; no result fixture
                    assert pc not in set(lookup[i].values())

                    def backend(remote, v, n=n, count=count):
                        return (0, {'backend': n, 'args': v[6:6 + count]})
                    handlers[pc] = backend
                r.write(37226088, F.w(F.PARENT))
                r.write(37226092, F.w(F.PARENT))
                r.write(36334620, F.w(0))
                r.write(36324004, F.w(0))
                r.write(37226408, F.w(0))
                result = call('native_home_proc', [F.PARENT, 2038, 0, 0])
            else:
                raise AssertionError(kind)
            assert result == 0, (kind, index, hex(result or 0))
            assert loops, ('modal loop never executed', kind, index)
            if kind == 'option' or kind == 'main-option':
                assert g.fs_model.model['counters']['write'] > 0, ('no actual FS write', kind, index)
                assert call('native_settings_ReadRecord', [FS.BASE + 12288]) == 1
                assert r.read(FS.BASE + 12288, 28) == r.read(36668756, 28), ('actual readback differs', kind, index)
            state = snapshot(g, lookup[i], lookup[0], historical_fields=history)
            fs = FS.snapshot(g)
            if kind == 'option' or kind == 'main-option':
                assert fs['record_on_disk'] == r.read(36668756, 28).hex(), ('record was not persisted', kind, index)
            values.append({'return': result, 'steps': steps, 'loops': loops, 'memory': state, 'FS': fs})
        if values[1:] != [values[0]] * 2:
            (out / 'first-difference.json').write_text(json.dumps({'kind': kind, 'index': index, 'reply': reply, 'change': change, 'values': values}, indent=2) + '\n')
            raise AssertionError((kind, index, 'closure difference'))
        records.append({'kind': kind, 'index': index, 'reply': reply, 'change': change, 'digest': hashlib.sha256(json.dumps(values[0], sort_keys=True).encode()).hexdigest(), 'driver_calls': dict(collections.Counter([c['function'] for c in values[0]['steps']]+['native_gui_RegisterWindowClass']*2+['native_gui_SendMessage']*sum(len(loop['nested']) for loop in values[0]['loops']))), 'loops': len(values[0]['loops']), 'record_on_disk': values[0]['FS']['record_on_disk']})
        (out / 'progress-records.json').write_text(json.dumps(records, indent=2) + '\n')
        print('settings modal/FS PASS', len(records), kind, index, reply, change, flush=True)
    sequence('main')
    sequence('home')
    sequence('main-screen-action', 2)
    for index in [0, 1, 3, 4, 5, 6, 7, 8, 9, 10]:
        sequence('option', index)
        if index in [0, 1, 3, 4, 5, 6, 8]:
            sequence('option', index, change=True)
            sequence('option', index, reply=7, change=True)
    for index in [0, 4, 7, 10]:
        sequence('main-option', index, change=index == 4)
    return {'result': 'MODAL_HOME_APPENTRY_AND_REAL_FS_PASS', 'cases': records, 'AppEntry_fixture': 'only021E875C typed PFUN field; component test, not whole-image compiled relocation', 'GetMessage': 'actual provider after injected real SendMessage close; no result/PC substitution', 'physical_device': False}

