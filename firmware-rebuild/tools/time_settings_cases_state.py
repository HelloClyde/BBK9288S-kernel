from time_settings_oracle_common import *
def exercise_pure(guests, lookup, out):
    out = Path(out)
    out.mkdir(exist_ok=True)
    records = []
    counts = collections.Counter()

    def one(short, args, label, raw=None, fmt=128, writes=(), regions=((STATE, 36), (16349, 1), (DATA, 256))):
        name = 'native_time_' + short
        values = []
        for i, g in enumerate(guests):
            (out / 'active-case.json').write_text(json.dumps({'function': name, 'label': label, 'guest': i, 'completed': len(records)}))
            g.remote.write(STATE, raw if raw is not None else state())
            g.remote.write(16349, bytes([fmt]))
            g.remote.write(DATA, bytes([165]) * 256)
            for at, data in writes:
                g.remote.write(at, data)
            result, events = g.run(lookup[i][name], args)
            values.append({'return': result, 'events': events, 'memory': [g.remote.read(at, n).hex() for at, n in regions]})
        if values[1:] != values[:1] * 2:
            (out / 'first-difference.json').write_text(json.dumps({'function': name, 'label': label, 'args': args, 'values': values}, indent=2))
            raise AssertionError((name, label))
        records.append({'function': name, 'label': label, 'args': args, 'return': values[0]['return'], 'digest': hashlib.sha256(json.dumps(values[0], sort_keys=True).encode()).hexdigest()})
        counts[name] += 1
        if len(records) % 50 == 0:
            print('time pure PASS', len(records), flush=True)
    for year in [-2147483648, -400, -100, -4, -1, 0, 1, 4, 100, 400, 1600, 1899, 1900, 1901, 1996, 1999, 2000, 2004, 2024, 2049, 2100, 2400, 2147483647]:
        one('IsLeapYear', [year & 4294967295], f'year-{year}')
    for year in [1900, 2000, 2024]:
        for month in [0, 1, 2, 3, 4, 7, 8, 9, 12, 13, -1]:
            one('DaysInMonth', [year, month & 4294967295], f'month-{year}-{month}')
    one('ResetInputState', [], 'reset-exact-fields', state(1901, 12, 31, 23, 59, 59, 10, 11, 4, 3, 1, 0, 1, 1))
    for hour in [-1, 0, 1, 11, 12, 13, 23, 24, 2147483647, -2147483648]:
        for ampm in [-1, 0, 1]:
            one('To24Hour', [DATA, ampm & 4294967295], f'to24-{hour}-{ampm}', writes=[(DATA, words(hour, 305419896))])
        for offset in [0, 2, 4]:
            one('To12Hour', [DATA, DATA + offset], f'to12-{hour}-alias{offset}', writes=[(DATA, words(hour, 305419896))])
    for field in [0, 1, 2, 3, 4, 5, 255]:
        one('SelectedField', [], f'field-{field}', state(field=field))
    for fn in ['SaveInitial', 'SavePaintState']:
        for dest in [DATA, STATE, STATE + 4]:
            one(fn, [dest], f'snapshot-{fn}-{dest:x}', state(2049, 12, 31, 23, 59, 58, 6, 7, 4, 3, 1, 0, 1, 1), fmt=223)
    snapshot = words(2001, 2, 3, 4, 5) + struct.pack('<hH', 1, 42405) + words(20) + struct.pack('<hH', 1, 1)
    for fmt in [0, 1, 63, 64, 127, 128, 255]:
        one('RestoreFormat', [DATA], f'restore-{fmt}', fmt=fmt, writes=[(DATA, snapshot)])
    for i, text in enumerate([b'', b'a', b'ab', b'abc', b'\x81@', b'a\x81@', b'\x81', b'a\x81', b'\x81\x81\x81', b'\xffa\x81bXYZ']):
        one('AsciiParity', [DATA], f'parity-{i}', writes=[(DATA, text + b'\x00')])
    for index in [0, 1, 7, 8, 9, 15, 16, 255, 4294967295]:
        for same in [False, True]:
            one('DigitKeyPosition', [DATA, DATA if same else DATA + 4, index], f'keyposition-{index}-{same}')
    for x, y in [(0, 186), (1, 186), (17, 186), (18, 186), (19, 186), (20, 186), (21, 186), (157, 186), (158, 186), (159, 186), (160, 186), (1, 185), (1, 200), (1, 201), (1, 203), (1, 204), (1, 218), (1, 219), (21, 204), (-1, 186), (-20, 204), (2147483647, 204)]:
        one('HitDigitKey', [x & 4294967295, y & 4294967295, DATA], f'hit-digit-{x}-{y}')
    for x, y in [(49, 13), (50, 13), (51, 13), (81, 13), (82, 13), (91, 13), (105, 13), (107, 13), (115, 13), (129, 13), (130, 13), (51, 12), (51, 27), (51, 28), (51, 35), (65, 35), (66, 35), (75, 35), (89, 35), (90, 35)]:
        one('HitTimeFields', [x, y, 50, 12, 22], f'hit-fields-{x}-{y}')
    for year, month, day, hour, minute, second in [(1901, 1, 1, 0, 0, 0), (2000, 2, 29, 23, 59, 59), (1900, 2, 29, 12, 0, 0), (2049, 12, 31, 24, 60, 60), (2050, 1, 1, 12, 0, 0), (999, 1, 1, 12, 0, 0), (1000, 1, 1, 12, 0, 0), (2000, 0, 0, 0, -1, -1), (2000, 13, 32, 13, 0, 0), (2000, 2, 30, 12, 0, 0), (2000, 12, 0, -1, 0, 0)]:
        for fmt in [0, 128]:
            for editing in [0, 1]:
                raw = state(year, month, day, hour, minute, second, field=0, digits=2, editing=editing)
                one('InputInvalid', [], f'invalid-{year}-{month}-{day}-{hour}-{minute}-{second}-{fmt}-{editing}', raw, fmt)
                one('ClampInput', [], f'clamp-{year}-{month}-{day}-{hour}-{minute}-{second}-{fmt}-{editing}', raw, fmt)
    for field in [0, 1, 2, 3, 4]:
        for digits in [0, 1, 2, 3, 4]:
            one('InputInvalid', [], f'digit-limit-{field}-{digits}', state(field=field, digits=digits))
    for field in [0, 1, 4]:
        for digits in [0, 1, 3]:
            for editing in [0, 1]:
                one('Backspace', [], f'backspace-{field}-{digits}-{editing}', state(2000, 12, 31, 12, 59, 59, field=field, digits=digits, editing=editing))
    for x, y in [(9, 79), (10, 79), (43, 93), (44, 93), (10, 78), (10, 94), (11, 98), (43, 112), (44, 112), (10, 141), (11, 141), (89, 155), (90, 155), (11, 160), (89, 174), (89, 175)]:
        one('HitChoice', [x, y], f'choice-{x}-{y}')
    for old, new, year, month, day, hour, minute, fmt, ampm in [(0, 60, 2000, 1, 1, 23, 30, 128, 0), (60, 0, 2000, 1, 1, 0, 30, 128, 0), (0, 60, 2000, 2, 28, 23, 30, 128, 0), (0, 60, 1900, 2, 28, 23, 30, 128, 0), (0, 60, 2049, 12, 31, 23, 30, 128, 0), (60, 0, 1901, 1, 1, 0, 30, 128, 0), (0, 60, 2000, 1, 1, 11, 30, 0, 0), (60, 0, 2000, 1, 1, 12, 30, 0, 1)]:
        raw = words(year, month, day, hour, minute) + struct.pack('<hH', ampm, 42405)
        one('AdjustTimezone', [old, new, fmt >> 7, DATA + 20, DATA, DATA + 4, DATA + 8, DATA + 12, DATA + 16], f'zone-{old}-{new}-{year}-{month}-{day}-{hour}-{minute}-{fmt}-{ampm}', writes=[(DATA, raw)])
    for field, editing, digits in [(0, 0, 0), (0, 1, 1), (0, 1, 2), (0, 1, 3), (1, 0, 0), (1, 1, 1), (2, 0, 0), (3, 0, 0), (3, 1, 1), (4, 0, 0)]:
        for x, y in [(55, 13), (56, 13), (79, 13), (80, 13), (95, 13), (96, 13), (111, 13), (112, 13), (119, 13), (120, 13), (55, 35), (56, 35), (71, 35), (72, 35), (79, 35), (80, 35), (95, 35), (56, 12), (56, 28), (56, 50)]:
            one('SelectFieldAt', [50, 12, x, y, 22], f'field-boundary-{field}-{editing}-{digits}-{x}-{y}', state(field=field, editing=editing, digits=digits))
    for ptrs in [[DATA] * 5, [DATA, DATA, DATA + 4, DATA + 8, DATA + 12], [DATA, DATA + 4, DATA + 4, DATA + 8, DATA + 12], [DATA, DATA + 4, DATA + 8, DATA + 8, DATA + 12], [DATA, DATA + 4, DATA + 8, DATA + 12, DATA + 12]]:
        for ampm in [DATA + 20, DATA + 12]:
            one('AdjustTimezone', [60, 0, 1, ampm, *ptrs], 'timezone-output-alias-' + str(ptrs) + '-' + str(ampm), writes=[(DATA, words(2000, 1, 1, 0, 30, 1))])
    result = {'result': 'PASS', 'case_count': len(records), 'per_function': dict(counts), 'cases': records, 'scope': 'direct pure state/calendar/input; not GUI/natural app yet'}
    with gzip.open(out / 'cases.json.gz', 'wt') as f:
        json.dump(records, f)
    (out / 'validation.json').write_text(json.dumps(result, indent=2) + '\n')
    return result
