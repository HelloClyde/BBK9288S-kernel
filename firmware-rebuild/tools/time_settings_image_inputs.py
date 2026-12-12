"""Exact two SDK/AppEntry slots, validated against the actual loaded image."""
from pathlib import Path
import hashlib,json,struct
FACTORY_SHA256='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
SLOTS=((0x2000a5c,'native_time_settings_API'),(0x21e8b64,'native_time_settings'))
def checked_SDK_slot(guest,slot,provider,target,actual):
    assert (slot,provider)in SLOTS,'no other ROM slot is authorized'
    raw=getattr(guest,'raw',guest);args=list(raw.process.args)
    assert args.count('-kernel')==1
    image=Path(args[args.index('-kernel')+1]);data=image.read_bytes();digest=hashlib.sha256(data).hexdigest()
    if digest==FACTORY_SHA256:expected=0x206b0fa
    else:
        metadata=json.loads(image.with_suffix('.json').read_text(encoding='utf8'))
        assert metadata['output_sha256']==digest,'actual caller image/metadata hash mismatch'
        expected=int(metadata['symbols'][provider],16)
        assert expected==target and target!=0x206b0fa,'integrated exact slot must name its real C provider/adapter'
    offset=64+slot-0x2000000;assert 64<=offset<=len(data)-4
    encoded=struct.pack('<I',expected)
    assert data[offset:offset+4]==encoded,'actual image slot differs from its verified provider'
    assert actual==encoded,'guest slot differs from actual immutable input image'
    return {'image_sha256':digest,'slot':hex(slot),'provider':provider,'actual_input_word':hex(expected),'execution_target':hex(target)}
def validate_and_save_SDK_words(guest,lookup,index):
    assert not getattr(guest,'sdk_rom_edits',[])
    guest.sdk_rom_edits=[]
    if not hasattr(guest,'sdk_input_ledger'):guest.sdk_input_ledger=[]
    for slot,provider in SLOTS:
        target=lookup[provider];current=guest.remote.read(slot,4)
        if not index:assert target==0x206b0fa
        row=checked_SDK_slot(guest,slot,provider,target,current);replacement=struct.pack('<I',target)
        if current!=replacement:guest.remote.write(slot,replacement);guest.sdk_rom_edits.append((slot,current,replacement))
        guest.sdk_input_ledger.append(row)
def restore_SDK_words(guest):
    for slot,old,new in reversed(getattr(guest,'sdk_rom_edits',[])):
        assert guest.remote.read(slot,4)==new;guest.remote.write(slot,old)
    guest.sdk_rom_edits=[]
