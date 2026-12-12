"""Explicit block adapters and real RTC provider CALL bridges.

The driver owns three stopped guests, module loading, transport and QEMU
arguments. No Guest class, guest.run or global constructor is changed.
"""
from pathlib import Path
from contextlib import contextmanager
import collections,gzip,hashlib,json,random,struct
from test_c_recovery import ROOT,config,STACK,STOP
from test_runtime_fs_first import (BASE,CURSOR,OUT,ENTRY,HEAP,HEAP_SIZE,HEAP_GLOBALS,
 SC,CC,FC,FAT_ERROR,GLOBALS,GLOBALS_SIZE,SB,CB,FB,FFBLK,PATH,READY,THRESHOLDS,
 CWD,FILE,WHERE,w,words,sector_record,cluster_record,checksum,lfn)
from test_runtime_fs_traversal import CacheGuestAdapter,BLOCK_READ,BLOCK_WRITE
from native_flow import encoded_branch
from fs_stream_registry import FAMILY_FUNCTIONS,VOID_CONTRACTS,REQUIRED_C_PROVIDERS
SIZE=0xc000
BUFFER=BASE+0x1800
DEST=BASE+0x3000
LIST=BASE+0x800
HINT=0x2308aa8
REQUIRED_GUEST_QEMU_ARGS=('-rtc','base=2024-02-29T05:34:12,clock=vm',
 '-icount','shift=0,align=off,sleep=off')

@contextmanager
def actual_RTC_bridges(guests,lookup,out):
    """Patch exact original CALLs or accept already identically linked CALLs.

    This continues real backend instructions. It never substitutes results,
    return PCs or bodies. Only bytes written here are restored on exit.
    """
    from rtc_provider_scope import C_RTC_provider_targets
    restored=C_RTC_provider_targets(lookup)
    if restored is not None:
        Path(out).mkdir(parents=True,exist_ok=True)
        (Path(out)/'real-C-RTC-provider-chain.json').write_text(json.dumps(restored,indent=2)+'\n')
        yield restored
        return
    fixture=json.loads((Path(__file__).resolve().parent/'fixtures/fs-stream-rtc-calls.json').read_text())
    edits=[];records=[]
    try:
        for index,guest in enumerate(guests):
            if not index:continue
            for row in fixture['actual_C_provider_calls']:
                at=int(row['address'],16);original=bytes.fromhex(row['original'])
                words=struct.unpack('<'+'H'*(len(original)//2),original)
                word=words[-1];ext=tuple(value&8191 for value in words[:-1]);pc=at+len(original)-2
                assert word&0xfe00==0x1c00 and row['provider']in lookup[index]
                target=lookup[index][row['provider']]
                assert target!=lookup[0][row['provider']], 'RTC must call actual recovered C provider'
                replacement=struct.pack('<'+'H'*len(words),*encoded_branch(word,ext,pc,target))
                current=guest.remote.read(at,len(original))
                assert current in [original,replacement],('unexpected RTC CALL bytes',hex(at),current.hex())
                if current!=replacement:
                    guest.remote.write(at,replacement);edits.append((guest,at,current))
                records.append(dict(row,guest=index,C_target=hex(target),replacement=replacement.hex(),already_linked=current==replacement))
        Path(out).mkdir(parents=True,exist_ok=True)
        (Path(out)/'actual-RTC-C-provider-calls.json').write_text(json.dumps(records,indent=2)+'\n')
        yield records
    finally:
        for guest,at,original in reversed(edits):guest.remote.write(at,original)

@contextmanager
def fixture_adapters(guests,lookup,out):
    assert len(guests)==len(lookup)==3
    adapters=[]
    try:
        for index,guest in enumerate(guests):
            guards={old for name,old in lookup[0].items()if index and name in lookup[index]
                and lookup[index][name]!=old and lookup[index][name]>=0x2396000}
            if index:
                assert all(name in lookup[index]and name in lookup[0]
                    and lookup[index][name]!=lookup[0][name]for name in REQUIRED_C_PROVIDERS)
                assert {lookup[0][name]for name in FAMILY_FUNCTIONS}<=guards
                assert not guards&{BLOCK_READ,BLOCK_WRITE}, 'block provider recovered: remove obsolete fixture'
            adapter=CacheGuestAdapter(guest,guards);adapters.append(adapter)
            adapter.void_entries|={lookup[index][name]for name in VOID_CONTRACTS}
        with actual_RTC_bridges(adapters,lookup,out):yield adapters
    finally:
        for adapter in adapters:adapter.close()
