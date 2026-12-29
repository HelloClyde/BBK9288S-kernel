# SPDX-License-Identifier: Apache-2.0
"""Audit the synchronous desktop dispatch prefixes in a linked 9288S system.

The measured intervals begin at a public GUI entry with the caller's return
address already stacked. They end on entry to the named callee, before its
prologue. The filters may be supplied by applications. These are conditional
prefix bounds, not the peak for an entire task, callback, or nested dispatch.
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
GUI = 0x324
KEY = 'native_gui_RegisterKeyMsgHook'
MOUSE = 'native_gui_messagebox_RegisterMouseHook'
REMOVE = 'native_gui_messagebox_UnregisterHook'
SEND = 'native_gui_SendMessage'
DESKTOP = 'native_gui_desktop_proc'
D = 'native_gui_desk_'
NOTIFY = D + 'NotifyFilters'
SELECT = D + 'InputFilter'
KBD = D + 'Keyboard'
PEN = D + 'Mouse'
HOOKS = {'native_gui_ime_MainProc': (1094, 1104, 'native_gui_ime_MouseHook'),
         'native_start_proc': (742, 752, 'native_start_MouseHook'),
         'native_gui_messagebox_Proc': (148, 156, 'native_gui_messagebox_MouseHook')}
RAM = {D+'filters': (0x22932f0, 40), D+'input_filters': (0x2293318, 40),
       D+'input_selected': (0x2380664, 1)}
SLOTS = {SEND: 0x40, KEY: 0x60, MOUSE: 0x64, REMOVE: 0x68}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(data):
    return sha256(data).hexdigest()


def verify_banks(body, symbols):
    for name, (address, size) in RAM.items():
        row = symbols[name]
        require((row['value'], row['size'], row['type']) == (address, size, 1),
                'hook RAM layout ' + name)
    # Initial ROM copy to 0x2380000, selected byte is the disabled sentinel.
    require(body[0x25270c + 0x664] == 0xff, 'initial mouse hook selection')
    for name, offset in SLOTS.items():
        pointer, = struct.unpack_from('<I', body, GUI + offset)
        require(pointer == symbols[name]['value'], 'SDK slot ' + name)


def analyze(elf, kernel, opcodes):
    return analyze_data(Path(elf).read_bytes(), Path(kernel).read_bytes(), Path(opcodes).read_bytes())


def analyze_data(binary, raw, opcode_map):
    validate_knl(raw)
    body = raw[64:]
    obj = ELF32(binary)
    entries = json.loads(gzip.decompress(opcode_map))['entries']
    image = Image(body, BASE, BASE, BASE + len(body), entries)
    sections = {s['name']: s for s in obj.sections if s['flags'] & 2}
    names = {s['name']: s for s in obj.symbols if s['bind'] and s['shndx']}
    verify_banks(body, names)
    frames = {}
    calls = []

    def address(name):
        return names[name]['value']

    def frame(name):
        if name not in frames:
            s = names[name]
            section = sections['.c_' + name]
            start = s['value']
            require(s['type'] == 2 and (start, s['size']) == (section['address'], section['size']),
                    'non-dedicated C body ' + name)
            data = obj.payload(section)
            require(BASE <= start and body[start-BASE:start-BASE+len(data)] == data,
                    'ELF / KNL mismatch ' + name)
            audit = own_frame(image, start, start+s['size'])
            require(audit['balanced_exit_paths'] > 0, 'no balanced exit ' + name)
            frames[name] = dict(address=hex(start), size=len(data), digest=digest(data), **audit)
        return frames[name]['machine_own_frame_max_bytes']

    def pc(name, offset):
        frame(name)
        require(offset >= 0 and offset % 2 == 0 and offset < names[name]['size'], 'site offset')
        return address(name) + offset

    def call(name, offset, *, target=None, indirect=None):
        ins = image.decode(pc(name, offset))
        require(ins.base == 'call', 'expected CALL ' + name)
        if target is not None:
            require(ins.relative and ins.target == address(target), 'CALL target ' + target)
        else:
            require(indirect and not ins.relative and ins.text == indirect, 'indirect CALL ' + name)
        after = image.decode(ins.end).end if ins.delayed else ins.end
        calls.append(dict(caller=name, site=hex(ins.address), offset=offset, callee=target,
                          instruction=ins.text, return_pc=hex(after), own_frame=frame(name)))

    def pointer(name, offset, reg, target, addend=0):
        i = pc(name, offset) - BASE
        require(body[i:i+6] == load(reg, address(target)+addend), 'pointer load ' + name)

    # Verify the single-word dispatch route separately from all nonzero HWNDs.
    pointer(SEND, 12, 0, DESKTOP)
    call(SEND, 24, indirect='call.d %r0')
    pointer(DESKTOP, 4, 10, D + 'preprocessor')
    call(DESKTOP, 26, indirect='call.d %r0')
    call(DESKTOP, 0xc0, target=KBD)
    call(DESKTOP, 0x104, target=PEN)
    call(KBD, 0x20, target=D + 'CheckQuit')
    for site in (0x3a, 0x52):
        call(KBD, site, target=NOTIFY)
    call(PEN, 0x40, target=SELECT)
    pointer(NOTIFY, 8, 0, D + 'filters')
    pointer(NOTIFY, 14, 1, D + 'filters', 4)
    pointer(SELECT, 2, 10, D + 'input_selected')
    pointer(SELECT, 18, 11, D + 'input_filters')
    call(NOTIFY, 0x32, indirect='call.d %r10')
    call(SELECT, 0x20, indirect='call %r0')

    # Their load addresses change across layouts, but both functions have
    # fixed RAM and local branches only. Pin stride, selection, loops, R6-R9
    # argument loads, delay slots and returns.
    for name, expected in (
        (NOTIFY, '62bd54859163220d4970e7e7b9531ce89ce3159267eb1acf674ffda6e44f3f31'),
        (SELECT, '9a37aa7b8e9e332a95045a2b399c8027013c074d95d19a093aaa669da751d85c'),
    ):
        require(frames[name]['digest'] == expected, 'hook dispatch body ' + name)

    for api, offset, internal in ((KEY, 0x250, 'RegisterFilter'),
                                  (MOUSE, 0x234, 'RegisterInputFilter'),
                                  (REMOVE, 0x2d4, 'UnregisterFilter')):
        call(api, 10, target=SEND)
        call(DESKTOP, offset, target=D + internal)
        frame(D + internal)
    call(D+'RegisterInputFilter', 0x2c, target=D+'FindInputFilter')
    call(D+'UnregisterFilter', 0x2a, target=D+'FindInputFilter')
    frame(D+'FindInputFilter')
    frame(D+'InitFilters')
    for caller, (start, via, callback) in HOOKS.items():
        pointer(caller, start, 7, callback)
        call(caller, via, target=MOUSE)
        frame(callback)

    # S1C33 CALL stacks one 4-byte return PC. Hook invocations in NotifyFilters
    # are sequential, so their individual stack costs are not summed.
    def entry_depth(*callers):
        return sum(frame(name) + 4 for name in callers)

    depths = {
        'preprocessor': entry_depth(SEND, DESKTOP),
        'key_hook': entry_depth(SEND, DESKTOP, KBD, NOTIFY),
        'mouse_hook': entry_depth(SEND, DESKTOP, PEN, SELECT),
        'key_modifier_branch': entry_depth(SEND, DESKTOP, KBD),
        'registration': {api: entry_depth(api, SEND, DESKTOP) for api in (KEY, MOUSE, REMOVE)},
    }
    hook_frames = {callback: frame(callback) for _, _, callback in HOOKS.values()}
    return dict(result='SCOPED_DESKTOP_DISPATCH_PREFIX', ELF=digest(binary), kernel=digest(raw),
                instructions=digest(opcode_map), frames=frames, calls=calls,
                tools={p.name:digest(p.read_bytes()) for p in
                       (Path(__file__), Path(audit_c_stack.__file__),
                        Path(native_flow.__file__))},
                RAM=RAM, SDK=SLOTS, entry_depth_bytes=depths, return_pc_bytes=4,
                known_mouse_callbacks=hook_frames,
                mouse_prefix_including_own_frame={k:depths['mouse_hook']+v for k,v in hook_frames.items()},
                conditions=['HWND zero selects the desktop', 'optional preprocessor permits the event',
                            'valid visible owner and live, non-null callbacks in registered slots',
                            'key or mouse event forwarded by the menu and modifier checks',
                            'no intervening corruption, asynchronous ISR or task switch'],
                open_edges=['SDK callbacks and window procedures', 'hook descendants and nested sends',
                            'menu and preprocessor descendants', 'nonzero HWND dispatch'],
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
