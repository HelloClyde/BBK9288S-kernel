# SPDX-License-Identifier: Apache-2.0
"""Check the built-in Tools launches and synchronous C33 stack prefixes.

The only permitted indirect targets in this report are the selected Tools
rows and their known main windows. This is a conditional path calculation,
not a worst-case bound on the task, all applications, or nested callbacks.
"""

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import struct

import audit_c_stack
import native_flow
from audit_c_stack import own_frame
from fixed_c_data_symbols import ELF32
from knl_format import load, validate_knl
from native_flow import Image

BASE = 0x02000000
LAUNCH = 'native_launcher_'
PROGRAMS = LAUNCH + 'programs'
PENDING = LAUNCH + 'pending_app'
SOURCE = LAUNCH + 'image_source'
HOME = 'native_home_proc'
LOOP = 'native_gui_boot_LauncherLoop'
BUILD = LAUNCH + 'main_create'
VISIBILITY = LAUNCH + 'visibility'
QUEUE = LAUNCH + 'enqueue'
CHOOSE = LAUNCH + 'select_entry'
DISPATCH = 'native_gui_DispatchMessage'
CREATE = 'native_gui_CreateMainWindow'
SEND = 'native_gui_SendMessage'
GET = 'native_gui_GetMessage'
CLEANUP = 'native_gui_MainWindowCleanup'
TRANSLATE = 'native_gui_TranslateMessage'
TIME = 'native_time_settings'
FILES = 'native_resource_manager'
TIME_PROC = 'native_time_WindowProc'
FILES_PROC = 'native_resource_window_proc'
TIME_KEY = 'native_time_ProcessKey'
APPS = 'native_builtin_apps'
BOOT = 'native_boot_init_launcher'
CATEGORY = 9
RECORD = 344
RAM = {PROGRAMS: (0x23808ac, 80), PENDING: (0x22a6c30, RECORD), SOURCE: (0x23807b0, 4)}
TOOLS = {TIME: (3, '时间设置', TIME_PROC), FILES: (2, '资源管理', FILES_PROC)}
LOCAL = ('main_create', 'message_loop')


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def analyze(elf, kernel, opcodes):
    return analyze_data(Path(elf).read_bytes(), Path(kernel).read_bytes(), Path(opcodes).read_bytes())


