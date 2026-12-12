"""Normal rectangle-layout/charset cases, using the original ROM glyph bytes."""
from pathlib import Path
import collections,hashlib,json,struct
from text_rendering_cases import setup,snapshot,DC,GC,GAL,FONT,SBC,MBC,TEXT,EXTENT,W,U32
from text_cache_dc_cases import prepare as prepare_cache,EntryProbe,WIN

RECT=EXTENT;OUT=EXTENT+16;CONTROL=EXTENT+0x100;SCREEN=0x2292a08
STATIC_REAL_C=('native_gui_internal_ControlByKind','native_gui_GetClientRect','native_gui_GetWindowStyle','native_gui_GetWindowCaption','native_gui_GetWindowBkColor','native_gui_SelectFont','native_gui_GetSysPixelIndex','native_gui_SetBkColor','native_gui_SetTextColor','native_gui_SetBkMode')
STATIC_OUTER=('native_gui_BeginPaint','native_gui_EndPaint','native_gui_DefaultControlProc')
NEW_DRAW_FUNCTIONS=('native_gui_DrawTextEx','native_gui_text_FindByte','native_gui_text_RenderLine',
 'native_gui_text_WordWidth','native_gui_text_FitLine','native_gui_text_ISOSubstring',
 'native_gui_text_ISOPosition','native_gui_text_ISONextWord','native_gui_text_DBCSNextWord',
 'native_gui_text_GB2312Substring','native_gui_text_GB2312Position',
 'native_gui_text_GBKSubstring','native_gui_text_GBKPosition')

def plan():
    cases=[]
    def add(name,args,label,text=b'Alpha beta\0',rect=(4,6,148,90),**options):
        cases.append((name,args,label,text,rect,options))
    for charset in ('ISO','GB2312','GBK'):
        for suffix in ('Substring','Position'):
            for text,length in [(b'Alpha beta\0',10),(b'\xd6\xd0\xce\xc4\0',4),(b'AB\xd6\xd0CD\0',8)]:
                add('native_gui_text_'+charset+suffix,[TEXT,length],charset+suffix+'-'+text.hex(),text=text)
    for name in ('ISONextWord','DBCSNextWord'):
        for text,length in [(b'Alpha beta\0',10),(b'abc  \tEND\0',9),(b'\xd6\xd0\xce\xc4\0',4),(b'  next\0',6)]:
            add('native_gui_text_'+name,[TEXT,length,OUT],name+'-'+text.hex(),text=text)
    for n,needle in [(1,9),(3,9),(7,9),(7,88)]:
        add('native_gui_text_FindByte',[TEXT,n,needle],f'find-{n}-{needle}',text=b'A\tBC\tDE\0')
    for text,n in [(b'Alpha beta\0',10),(b'\xd6\xd0\xce\xc4 AB\0',7),(b'AB\xd6\xd0\0',4)]:
        add('native_gui_text_WordWidth',[DC,TEXT,n,OUT],'word-'+text.hex(),text=text,extra=1)
    for text,n in [(b'One two three\0',13),(b'A\tBC\0',4),(b'\xd6\xd0\xce\xc4 AB\0',7),(b'AB\nCD\0',5)]:
        for flags in (0,0x10,0x20,0x40,0x50):
            for width in (24,80):
                add('native_gui_text_FitLine',[DC,TEXT,n,32,width,flags,OUT],f'fit-{text.hex()}-{width}-{flags}',text=text)
    for text,n in [(b'ABC\0',3),(b'A\tBC\0',4),(b'\xd6\xd0\xce\xc4\0',4)]:
        for flags in (0,0x40):
            for shadow in (0,1):
                add('native_gui_text_RenderLine',[DC,TEXT,n,5,7,RECT,flags,32],f'render-{text.hex()}-{flags}-{shadow}',text=text,rect=(5,7,60,32),shadow=shadow)
    samples=[(b'ABC\0',(1,3)),(b'One two three\0',(3,13)),(b'AB\nCD\rEF\0',(5,8)),
             (b'AB\tCD\0',(2,5)),(b'\xd6\xd0\xce\xc4\0',(2,4)),(b'Now \xd6\xd0!\0',(4,7))]
    for text,lengths in samples:
        for n in (-1,*lengths):
            for flags in (0,1,2,0x10,0x11,0x12,0x20,0x24,0x28,0x50,0x60,0x400,0x410):
                add('native_gui_DrawTextEx',[DC,TEXT,n,RECT,0,flags],f'draw-{text.hex()}-{n}-{flags}',text=text,rect=(5,7,90,70))
    for width in (16,31,80):
        for indent in (3,40):
            for flags in (0x10,0x410):
                add('native_gui_DrawTextEx',[DC,TEXT,-1,RECT,indent,flags],f'indent-{width}-{indent}-{flags}',text=b'One two three\0',rect=(4,6,4+width,80))
    for rects in [((8,4,40,30),),((0,0,20,40),(30,0,90,40))]:
        for flags in (0,0x100,0x40,0x60080):
            add('native_gui_DrawTextEx',[DC,TEXT,-1,RECT,2,flags],f'clip-{rects}-{flags}',text=b'AB\t\xd6\xd0\0',rectangles=rects,shadow=1)
    for mapping in (False,True):
        for flags in (0,0x20,0x400,0x410):
            add('native_gui_DrawTextEx',[DC,TEXT,-1,RECT,0,flags],f'mapping-{mapping}-{flags}',text=b'AB \xd6\xd0\0',extra=2,above=1,below=2,mapping=mapping)
    for style in (0,1,2,0x102,0x202,0x302,0x402,0x802,0xc02,0x2000):
        add('native_gui_button_CalcTextRect',[CONTROL,DC,style,RECT,OUT],f'actual-button-calc-{style}',text=b'One \xd6\xd0 two\0',rect=(3,5,90,68))
    for mode in ('visible-current','hidden-window','hidden-host','stale-full','stale-empty','stale-logical'):
        for text in (b'AB 12\0',b'\xd6\xd0AB\0'):
            for flags in (0,0x20):
                add('native_gui_DrawTextEx',[DC,TEXT,-1,RECT,0,flags],f'cached-{mode}-{text.hex()}-{flags}',text=text,rect=(12,8,90,70),cache_mode=mode)
    for kind in (0,1,2,12):
        for transparent in (0,0x20):
            for text in (b'Label \xd6\xd0\0',b'A\tBC\0'):
                add('native_gui_static_proc',[CONTROL,0xb1,0,0],f'actual-static-{kind}-{transparent}-{text.hex()}',text=text,static_style=0x08000000|kind|transparent)
    for x,y in ((0,0),(153,2),(3,232),(153,232)):
        for text in (b'ABC\0',b'\xd6\xd0\xce\xc4\0'):
            for flags in (0,0x20,0x100):
                add('native_gui_DrawTextEx',[DC,TEXT,-1,RECT,0,flags],f'edge-{x}-{y}-{text.hex()}-{flags}',text=text,rect=(x,y,x+32,y+20),shadow=1)
    return cases

