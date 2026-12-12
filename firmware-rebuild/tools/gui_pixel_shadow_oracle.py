from pathlib import Path
import collections,gzip,hashlib,json,random,struct
from test_c_recovery import ROOT,config,STACK,STOP
from gui_pixel_raster_oracle import BASE,SIZE,GC,FB,OUT,SHADOW,FLAG,SHADOW_PTR,READ_WIDTH,ORIGINAL,VOID,word,trace_real

def exercise(guests,lookup,out):
    records=[]
    for label,y,color,shadow,changed,target in [
                ('shadow-alias-pitch-y1',1,1,GC+24-40,GC+24,FB+41),
                ('shadow-alias-FB-pointer',0,3,GC+68,GC+68,FB+3),
                ('shadow-alias-enabled-flag',1,0,FLAG-40,FLAG,FB+40)]:
            results=[]
            for index,g in enumerate(guests):
                raw=bytearray(b'\xa5'*SIZE)
                values=[160,48,160,48,1,2,40,1920,3,0,0,0,0,160,48,4,5,FB]
                for i,v in enumerate(values):struct.pack_into('<I',raw,GC-BASE+4*i,v)
                struct.pack_into('<I',raw,GC-BASE+108,lookup[index]['native_gui_fb2_DrawPixel'])
                struct.pack_into('<I',raw,GC-BASE+112,lookup[index]['native_gui_fb2_ReadPixel'])
                r=g.remote;r.write(BASE,raw);r.write(FLAG,word(1));r.write(SHADOW_PTR,word(shadow));r.write(READ_WIDTH,word(160))
                value,events=trace_real(g,lookup[index]['native_gui_fb2_DrawPixel'],[GC,3,y,color],lookup[index])
                raw=bytearray(r.read(BASE,SIZE))
                for offset,name in [(108,'native_gui_fb2_DrawPixel'),(112,'native_gui_fb2_ReadPixel')]:
                    assert struct.unpack_from('<I',raw,GC-BASE+offset)[0]==lookup[index][name]
                    struct.pack_into('<I',raw,GC-BASE+offset,ORIGINAL[name])
                changed_value=struct.unpack('<I',r.read(changed,4))[0]
                actual=r.read(target,1)[0]
                # x=3 is the low pair. Other six framebuffer bits stay poisoned.
                assert actual==((0xa5&0xfc)|color),(label,hex(target),hex(actual))
                if label=='shadow-alias-pitch-y1':assert changed_value==41
                elif label=='shadow-alias-FB-pointer':assert changed_value==FB+3
                else:assert changed_value==0
                results.append({'return':value,'events':events,'arena':raw.hex(),
                    'globals':[r.read(a,4).hex()for a in [FLAG,SHADOW_PTR,READ_WIDTH]],'changed_field':changed_value,'target_byte':actual})
            assert results[0]==results[1]==results[2],label
            records.append({'label':label,'changed_field':hex(changed),'target_after_reread':hex(target),
                'changed_value':results[0]['changed_field'],'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
    return {"cases":records,"counts":{"native_gui_fb2_DrawPixel":len(records)}}
