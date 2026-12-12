"""Verify SDK ROM slots against the actual caller-supplied input image."""
from pathlib import Path
import hashlib,json,struct
FACTORY_SHA256='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'

def checked_registry_input(guest,slot,provider,original,target,actual):
    raw=getattr(guest,'raw',guest);args=list(raw.process.args)
    assert args.count('-kernel')==1,'one actual caller kernel image required'
    image=Path(args[args.index('-kernel')+1]);data=image.read_bytes()
    digest=hashlib.sha256(data).hexdigest()
    if digest==FACTORY_SHA256:
        expected=original
    else:
        metadata=json.loads(image.with_suffix('.json').read_text(encoding='utf-8'))
        assert metadata['output_sha256']==digest,'caller kernel metadata/image mismatch'
        expected=int(metadata['symbols'][provider],16)
        assert expected==target and target!=original,'integrated C table must use the actual recovered provider'
    offset=64+slot-0x2000000
    assert 64<=offset and offset+4<=len(data),'ROM slot outside actual input image'
    word=struct.pack('<I',expected)
    assert data[offset:offset+4]==word,'compiled input ROM slot differs from its exact provider'
    assert actual==word,'guest ROM slot differs from actual input image'
    return word
