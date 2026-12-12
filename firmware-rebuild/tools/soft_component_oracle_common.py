"""Component oracle data/strict architectural invocation; no image loader."""
from soft_oracle_common import *

SURVEY_SHA256 = '7d40353191913a854ae478de4981e1a779df0a8b6ea846d8241dc962eedbb2fd'

def native_survey_rows():
    here=Path(__file__).resolve().parent
    local=here/'fixtures/soft-component-native-cases.json.gz'
    path=local if local.exists()else ROOT/'firmware-rebuild/tests/fixtures/soft-component-native-cases.json.gz'
    assert hashlib.sha256(path.read_bytes()).hexdigest()==SURVEY_SHA256
    with gzip.open(path,'rt',encoding='utf-8')as f:return json.load(f)

def raw_frame(guest,address,before,scratch):
    r=guest.remote;v=list(before);v[15]=0;v[16]=address;v[18]=STACK
    r.write(STACK-scratch,b'\xa5'*(scratch+0x100))
    r.write(STACK,struct.pack('<I',STOP));r.setregs(v)
    response=r.command('c');assert response.startswith(('T05','S05')),response
    after=r.regs();assert after[16]==STOP,('original fallback or unexpected stop',hex(after[16]))
    assert r.read(STACK+4,0xfc)==b'\xa5'*0xfc,'live caller stack modified'
    assert r.read(STACK-scratch,0x200)==b'\xa5'*0x200,'callee stack exceeded guarded bound'
    return after
