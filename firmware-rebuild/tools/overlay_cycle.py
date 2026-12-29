# SPDX-License-Identifier: Apache-2.0
"""Check speech installation and its overlap with the power stage in QEMU.

Runs the real dictionary entry to its first allocator call. No heap, playback
or device I/O from that call is entered. The GUI task runs from its entry to
touch reset for both retained boot markers. Power staging and dictionary
entry are invoked separately. The NAND boot stage is not executed.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
from elftools.elf.elffile import ELFFile
from test_c_recovery import Guest, STACK, STOP, config

SPEECH = (0x800,0x3194,0x1cf6)
WAKE = (0x1400,0x2144,0xe54)
INSTALLED = 0x3fca
ENTRY = 'native_dictionary_PlayCompressedWord'
COPY = 'native_audio_InstallSpeechDecoder'
ALLOC = 'native_runtime_malloc'
DECODE = 'native_audio_SpeechDecode'
RESET = 'native_gui_boot_InitFlags'
POWER = 'native_launcher_power_Stage'
GUI = 'native_gui_task'
TIMER = 'native_gui_boot_ConfigureTimer'
TOUCH = 'native_gui_lifecycle_InputTouchReset'
NAMES = (ENTRY,COPY,ALLOC,DECODE,RESET,GUI,TIMER,TOUCH)
MARKER = 0x3ffb
RESTART = 0x3fdc
CLOCK_FORMAT = 0x3fdd
PROFILE = Path(__file__).resolve().parents[1]/'profiles/system-c-recovery-9288s.json'

def digest(b):
    return hashlib.sha256(b).hexdigest()

def pin(p):
    return digest(p.read_bytes())

def locations(elf,kernel,*,extra=()):
    wanted=(*NAMES,*extra)
    assert len(set(wanted))==len(wanted)
    if elf is None:
        profile = json.loads(PROFILE.read_bytes())
        assert pin(kernel)==profile['source_sha256']
        result={f['name']:int(f['start'],16) for f in profile['functions'] if f['name'] in wanted}
        assert len(result)==len(wanted)
        return result
    result={}
    with elf.open('rb') as stream:
        sym=ELFFile(stream).get_section_by_name('.symtab')
        for name in (*wanted, POWER):
            entry,=sym.get_symbol_by_name(name)
            assert entry['st_info']['type']=='STT_FUNC' and entry['st_size']>0
            result[name]=entry['st_value']
    return result

def readmem(r,base,size):
    return b''.join(r.read(base+i,min(192,size-i))for i in range(0,size,192))

def exercise(kernel,elf,out):
    symbols=locations(elf,kernel)
    body=kernel.read_bytes()[64:]
    start,end,load=SPEECH
    low,high,source=WAKE
    assert start<low<high<end<INSTALLED
    speech=body[load:load+end-start]
    wake=body[source:source+high-low]
    assert len(speech)==10644 and len(wake)==3396
    if elf is not None:
        import subprocess
        linked=subprocess.check_output([config.TOOLCHAIN/'llvm-objcopy.exe','-O','binary',elf,'-'])
        assert linked==body, 'kernel payload differs from ELF'
    assert speech[low-start:high-start]!=wake
    frames=[]
    calls=[]
    guest=Guest(kernel,out,'guest')
    try:
        r=guest.remote
        r.sock.settimeout(12)
        def flag():
            return r.read(INSTALLED,1)[0]
        def block():
            assert r.read(start-4,4)==b'HEAD' and r.read(end,4)==b'TAIL'
            return readmem(r,start,end-start)
        def begin(name,*args):
            regs=[0x13579bdf^i*0x01010101 for i in range(21)]
            regs[6:6+len(args)]=args
            regs[15:19]=[0,symbols[name],0,STACK]
            r.write(STACK,struct.pack('<I',STOP))
            r.setregs(regs)
            return regs
        def resume(pc):
            event=r.command('c')
            after=r.regs()
            assert event.startswith(('T05','S05')) and after[16]==pc,(event,hex(pc),hex(after[16]))
            return after
        def reset():
            assert guest.invoke(symbols[RESET])==0 and flag()==0
        def dictionary(install):
            before=block()
            assert flag()==(0 if install else 1)
            begin(ENTRY,0x2701000,1)
            for key in [COPY,ALLOC]:
                assert r.command(f'Z0,{symbols[key]:x},2')=='OK'
            if install:
                resume(symbols[COPY])
                assert r.command(f'z0,{symbols[COPY]:x},2')=='OK'
                assert flag()==1 and block()==before
            regs=resume(symbols[ALLOC])
            assert flag()==1 and regs[6]==204800
            expected=speech if install else before
            assert block()==expected
            for key in ([ALLOC] if install else [COPY,ALLOC]):
                assert r.command(f'z0,{symbols[key]:x},2')=='OK'
            calls.append(dict(copy=install,post=digest(expected),allocator_bytes=regs[6]))
        def decode():
            src,dst=0x2701000,0x2702000
            r.write(src,b'\0')
            r.write(dst-4,b'HEAD')
            r.write(dst+320,b'TAIL')
            before=begin(DECODE,src,dst,1)
            regs=resume(STOP)
            assert regs[4]==320 and regs[18]==STACK+4 and regs[:4]==before[:4]
            assert r.read(dst-4,4)==b'HEAD' and r.read(dst+320,4)==b'TAIL'
            frames.append(digest(readmem(r,dst,320)))
        r.write(start-4,b'HEAD')
        r.write(end,b'TAIL')
        r.write(INSTALLED,b'\x01')
        for i in range(0,len(speech),192):
            r.write(start+i,bytes(x^255 for x in speech[i:i+192]))
        reset()
        dictionary(True)
        dictionary(False)
        decode()
        shadow=None
        if POWER in symbols:
            prior=block()
            guest.invoke(symbols[POWER])
            expected=prior[:low-start]+wake+prior[high-start:]
            assert block()==expected and flag()==1
            shadow=digest(expected)
            # A stale flag alone cannot detect overwritten code. Stop at
            # malloc before SpeechOpen or any decoder call can execute.
            dictionary(False)
            reset()
            assert block()==expected
            dictionary(True)
            decode()
            assert frames[0]==frames[1]
        # Enter the real GUI task without injecting a call to InitFlags.
        # The simulated retained state is the only input from the boot
        # handoff. No emulated NAND, filesystem or user settings are used.
        boots=[]
        for marker in (0x55,0xaa):
            decoded=block()
            # Decoder state is mutable. Instructions and the lookup tables are not.
            assert decoded[:0x2916-start]==speech[:0x2916-start]
            assert decoded[0x2dbc-start:]==speech[0x2dbc-start:]
            assert decoded!=speech
            if POWER in symbols:
                guest.invoke(symbols[POWER])
            else:
                # The original image stages the bytes inline. Supply the
                # same initial RAM without entering the power-down loop.
                for i in range(0,len(wake),192):
                    r.write(low+i,wake[i:i+192])
            before=block()
            assert before==decoded[:low-start]+wake+decoded[high-start:] and flag()==1
            r.write(MARKER,bytes([marker]))
            r.write(RESTART,b'\x55')
            r.write(CLOCK_FORMAT,b'\x24')
            begin(GUI,0)
            order=(TIMER,RESET,TOUCH)
            # Unwanted early use of the stale decoder must stop the test.
            guards=(ENTRY,COPY,DECODE,ALLOC)
            for key in (*order,*guards):
                assert r.command(f'Z0,{symbols[key]:x},2')=='OK'
            events=[]
            for key in order:
                regs=resume(symbols[key])
                assert r.command(f'z0,{symbols[key]:x},2')=='OK'
                installed=flag()
                restart=r.read(RESTART,1)[0]
                assert installed==(0 if key==TOUCH else 1)
                assert restart==(0 if key==TOUCH else 0x55)
                assert r.read(MARKER,1)[0]==marker
                assert r.read(CLOCK_FORMAT,1)[0]==(0x24 if marker==0xaa else 0xc0)
                assert block()==before
                events.append(dict(entry=key,installed=installed,restart=restart,sp=regs[18]))
            for key in guards:
                assert r.command(f'z0,{symbols[key]:x},2')=='OK'
            dictionary(True)
            restored=digest(block())
            decode()
            assert frames[-1]==frames[0]
            boots.append(dict(marker=marker,events=events,staged=digest(before),
                              reinstalled=restored,frame=frames[-1],
                              state=digest(decoded[0x2916-start:0x2dbc-start]),
                              post_decode_changes=[hex(start+i) for i,(a,b) in enumerate(zip(decoded,speech)) if a!=b]))
        return dict(result='PASS',image=pin(kernel),elf=pin(elf) if elf else None,
                    entries=symbols,install=digest(speech),wake=digest(wake),overlap=high-low,
                    gui_prefix=boots,nand_boot_stage_executed=False,staged=shadow,trace=calls,frames=frames,driver=pin(Path(__file__)),
                    emulator=pin(config.QEMU),profile=pin(PROFILE),actual_wake=False,
                    hardware=False,concurrency_tested=False,overlay_lifetime_proven=False)
    finally:
        guest.close()

if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kernel',type=Path,required=True)
    parser.add_argument('--elf',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    result=exercise(args.kernel,args.elf,args.out)
    with (args.out/'result.json').open('x',encoding='utf-8')as f:
        json.dump(result,f,indent=2)
    print('PASS',result['image'],result['frames'])
