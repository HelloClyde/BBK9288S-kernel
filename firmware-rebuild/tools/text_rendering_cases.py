"""Unchanged119 normal-font case source extracted from the actual first PASS."""
from pathlib import Path
import collections,hashlib,json,struct
W=lambda *v:struct.pack('<'+'I'*len(v),*(x&0xffffffff for x in v))
DC=0x2700000;GC=0x2701000;GAL=0x2702000;NODES=0x2703000;FONT=0x2704000;SBC=FONT+0x100;MBC=FONT+0x200;INFO=FONT+0x300;TEXT=0x2705000;EXTENT=0x2706000;XY=EXTENT+0x40;FRONT=0x2710000;SHADOW=0x2714000;PIXELS=9600
U32=lambda b,off,v:struct.pack_into('<I',b,off,v&0xffffffff)

def setup(g,lookup,spec,text=b'AbC 9288S\0',rectangles=((0,0,160,240),),shadow=0,bg=0,fg=3,extra=0,above=0,below=0,mapping=False):
    r=g.remote;r.write(DC,bytes(0x7000));pattern=(b'\x55\xaa\x00\xff'*((PIXELS+64)//4+1))[:PIXELS+64]
    r.write(FRONT,pattern);r.write(SHADOW,pattern)
    r.write(0x2268098,W(FRONT,SHADOW));r.write(0x22932ec,W(shadow));r.write(0x22925bc,W(GAL));r.write(0x23806d4,W(160,240))
    r.write(0x22680a0,b'\x5a'*156);r.write(0x2380488,W(0))
    palette=int(spec['fixed_RAM_objects']['native_gui_system_pixels']['address'],16);colors=[i%4 for i in range(17)];colors[1]=3;colors[15]=0;colors[16]=3;r.write(palette,W(*colors))
    gc=bytearray(168)
    for off,val in enumerate((160,240,160,240,1,2,40,PIXELS,fg,bg,1,0,0,160,240,4,0,FRONT)):U32(gc,off*4,val)
    U32(gc,108,lookup['native_gui_fb2_DrawPixel']);U32(gc,112,lookup['native_gui_fb2_ReadPixel']);r.write(GC,gc)
    gal=bytearray(256)
    for off,value in [(0,GC),(4,1),(8,2),(12,160),(16,240),(20,4),(68,lookup['native_gui_gal_SetClipping']),(84,lookup['native_gui_gal_GetFgColor']),(88,lookup['native_gui_gal_SetFgColor']),(124,lookup['native_gui_gal_FillRect']),(176,lookup['native_gui_gal_DrawPixel']),(180,lookup['native_gui_gal_GetPixel'])]:U32(gal,off,value)
    r.write(GAL,gal)
    r.write(INFO,W(0x2380394,256,8,16,0x209e1d4,4096));r.write(INFO+24,W(0x23803f4,0x5210,16,16,0,0xa4200))
    for address,charset,info in ((SBC,0x2380394,INFO),(MBC,0x23803f4,INFO+24)):
        dev=bytearray(108);U32(dev,88,0x238043c);U32(dev,92,charset);U32(dev,104,info);r.write(address,dev)
    font=bytearray(72);U32(font,56,16);U32(font,64,SBC);U32(font,68,MBC);r.write(FONT,font)
    dc=bytearray(212)
    for off,value in [(0,1),(4,0x83),(16,GC),(20,bg),(24,1),(32,fg),(80,fg),(84,FONT),(100,extra),(104,above),(108,below),(112,int(mapping)),(124,2 if mapping else 1),(128,1),(140,1),(144,1)]:U32(dc,off,value)
    for off,rect in ((64,(0,0,159,239)),(176,(min(x[0]for x in rectangles),min(x[1]for x in rectangles),max(x[2]for x in rectangles),max(x[3]for x in rectangles)))):
        dc[off:off+16]=W(*rect)
    U32(dc,192,NODES);U32(dc,196,NODES+20*(len(rectangles)-1));r.write(DC,dc)
    for i,rect in enumerate(rectangles):r.write(NODES+20*i,W(*rect,NODES+20*(i+1)if i+1<len(rectangles)else 0))
    r.write(TEXT,text+b'\0'*8);r.write(EXTENT,b'\x99'*80);r.write(XY,W(10,12))

def snapshot(g,lookup,actual_fill=False):
    gc=bytearray(g.remote.read(GC,168))
    methods=((108,'native_gui_fb2_DrawPixel'),(112,'native_gui_fb2_ReadPixel'))
    if actual_fill:methods=methods+((104,'native_gui_gc_FillRect'),(116,'native_gui_fb2_DrawHLine'))
    for off,name in methods:
        assert struct.unpack_from('<I',gc,off)[0]==lookup[name];U32(gc,off,0)
    return {'DC':g.remote.read(DC,212).hex(),'GC_nonfunction_fields':gc.hex(),'extent_xy':g.remote.read(EXTENT,80).hex(),
      'pixels':g.remote.read(FRONT,PIXELS+64).hex(),'shadow_pixels':g.remote.read(SHADOW,PIXELS+64).hex(),'glyph_work':g.remote.read(0x22680a0,156).hex()}


NEW_FONT_FUNCTIONS=('native_gui_text_BlitGlyph', 'native_gui_text_DrawGlyph', 'native_gui_text_StartString', 'native_gui_text_DrawString', 'native_gui_text_CharAdvance', 'native_gui_text_Measure', 'native_gui_TextOutLen', 'native_gui_text_RawCharWidth', 'native_gui_text_RawStringWidth', 'native_gui_text_RawWidth', 'native_gui_text_RawHeight', 'native_gui_text_RawSize', 'native_gui_text_RawDescent', 'native_gui_text_RawBitmapSize', 'native_gui_text_RawMaxBitmapSize', 'native_gui_text_RawBitmap', 'native_gui_text_CharacterVariant', 'native_gui_text_ISOCharLength', 'native_gui_text_ISOCharOffset', 'native_gui_text_ISOCharCount', 'native_gui_text_GB2312CharLength', 'native_gui_text_GB2312CharOffset', 'native_gui_text_DBCSCharCount', 'native_gui_text_GBKCharLength', 'native_gui_text_GBKCharOffset')

def exercise(guests,lookup,out,spec):
    OUT=Path(out);OUT.mkdir(parents=True,exist_ok=True)
    functions={f['name']:f for f in spec['functions']}
    subjects=set(NEW_FONT_FUNCTIONS);records=[];counts=collections.Counter()
    def case(name,args,label,**options):
        values=[]
        for i,g in enumerate(guests):
            setup(g,lookup[i],spec,**options)
            handlers={}
            actual_fill=name=='native_time_PaintTimeFields' and 'native_gui_FillBox' in functions
            if actual_fill:
                # These are genuine GC methods required by the newly executed
                # FillBox -> GAL -> GC -> packed-row path, not handlers.
                g.remote.write(GC+104,W(lookup[i]['native_gui_gc_FillRect']))
                g.remote.write(GC+116,W(lookup[i]['native_gui_fb2_DrawHLine']))
            if name=='native_time_PaintTimeFields':
                g.remote.write(0x2306ffc,W(2026,12,11,13,47,0)+bytes([255,255,0,0])+struct.pack('<4h',0,0,0,0))
                if not actual_fill:
                    address=int(spec['imports']['time_backend_FillBox'],16)
                    assert not any(int(f['start'],16)<=address<int(f['end'],16)for f in spec['functions'])
                    def fill_boundary(remote,regs):return 0,{'unrecovered_boundary':'FillBox','args':regs[6:10]+[struct.unpack('<I',remote.read(regs[18]+4,4))[0]]}
                    handlers[address]=fill_boundary
            value,events=g.run(lookup[i][name],[v&0xffffffff for v in args],handlers=handlers)
            values.append({'return':value,'events':events,'memory':snapshot(g,lookup[i],actual_fill=actual_fill)})
        if values[1:]!=[values[0],values[0]]:
            (OUT/'first-difference.json').write_text(json.dumps({'name':name,'args':args,'label':label,'options':{k:v.hex()if isinstance(v,bytes)else v for k,v in options.items()},'values':values},indent=2)+'\n')
            raise AssertionError(name+' '+label+'; first-difference.json')
        counts[name]+=1;records.append({'function':name,'label':label,'values':values[0],'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
        if len(records)%20==0:print('Text normal three-way PASS',len(records),flush=True)
    direct=[('ISOCharLength',[TEXT,1]),('ISOCharOffset',[TEXT]),('ISOCharCount',[TEXT,3]),('GB2312CharLength',[TEXT,2]),('GB2312CharOffset',[TEXT]),('DBCSCharCount',[TEXT,4]),('GBKCharLength',[TEXT,2]),('GBKCharOffset',[TEXT]),('CharacterVariant',[TEXT])]
    for name,args in direct:case('native_gui_text_'+name,args,'direct-SDK-charset',text=b'\xd6\xd0\xce\xc4\0'if name.startswith(('GB','DB','Character'))else b'ABC\0')
    for device,label,text,n in [(SBC,'ASCII',b'A\0',1),(MBC,'ROM-Chinese',b'\xd6\xd0\0',2)]:
        for name,args in [('RawCharWidth',[FONT,device,TEXT,n]),('RawStringWidth',[FONT,device,TEXT,n,1]),('RawWidth',[FONT,device]),('RawHeight',[FONT,device]),('RawSize',[FONT,device,16]),('RawDescent',[FONT,device]),('RawBitmapSize',[FONT,device,TEXT,n]),('RawMaxBitmapSize',[FONT,device]),('RawBitmap',[FONT,device,TEXT,n]),('CharAdvance',[FONT,device,TEXT,n,16])]:case('native_gui_text_'+name,args,'direct-'+label,text=text)
    case('native_gui_text_StartString',[FONT],'direct-reset')
    case('native_gui_text_BlitGlyph',[GC,10,12,8,16,0,3,0x209e5e4],'direct-raw-bitmap')
    case('native_gui_text_DrawGlyph',[DC,FONT,SBC,XY,XY+4,16,0,TEXT,1],'direct-char')
    case('native_gui_text_DrawString',[DC,10,12,TEXT,-0x0+10],'direct-string',text=b'Hello 9288S\0')
    case('native_gui_text_Measure',[DC,FONT,TEXT,10,EXTENT],'direct-measure',text=b'Hello 9288S\0')
    texts=[b'A\0',b'Hello 9288S\0',b'2026-12-11 13:47\0',b'\xd6\xd0\xce\xc4\0',b'Now \xd6\xd0!\0']
    for text in texts:
        for length in (-1,0,len(text)-1):
            for x in (0,1,3,7):case('native_gui_TextOutLen',[DC,x,5,TEXT,length],f'text-{text.hex()}-{length}-x{x}',text=text)
    for rects in [((4,0,160,240),),((10,5,45,25),),((0,0,20,40),(30,0,80,40))]:
        for x in (0,9,19):
            for shadow in (0,1):case('native_gui_TextOutLen',[DC,x,5,TEXT,-1],f'clip-{rects}-{x}-{shadow}',rectangles=rects,shadow=shadow,text=b'AB\xd6\xd0\xce\xc4\0')
    for bg,fg in ((0,1),(1,3),(2,0),(3,2)):
        case('native_gui_TextOutLen',[DC,7,13,TEXT,-1],f'colors-{bg}-{fg}',bg=bg,fg=fg,shadow=1,text=b'Colors \xd6\xd0\0')
    case('native_gui_TextOutLen',[DC,3,12,TEXT,-1],'character-and-line-extra',extra=2,above=2,below=1)
    case('native_gui_TextOutLen',[DC,3,12,TEXT,-1],'valid-logical-mapping',mapping=True)
    missing=subjects-set(counts);assert not missing,missing
    actual_fill='native_gui_FillBox' in functions
    case('native_time_PaintTimeFields',[DC,10,12,24],'actual-Time-text-formatter-and-FillBox' if actual_fill else 'actual-Time-text-and-formatter-FillBox-boundary')

    assert len(records)==sum(counts.values())==119
    return {'result':'PASS_NORMAL_TEXT_RAWFONT_CHARSET_PIXELS_THREE_WAY','cases':records,'per_function':dict(counts),'case_count':len(records),'function_calls':sum(counts.values()),'intentional_differences':[],
      'Time_FillBox_actual_body_executed':actual_fill,'Time_FillBox_boundary_stubbed':not actual_fill,
      'historical_first118_input_and_raw_comparison_preserved':True,
      'Time_input_delta':['GC+104 actual GC FillRect','GC+116 actual FB2 DrawHLine'] if actual_fill else []}
