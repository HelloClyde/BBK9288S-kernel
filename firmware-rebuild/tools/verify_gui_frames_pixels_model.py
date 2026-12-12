"""Independent packed-pixel model for a documented native thin-frame example.
No recovered function, guest, or implementation helper is imported.
"""
from pathlib import Path
import argparse,gzip,hashlib,json,struct
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--cases',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
r=next(r for r in json.loads(gzip.decompress(a.cases.read_bytes()))if r['label']=='Draw3DUpThinFrame(8, 9, 58, 38)-3')
initial=(bytes.fromhex('55aa00ff')*2416)[:9664];expected=bytearray(initial)
def pixel(x,y,color):
    at=y*40+x//4;shift=2*(3-(x%4));expected[at]=(expected[at]&~(3<<shift))|((color&3)<<shift)
def horizontal(x0,x1,y,color):
    for x in range(x0,x1+1):pixel(x,y,color)
def vertical(x,y0,y1,color):
    for y in range(y0,y1+1):pixel(x,y,color)
# Native palette31=3 draws bottom/right; palette29=1 subsequently draws
# left/top. Fill starts one pixel inward but its native width/height subtract2.
horizontal(8,58,38,3);vertical(58,9,38,3)
vertical(8,9,38,1);horizontal(8,58,9,1)
for y in range(10,37):
    for x in range(9,57):pixel(x,y,3)
state=r['values']['state'];assert bytes.fromhex(state['pixels'])==expected
assert bytes.fromhex(state['shadow_pixels'])==initial
DC=bytes.fromhex(state['DC']);assert struct.unpack_from('<III',DC,48)==(1,58,9)
assert struct.unpack_from('<I',DC,32)[0]==3
proof={'result':'PASS_INDEPENDENT_THIN_FRAME_FULL_PACKED_PIXEL_AND_STATE_MODEL','label':r['label'],'cases':str(a.cases),'pixel_bytes':9664,'shadow_bytes':9664,'pixel_SHA256':hashlib.sha256(expected).hexdigest(),'DC_pen_and_logical_position':[1,58,9],'DC_brush':3,'new_VM_cases_counted':0}
a.out.write_text(json.dumps(proof,indent=2)+'\n',encoding='utf8');print(json.dumps(proof,indent=2))
