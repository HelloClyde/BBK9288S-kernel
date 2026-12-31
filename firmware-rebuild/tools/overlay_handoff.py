# SPDX-License-Identifier: Apache-2.0
"""Compare one dictionary word and the following shutdown in RAM-only QEMU.

Run to the GUI input-reset boundary after real cold startup. The test acts as
a caller on the live GUI stack, first for PlayCompressedWord and then for
the public power entry. No media, filesystem, interrupt or function stub is
installed. The only packet is one synthetic zero byte. Stop before executing
the first SLP. This is an ordered example, not a proof of overlay lifetimes,
concurrent access, a natural UI sequence or physical wake-up.
"""
import argparse
import json
import struct
import subprocess
from pathlib import Path

from overlay_cycle import (locations, config, digest, pin, Guest, STOP,
                           readmem, SPEECH, WAKE, INSTALLED, ENTRY, COPY,
                           ALLOC, POWER, TOUCH, PROFILE)
from overlay_reset import OPTIONS

if not __debug__:
    raise RuntimeError("assertions required")

GATE = 'native_launcher_backend_audio'
CLOSE_ALL = 'native_audio_CloseAll'
IDLE = 'native_audio_ForceHardwareIdle'
SHUT = 'native_audio_ShutdownStep'
OPEN = 'native_audio_SpeechOpen'
READ = 'native_audio_SpeechReadFrame'
FINISH = 'native_audio_SpeechClose'
WRITE = 'native_audio_Write'
START = 'native_audio_Play'
CLOSE = 'native_audio_Close'
SETTINGS = 'native_settings_WriteRecord'
ALARM = 'native_alarm_GetNewestAlarmInfo'
FLUSH = 'native_fs_flush_cache'
EXTRA = (GATE, CLOSE_ALL, IDLE, SHUT, OPEN, READ, FINISH, SETTINGS, ALARM,
         FLUSH, 'native_audio_Open', START, WRITE, CLOSE)
TABLE = 0x2400
LIMIT = 0x25c8
DEFAULT = 0x1414
VECTORS = {7: 0x1422, 65: 0x1454, 68: 0x1430}
OFFSET = SPEECH[0]
FIRST_STREAM = 0x231962c
ACTIVE = 0x23198ac
COUNT = 0x23198d8
SHUTTING = 0x2319a48
SOURCE = 0x2701000


def check_pcm_stream(name, state, descriptor):
    # This single-word dictionary fixture opens one in-memory PCM stream.
    # A successful decode or a handle alone does not establish playback.
    # Read the slot before asserting, so a missed worker dispatch leaves
    # the decoder, codec, mode and stream state in the failure report.
    expected = (0, 4, 1 | 8, 2)
    assert state == (0, 1) and descriptor == expected, (name, state, descriptor)


def vectors(default_only=False):
    slots = [DEFAULT]*114
    if not default_only:
        for slot, target in VECTORS.items():
            slots[slot] = target
    assert 0x1446 not in slots and TABLE + len(slots)*4 == LIMIT
    return struct.pack('<114I', *slots)


def expect_region(before, current, wake, table=None, sleeping=False):
    # Compare all 10,644 bytes, including the gap, live decoder state and
    # trailing tables. The first five wake words are mutable. Verify the
    # complete first copy before allowing those words to change.
    a, b, _ = WAKE
    assert len(before) == len(current) == SPEECH[1] - OFFSET
    assert len(wake) == b - a and OFFSET < a < b <= TABLE < LIMIT < 0x2916
    expected = bytearray(before)
    expected[a-OFFSET:b-OFFSET] = wake
    if table is not None:
        assert len(table) == LIMIT - TABLE
        expected[TABLE-OFFSET:LIMIT-OFFSET] = table
    if sleeping:
        assert table == vectors()
        expected[a-OFFSET:a-OFFSET+20] = current[a-OFFSET:a-OFFSET+20]
        assert struct.unpack_from('<I', current, 0x1410-OFFSET)[0] == 0x3000000
    assert current == expected, 'unexpected write inside speech range'


