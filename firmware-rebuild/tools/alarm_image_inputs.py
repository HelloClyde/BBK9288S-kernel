"""Actual loaded image checks for the single int(void) alarm API slot."""
from pathlib import Path
import hashlib,json,struct
FACTORY_SHA256='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
SLOT=0x20009ac;PROVIDER='native_alarm_GetNewestAlarmInfo';NATIVE=0x2066cc6

def checked_slot(guest,target,current):
 raw=getattr(guest,'raw',guest);args=list(raw.process.args);assert args.count('-kernel')==1
 path=Path(args[args.index('-kernel')+1]);data=path.read_bytes();digest=hashlib.sha256(data).hexdigest()
 if digest==FACTORY_SHA256:expected=NATIVE
 else:
  meta=json.loads(path.with_suffix('.json').read_text(encoding='utf8'));assert meta['output_sha256']==digest
  expected=int(meta['symbols'][PROVIDER],16);assert expected==target and target!=NATIVE
 encoded=struct.pack('<I',expected);at=64+SLOT-0x2000000
 assert data[at:at+4]==current==encoded,'actual immutable image SDK slot mismatch'
 return {'image_sha256':digest,'slot':hex(SLOT),'provider':PROVIDER,'actual_input_word':hex(expected),'execution_target':hex(target)}