def analyze_data(binary, raw, opcode_map):
    validate_knl(raw)
    body = raw[64:]
    obj = ELF32(binary)
    entries = json.loads(gzip.decompress(opcode_map))['entries']
    image = Image(body, BASE, BASE, BASE + len(body), entries)
    names = {s['name']: s for s in obj.symbols if s['bind'] and s['shndx']}
    for name in LOCAL:
        local = [s for s in obj.symbols if not s['bind'] and s['type'] == 2
                 and s['shndx'] and s['name'] == name]
        require(len(local) == 1 and name not in names, 'ambiguous helper ' + name)
        names[name] = local[0]

    def address(name):
        return names[name]['value']

    def payload(name):
        symbol = names[name]
        section = obj.sections[symbol['shndx']]
        pos = address(name) - section['address']
        size = symbol['size']
        require(section['flags'] & 2 and size > 0 and 0 <= pos <= section['size'] - size,
                'ELF extent ' + name)
        data = obj.payload(section)[pos:pos+size]
        i = address(name) - BASE
        require(i >= 0 and len(data) == size and body[i:i+size] == data,
                'ELF / KNL mismatch ' + name)
        return data

    for name, (offset, length) in RAM.items():
        require((address(name), names[name]['size'], names[name]['type']) == (offset, length, 1),
                'launcher RAM ' + name)
    # Power-on RAM copy and category 9. Do not follow a user's mutable list.
    init = payload(BOOT)
    require(address(BOOT) == 0x2252e50 and len(init) == 440, 'launcher template')
    index = 0x225270c + address(PROGRAMS) - 0x2380000 - address(BOOT)
    vector = struct.unpack_from('<20I', init, index)
    tools, count = vector[CATEGORY], vector[10 + CATEGORY]
    apps = payload(APPS)
    require(len(apps) == 19 * RECORD and count == 6 and tools == address(APPS) + 13 * RECORD,
            'Tools table bounds')
    rows = {}
    for target, (row, title, callback) in TOOLS.items():
        offset = tools - address(APPS) + row * RECORD
        raw_row = apps[offset:offset + RECORD]
        entry, = struct.unpack_from('<I', raw_row, 4)
        require(raw_row[0] == 0 and raw_row[308:340].split(b'\0', 1)[0] == title.encode('gbk'),
                'Tools title or attributes ' + target)
        require(entry == address(target), 'Tools pointer ' + target)
        rows[target] = dict(index=row, record=tools+row*RECORD, packed=(CATEGORY << 16) | row,
                            title=title, target=entry, callback=address(callback), sha=digest(raw_row))

    frames = {}
    calls = []

    def frame(name):
        if name not in frames:
            symbol = names[name]
            require(symbol['type'] == 2, 'expected function ' + name)
            start = address(name)
            data = payload(name)
            audit = own_frame(image, start, start+len(data))
            require(audit['balanced_exit_paths'] > 0, 'no balanced exit ' + name)
            frames[name] = dict(address=hex(start), size=len(data), digest=digest(data), **audit)
        return frames[name]['machine_own_frame_max_bytes']

    def check(name, offset, expected, field):
        frame(name)
        data = payload(name)
        require(0 <= offset and data[offset:offset+len(expected)] == expected, field + ' ' + name)

    def sequence(name, offset, expected):
        check(name, offset, bytes.fromhex(expected), 'instruction sequence')

    def pointer(name, offset, reg, target, addend=0):
        check(name, offset, load(reg, address(target)+addend), 'pointer load')

    def call(name, offset, target, indirect=None):
        frame(name)
        start = address(name)
        require(0 <= offset < names[name]['size'] and offset % 2 == 0, 'call site')
        ins = image.decode(start + offset)
        require(ins.base == 'call', 'expected CALL ' + name)
        if indirect:
            require(not ins.relative and ins.text == indirect, 'indirect CALL ' + name)
        else:
            require(ins.relative and ins.target == address(target), 'CALL target ' + target)
        after = image.decode(ins.end).end if ins.delayed else ins.end
        calls.append(dict(caller=name, offset=offset, site=hex(ins.address), target=target,
                          instruction=ins.text, return_pc=hex(after), own_frame=frame(name)))

    # The record is selected and copied during one event. A later 0x7f6
    # message runs it, so the enqueue frames do not remain on the stack.
    pointer(QUEUE, 4, 3, PENDING)
    pointer(QUEUE, 0x6e, 12, PROGRAMS, 40)
    sequence(QUEUE, 0x74, 'bb302b8ccb22bb30b12a0a0aa63007c0ffdf1a32076c868c868c051fa636066c272e3034')
    call(QUEUE, 0x98, CHOOSE)
    sequence(QUEUE, 0xb0, '1fc0676fb630a8300950')
    call(QUEUE, 0xba, 'native_gui_PostMessage')
    sequence(CHOOSE, 0, '07680818')
    sequence(CHOOSE, 0x12, '6aa98690')
    pointer(CHOOSE, 0x16, 11, PROGRAMS)
    sequence(CHOOSE, 0x1c, '05c0886d66908aa2c6732aa4b6226730')
    pointer(CHOOSE, 0x2c, 6, PENDING)
    sequence(CHOOSE, 0x32, 'a722')
    call(CHOOSE, 0x34, 'native_runtime_memcpy')

    # Application selection, external-file branch and return to the list.
    pointer(HOME, 0x2b4, 2, PENDING)
    pointer(HOME, 0x2bc, 10, SOURCE)
    sequence(HOME, 0x2c2, '9a5c')
    pointer(HOME, 0x2c4, 10, PENDING, 4)
    sequence(HOME, 0x2ca, '5a5c')
    pointer(HOME, 0x2cc, 10, PENDING, 8)
    sequence(HOME, 0x2d2, '7a5c133c2a240a680a189b502a6cba3c76508750')
    call(HOME, 0x2e6, LAUNCH+'compat_load_program')
    sequence(HOME, 0x2ec, '081e9b501a6cba3c5a50a0306650')
    call(HOME, 0x2fa, list(TOOLS), 'call %r0')
    call(HOME, 0x33e, VISIBILITY)

    # Each descriptor writes the callback to +24. CreateMainWindow copies
    # that word to +116 of the HWND before the first 0x61 SendMessage.
    call(LOOP, 0x10, BUILD)
    call(LOOP, 0x18, CREATE)
    pointer(BUILD, 0x48, 10, HOME)
    sequence(BUILD, 0x4e, '18c00a3c')
    pointer(TIME, 0x68, 7, TIME_PROC)
    call(TIME, 0x78, 'native_time_BuildWindow')
    sequence('native_time_BuildWindow', 0x2a, '18c0073c')
    call(TIME, 0x80, CREATE)
    call(FILES, 0x12, 'native_resource_BuildMainWindow')
    pointer('native_resource_BuildMainWindow', 0, 8, FILES_PROC)
    call('native_resource_BuildMainWindow', 0xe, 'main_create')
    sequence('main_create', 0x2a, '18c0083c')
    call(FILES, 0x1a, CREATE)
    sequence(CREATE, 0xee, '18c01a30866c74c00a3c')
    sequence(CREATE, 0x190, '01c0176e086c062e192eb4c00a34')
    call(CREATE, 0x19e, SEND)
    sequence(SEND, 0x14, '74c04030')
    call(SEND, 0x18, [TIME_PROC, FILES_PROC], 'call.d %r0')
    sequence(DISPATCH, 0x14, '74c0403000680c186a3004c0673008c068300cc06930')
    call(DISPATCH, 0x2a, [HOME, TIME_PROC, FILES_PROC], 'call.d %r0')
    call(FILES, 0x28, 'message_loop')
    for caller, get, translate, dispatch, cleanup in (
        (LOOP, 0x4e, 0x3c, 0x44, None), (TIME, 0x92, 0xa2, 0xaa, 0xb4),
        ('message_loop', 0x28, 0x16, 0x1e, 0x34),
    ):
        call(caller, get, GET)
        call(caller, translate, TRANSLATE)
        call(caller, dispatch, DISPATCH)
        if cleanup:
            call(caller, cleanup, CLEANUP)
    call(TIME_PROC, 0x234, TIME_KEY)
    frame(FILES_PROC)
    frame(TIME_KEY)

    # A C33 CALL adds its own return PC. Measurements start on entry to
    # the caller and end immediately before the final callee prologue.
    def depth(*callers):
        return sum(frame(name)+4 for name in callers)

    depths = dict(queue_to_select=depth(QUEUE), home_dispatch_to_app=depth(DISPATCH, HOME),
                  loop_to_dispatch=depth(LOOP), loop_to_app=depth(LOOP, DISPATCH, HOME),
                  time_esc_handler=depth(TIME, DISPATCH, TIME_PROC))
    for app, loop in ((TIME, (TIME,)), (FILES, (FILES, 'message_loop'))):
        depths[app] = dict(create_callback=depth(app, CREATE, SEND),
                           get_or_cleanup=depth(*loop), dispatch_callback=depth(*loop, DISPATCH))
    return dict(result='SCOPED_LAUNCHER_APP_PREFIX', ELF=digest(binary), kernel=digest(raw),
                instructions=digest(opcode_map), frames=frames, calls=calls,
                tools={p.name:digest(p.read_bytes()) for p in
                       (Path(__file__), Path(audit_c_stack.__file__), Path(native_flow.__file__))},
                RAM=RAM, table=tools, count=count, rows=rows, return_pc_bytes=4, entry_depth_bytes=depths,
                conditions=['unchanged boot category 9 and selected built-in rows',
                            'normal Tools selection, external launch branch not taken',
                            'successful main window creation, nonzero target HWND, live callback',
                            'time ESC accepted by main window, no nested dispatch before its handler'],
                open_edges=['other rows, external files and modified application tables',
                            'unbounded nested sends, descendants, interrupt preemption and task switches'],
                scope=__doc__, hardware=False, whole_system_stack_bound_proven=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('elf', 'kernel', 'opcodes', 'out'):
        parser.add_argument('--'+field, type=Path, required=True)
    args = parser.parse_args()
    result = analyze(args.elf, args.kernel, args.opcodes)
    with args.out.open('x', encoding='utf8') as out:
        json.dump(result, out, indent=2, sort_keys=True)
    print(result['entry_depth_bytes'])