def run(kernel, elf, out):
    factory = elf is None
    labels = locations(elf, kernel, extra=EXTRA)
    if not factory:
        assert subprocess.check_output([config.TOOLCHAIN/'llvm-objcopy.exe', '-O',
               'binary', elf, '-']) == kernel.read_bytes()[64:], 'wrong ELF for KNL'
    body = kernel.read_bytes()[64:]
    speech = body[SPEECH[2]:SPEECH[2]+SPEECH[1]-OFFSET]
    wake = body[WAKE[2]:WAKE[2]+WAKE[1]-WAKE[0]]
    assert len(speech) == 10644 and len(wake) == 3396
    assert speech[TABLE-OFFSET:LIMIT-OFFSET] != vectors()
    assert speech[WAKE[0]-OFFSET:WAKE[1]-OFFSET] != wake
    if factory:
        labels[POWER] = 0x2008726  # inline, immediately after setting SP
        default_done, ready, installed, slp = 0x15a6, 0x15c8, 0x15dc, 0x1cb4
    else:
        default_done, ready, installed, slp = 0x15b0, 0x15d4, 0x15ec, 0x1f32
    labels.update(init_decoder=0x2598, enter_power=0x1584, first_delay=0x153c,
                  all_default=default_done, overrides_ready=ready,
                  vector_base_written=installed, before_slp=slp, caller_return=STOP)
    out.mkdir(parents=True, exist_ok=False)
    guest = Guest(kernel, out, 'handoff', qemu_args=OPTIONS)
    try:
        r = guest.remote
        r.sock.settimeout(20)
        events = []

        def word(a):
            return struct.unpack('<I', r.read(a, 4))[0]

        def block():
            return readmem(r, OFFSET, SPEECH[1] - OFFSET)

        def invoke(name, *args):
            regs = r.regs()
            assert regs[15] == 0 and regs[18] == caller_sp
            regs[18] -= 4
            r.write(regs[18], struct.pack('<I', STOP))
            regs[16] = labels[name]
            regs[6:6+len(args)] = args
            r.setregs(regs)

        def visit(name, *, installed_flag=1, enabled=True, table=False, active=False, shutdown=(0, 0)):
            addr = labels[name]
            if addr != STOP:
                assert r.command(f'Z0,{addr:x},2') == 'OK'
            event = r.command('c')
            regs = r.regs()
            assert event.startswith(('T05', 'S05')) and regs[16] == addr, (name, event, regs[16])
            if addr != STOP:
                assert r.command(f'z0,{addr:x},2') == 'OK'
            flag = r.read(INSTALLED, 1)[0]
            base = word(0x48134)
            state = (word(ACTIVE), word(COUNT))
            shutting_down = struct.unpack('<II', r.read(SHUTTING, 8))
            assert flag == installed_flag and bool(regs[17] & 16) == enabled, (name, flag, regs[17])
            assert base == (TABLE if table else 0x2000000), (name, hex(base))
            if active:
                descriptor = struct.unpack('<4I', r.read(FIRST_STREAM, 16))
                check_pcm_stream(name, state, descriptor)
            else:
                assert state == (0xffffffff, 0), (name, state)
            assert shutting_down == shutdown, (name, shutting_down)
            events.append(dict(name=name, pc=hex(addr), sp=hex(regs[18]), psr=hex(regs[17]),
                               installed=flag, vector_base=hex(base), stream_state=state,
                               driver_shutdown=shutting_down))
            if active:
                events[-1]['stream_descriptor'] = descriptor
            return regs

        assert r.regs()[16] == word(0x2000000)
        initial = visit(TOUCH, installed_flag=0)
        caller_sp = initial[18]
        assert 0x2280000 < caller_sp < 0x2280280
        r.write(SOURCE, b'\0')
        initial_code = block()
        invoke(ENTRY, SOURCE, 1)
        visit(COPY)
        assert block() == initial_code and initial_code != speech
        assert visit(ALLOC)[6] == 204800 and block() == speech
        assert visit(OPEN)[6:8] == [SOURCE, 1]
        visit('init_decoder')
        visit('native_audio_Open')
        assert visit(START, active=True)[6] == 1
        frame = visit(READ, active=True)
        assert frame[18] == 0x3eb4 and frame[6] == 0x2400000
        write = visit(WRITE, active=True)
        assert write[6:9] == [1, frame[6], 320]
        pcm = digest(readmem(r, write[7], write[8]))
        eof = visit(READ, active=True)
        assert eof[18] == frame[18] and eof[6] == frame[6]
        assert visit(CLOSE, active=True)[6] == 1
        visit(FINISH, shutdown=(1, 0))
        result = visit('caller_return', shutdown=(1, 0))
        assert result[4] == 1 and result[18] == caller_sp and result[:4] == initial[:4]
        decoded = block()
        assert decoded != speech and decoded[:0x2916-OFFSET] == speech[:0x2916-OFFSET]
        assert decoded[0x2dbc-OFFSET:] == speech[0x2dbc-OFFSET:]
        invoke(GATE, 0)
        visit(CLOSE_ALL, shutdown=(1, 0))
        visit(IDLE, shutdown=(1, 0))
        visit(SHUT, shutdown=(1, 4))
        visit(SETTINGS)
        visit(ALARM)
        visit(FLUSH)
        copy = visit(POWER, enabled=False)
        assert copy[18] == (0x3f80 if factory else 0x3f7c)
        assert block() == decoded
        entry = visit('enter_power', enabled=False)
        assert entry[18] == 0x3f7c and entry[6] == 0
        assert word(0x3f7c) == (0x200874e if factory else labels[GATE] + 36)
        staged = block()
        expect_region(decoded, staged, wake)
        forced = visit(IDLE, enabled=False)
        assert forced[18] == 0x3f5c and word(0x3f68) == 0 and block() == staged
        visit('all_default', enabled=False)
        expect_region(decoded, block(), wake, vectors(True))
        visit('overrides_ready', enabled=False)
        filled = block()
        expect_region(decoded, filled, wake, vectors())
        assert filled[0x2598-OFFSET:LIMIT-OFFSET] != decoded[0x2598-OFFSET:LIMIT-OFFSET]
        visit('vector_base_written', enabled=False, table=True)
        assert block() == filled and r.read(0x4812d, 1) == b'\x59'
        assert visit('first_delay', enabled=False, table=True)[6] == 100
        assert block() == filled
        sleeping = visit('before_slp', table=True)
        assert r.read(slp, 2) == b'\x40\0' and sleeping[18] == (0x3f60 if factory else 0x3f1c)
        final = block()
        expect_region(decoded, final, wake, vectors(), sleeping=True)
        return dict(result='OBSERVED_SPEECH_TO_PRE_SLEEP', image=pin(kernel),
                    elf=pin(elf) if elf else None, events=events, pcm=pcm,
                    source=pin(Path(__file__)), profile=pin(PROFILE), emulator=pin(config.QEMU),
                    decoded=digest(decoded), staged=digest(staged), patched=digest(filled),
                    pre_sleep=digest(final), wake=digest(wake), table=digest(vectors()),
                    rtc_key_and_irq7=VECTORS, slots=114, unassigned_reason4=True,
                    stage_bytes=len(wake), vector_bytes=len(vectors()), preserved_gap=TABLE-WAKE[1],
                    hardware=False, concurrency_tested=False, executed_slp=False,
                    nand_attached=False, overlay_lifetime_proven=False)
    finally:
        guest.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kernel', type=Path, required=True)
    parser.add_argument('--elf', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    opts = parser.parse_args()
    report = run(opts.kernel, opts.elf, opts.out)
    with (opts.out/'result.json').open('x', encoding='utf8') as out:
        json.dump(report, out, sort_keys=True, indent=2)
    print('PASS', report['image'], report['pcm'])