def exercise(guests,lookup,out,spec):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);records=[];counts=collections.Counter();entry_records=[]
    for name,args,label,text,rectangle,options in plan():
        values=[];case_entries=[]
        for i,g in enumerate(guests):
            settings=dict(options);cache_mode=settings.pop('cache_mode',None);static_style=settings.pop('static_style',None)
            if cache_mode:prepare_cache(g,lookup[i],spec,cache_mode,text,-1)
            else:setup(g,lookup[i],spec,text=text,**settings)
            g.remote.write(RECT,W(*rectangle));g.remote.write(OUT,b'\xa7'*16)
            if static_style is not None:
                g.remote.write(CONTROL,W(1|(18<<16)))
                g.remote.write(CONTROL+4,W(0,0,90,60));g.remote.write(CONTROL+20,W(0,0,90,60))
                g.remote.write(CONTROL+36,W(static_style,0x40000000,0));g.remote.write(CONTROL+112,W(FONT))
                g.remote.write(0x2292590,bytes(12))
            g.remote.write(CONTROL+120,W(TEXT));g.remote.write(DC+88,W(4))
            # Use the same valid font/DC fixture for both handle kinds.
            g.remote.write(SCREEN,g.remote.read(DC,212))
            base=g.remote
            if cache_mode:
                target=lookup[i]['native_gui_internal_RefreshDCClip'];assert base.command(f'Z0,{target:x},2')=='OK'
                probe=EntryProbe(base,target);g.remote=probe
            handlers={}
            if static_style is not None:
                def begin(remote,regs):return DC,{'outer_GUI_receiver':'BeginPaint','window':regs[6]}
                def end(remote,regs):return 0,{'outer_GUI_receiver':'EndPaint','window':regs[6],'DC':regs[7]}
                def default(remote,regs):return 0,{'outer_GUI_receiver':'DefaultControlProc','args':list(regs[6:10])}
                handlers={lookup[i]['native_gui_BeginPaint']:begin,lookup[i]['native_gui_EndPaint']:end,lookup[i]['native_gui_DefaultControlProc']:default}
            try:value,events=g.run(lookup[i][name],[v&0xffffffff for v in args],handlers=handlers)
            finally:
                if cache_mode:g.remote=base;assert base.command(f'z0,{target:x},2')=='OK'
            if cache_mode:
                assert len(probe.entries)==1,(label,i,len(probe.entries));case_entries.append({'implementation':i,'entries':probe.entries})
            data=snapshot(g,lookup[i]);data['screen_DC']=g.remote.read(SCREEN,212).hex()
            if cache_mode:data['window_ClipState_pool']=g.remote.read(WIN,0x400).hex()
            if static_style is not None:
                data['static_globals']=g.remote.read(0x2292590,12).hex();data['static_control']=g.remote.read(CONTROL,256).hex()
            values.append({'return':value,'events':events,'memory':data})
        if values[1:]!=[values[0],values[0]]:
            (out/'first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,'text':text.hex(),'rectangle':rectangle,'options':options,'values':values},indent=2)+'\n',encoding='utf8')
            raise AssertionError(name+' '+label+'; first-difference.json')
        digest=hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()
        records.append({'function':name,'label':label,'digest':digest,'values':values[0]});counts[name]+=1
        if case_entries:entry_records.append({'label':label,'guests':case_entries})
        if len(records)%25==0:print('DrawTextEx normal three-way PASS',len(records),flush=True)
    assert set(NEW_DRAW_FUNCTIONS)<=counts.keys()
    (out/'actual-cached-DC-refresh-entry-steps.json').write_text(json.dumps(entry_records,indent=2)+'\n',encoding='utf8')
    return {'result':'PASS','cases':records,'per_function':dict(counts),'case_count':len(records),
            'function_calls':sum(counts.values()),'intentional_differences':[],
            'static_paint_outer_GUI_receivers':['BeginPaint','EndPaint','DefaultControlProc'],'full_GUI_event_loop_claimed':False,
            'scope':'Actual DrawTextEx/Font25/GAL/packed-pixel bodies; original ROM font bytes and exact typed initialized fields. Normal allocated ASCII/GBK strings, layout and pixels; separate empty-input behavior is not counted here.'}
