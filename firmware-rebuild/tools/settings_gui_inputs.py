"""The isolated raw GUI scenarios exercise save failure before FS mount.

The modal scenarios separately mount a real synthetic FAT volume and exercise
save/readback. Lease only the documented initialized flag here; never replace
a filesystem provider or keep the caller's filesystem unmounted afterwards.
"""
from contextlib import contextmanager
from pathlib import Path
import json
READY=0x2391888
@contextmanager
def unmounted_GUI_input(guests,out):
    saved=[];ledger=[]
    try:
        for index,guest in enumerate(guests):
            old=guest.remote.read(READY,4);assert len(old)==4
            saved.append((guest,old))
            guest.remote.write(READY,b'\0'*4)
            ledger.append({'guest':index,'address':hex(READY),'bytes':4,'caller_word':old.hex(),
              'scenario_word':'00000000','purpose':'raw GUI save-failure branch before FS mount'})
        yield ledger
    finally:
        for guest,old in reversed(saved):guest.remote.write(READY,old)
        for row,(guest,old)in zip(ledger,saved):
            current=guest.remote.read(READY,4)
            assert current==old,'GUI filesystem input lease failed to restore caller state'
            row['restored_word']=current.hex()
        out=Path(out);out.mkdir(parents=True,exist_ok=True)
        (out/'unmounted-FS-input-lease.json').write_text(json.dumps(ledger,indent=2)+'\n',encoding='utf8')
