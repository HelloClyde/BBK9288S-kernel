"""Four exact RTC SDK slots, checked against the actual loaded immutable image."""
from pathlib import Path
import hashlib,json,struct
FACTORY_SHA256='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
SLOTS={(0x200089c,'native_rtc_SetCurrDateTime'):0x2004ec0,(0x20008a0,'native_rtc_GetCurrDateTime'):0x2004f34,
       (0x20008a8,'native_rtc_DisableAlarmTime'):0x2005068,(0x20008ac,'native_rtc_GetWeek'):0x2004d62}

def checked_SDK_slot(guest,slot,provider,target,actual):
 assert(slot,provider)in SLOTS,'no other ROM slot is authorized'
 old=SLOTS[slot,provider];raw=getattr(guest,'raw',guest);args=list(raw.process.args);assert args.count('-kernel')==1
 image=Path(args[args.index('-kernel')+1]);data=image.read_bytes();digest=hashlib.sha256(data).hexdigest()
 if digest==FACTORY_SHA256:expected=old
 else:
  metadata=json.loads(image.with_suffix('.json').read_text(encoding='utf8'));assert metadata['output_sha256']==digest,'actual image/metadata hash mismatch'
  expected=int(metadata['symbols'][provider],16);assert expected==target and target!=old,'integrated exact slot must name its actual C provider'
 offset=64+slot-0x2000000;assert 64<=offset<=len(data)-4
 encoded=struct.pack('<I',expected);assert data[offset:offset+4]==encoded,'actual image slot differs from verified provider'
 assert actual==encoded,'guest slot differs from immutable input image'
 return {'image_sha256':digest,'slot':hex(slot),'provider':provider,'actual_input_word':hex(expected),'execution_target':hex(target)}
