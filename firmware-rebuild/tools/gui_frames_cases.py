"""Ordinary 2bpp outline/frame scenarios and real existing control consumers."""
from pathlib import Path
import collections,hashlib,json,struct
from text_rendering_cases import setup as setup_text,DC,GC,GAL,FONT,TEXT,EXTENT,FRONT,SHADOW,W,U32
from text_cache_dc_cases import prepare as prepare_cache,WIN
NEW_FRAME_FUNCTIONS=('native_gui_Draw3DUpFrame','native_gui_Draw3DDownFrame','native_gui_Draw3DUpThinFrame','native_gui_Draw3DDownThinFrame','native_gui_Draw3DBorder','native_gui_Draw3DControlFrame','native_gui_DrawFlatControlFrameEx','native_gui_MoveTo','native_gui_LineTo','native_gui_Rectangle','native_gui_gal_BitsPerPixel')
CONTROL=0x2706100;BOUNDS=0x2706200;CONTENT=0x2706220;MARK=0x2706240;SCREEN=0x2292a08;ROW=0x229376c
CALLBACKS={GC+100:'native_gui_gc_ClipPoint',GC+104:'native_gui_gc_FillRect',GC+108:'native_gui_fb2_DrawPixel',GC+112:'native_gui_fb2_ReadPixel',GC+116:'native_gui_fb2_DrawHLine',GC+128:'native_gui_fb2_DrawVLine',
    GAL+32:'native_gui_gal_BitsPerPixel',GAL+68:'native_gui_gal_SetClipping',GAL+84:'native_gui_gal_GetFgColor',GAL+88:'native_gui_gal_SetFgColor',GAL+124:'native_gui_gal_FillRect',GAL+152:'native_gui_gal_DrawHLine',GAL+164:'native_gui_gal_DrawVLine',GAL+176:'native_gui_gal_DrawPixel',GAL+180:'native_gui_gal_GetPixel',GAL+188:'native_gui_gal_DrawLine',GAL+192:'native_gui_gal_DrawRect'}

def plan():
    result=[]
    def add(name,args,label,**opts):result.append((name,args,label,opts))
    boxes=[(8,9,58,38),(0,0,20,16),(147,229,170,250)]
    for short in ('Draw3DUpFrame','Draw3DDownFrame','Draw3DUpThinFrame','Draw3DDownThinFrame'):
        for box in boxes:
            for fill in (-1,0,3):add('native_gui_'+short,[DC,*box,fill],short+str(box)+'-'+str(fill))
    for box in boxes:
        for clip in (0,1):add('native_gui_Draw3DBorder',[DC,*box],'border-'+str(box)+'-'+str(clip),clip=clip)
    for up in (0,1):
        for fill in (-1,0,3):
            for box in (boxes[0],(58,38,8,9),boxes[2]):
                for clip in (0,1):add('native_gui_Draw3DControlFrame',[DC,*box,fill,up],'control-'+str((box,fill,up,clip)),clip=clip)
    for radius in (0,1,3):
        for up in (0,1,2):
            for fill in (0,3):
                for box in (boxes[0],boxes[2]):add('native_gui_DrawFlatControlFrameEx',[DC,*box,fill,radius,up],'flat-'+str((box,fill,radius,up)))
    for x,y in ((0,0),(8,9),(159,239)):add('native_gui_MoveTo',[DC,x,y],'move-'+str((x,y)))
    for target in ((5,12),(40,12),(10,5),(10,50),(40,40),(0,0),(159,239),(20,50),(50,20)):
        for clip in (0,1):
            for screen in (False,True):add('native_gui_LineTo',[0 if screen else DC,*target],'line-'+str((target,clip,screen)),clip=clip,screen=screen)
    for box in (boxes[0],(58,38,8,9),boxes[2],(10,10,10,40),(10,10,40,10),(10,10,11,11)):
        for clip in (0,1):
            for optional in (False,True):add('native_gui_Rectangle',[DC,*box],'rectangle-'+str((box,clip,optional)),clip=clip,optional=optional)
    add('native_gui_gal_BitsPerPixel',[GC],'direct-real-SDK-property')
    for screen in (False,True):add('native_gui_GetGDCapability',[0 if screen else DC,5],'actual-capability-consumer-'+str(screen),screen=screen)
    for short,args in [('Draw3DUpFrame',[DC,3,4,24,22,2]),('Draw3DDownFrame',[DC,3,4,24,22,2]),('Draw3DControlFrame',[DC,3,4,24,22,2,1]),('DrawFlatControlFrameEx',[DC,3,4,24,22,2,3,1]),('LineTo',[DC,50,25]),('Rectangle',[DC,3,4,24,22])]:
        for clip in (0,1):add('native_gui_'+short,args,'mapping-'+short+'-'+str(clip),mapping=True,clip=clip,shadow=1,origin=(3,2))
    for name,args in [('native_gui_LineTo',[DC,40,25]),('native_gui_Rectangle',[DC,8,8,50,30]),('native_gui_Draw3DControlFrame',[DC,8,8,50,30,3,1])]:
        for mode in ('visible-current','hidden-window','hidden-host','stale-full','stale-empty','stale-logical'):add(name,args,'cached-'+name+'-'+mode,cache_mode=mode)
    for short in ('DrawFrame','DrawCheck','DrawPressed'):
        for style in (0,1,0x1002):
            for background in (0,3):add('native_gui_button_'+short,[CONTROL,DC,style,BOUNDS,CONTENT,MARK],'button-'+str((short,style,background)),button=True,background=background)
    for transparent in (0,0x20):
        for clip in (0,1):
            for shadow in (0,1):add('native_gui_static_proc',[CONTROL,0xb1,0,0],'static-down-'+str((transparent,clip,shadow)),static=True,style=0x08000008|transparent,clip=clip,shadow=shadow)
    return result

def setup(g,lookup,spec,opts):
    r=g.remote;cache=opts.get('cache_mode')
    if cache:prepare_cache(g,lookup,spec,cache,b'ABC\0',-1)
    else:setup_text(g,lookup,spec,text=b'ABC\0',rectangles=((0,0,160,240),)if not opts.get('clip')else((4,3,33,90),(40,5,160,100)),shadow=opts.get('shadow',0),mapping=opts.get('mapping',False))
    # All pixels, callback words, region nodes and control records are ordinary
    # valid objects; only explicit callback fields receive identity projection.
    r.write(ROW,bytes(140));r.write(0x48230,bytes(16));r.write(0x2292f68,W(*(i%4 for i in range(37))))
    r.write(DC+48,W(2,10,12));r.write(DC+88,W(4))
    if opts.get('origin'):r.write(DC+64,W(*opts['origin']))
    for at,name in CALLBACKS.items():r.write(at,W(lookup[name]if opts.get('optional',True)or at!=GAL+88 else 0))
    r.write(SCREEN,r.read(DC,212))
    if opts.get('button')or opts.get('static'):
        r.write(CONTROL,bytes(256));r.write(CONTROL,W(1|(18<<16)))
        r.write(CONTROL+4,W(0,0,58,38));r.write(CONTROL+20,W(0,0,58,38))
        r.write(CONTROL+36,W(opts.get('style',0x08000000),0x40000000,0))
        r.write(CONTROL+44,W(opts.get('background',3)))
        r.write(CONTROL+112,W(0));r.write(CONTROL+120,W(0))
        r.write(BOUNDS,W(8,9,58,38));r.write(CONTENT,W(10,11,56,36));r.write(MARK,W(10,11,24,24))
        r.write(0x2292590,bytes(12))

def snapshot(g,lookup,opts):
    gc=bytearray(g.remote.read(GC,168));gal=bytearray(g.remote.read(GAL,256))
    for at,name in CALLBACKS.items():
        actual=int.from_bytes(g.remote.read(at,4),'little');expected=lookup[name]if opts.get('optional',True)or at!=GAL+88 else 0
        assert actual==expected,('typed real callback field changed',hex(at),name)
        target=gc if GC<=at<GC+168 else gal;base=GC if target is gc else GAL
        U32(target,at-base,0) # the exact word was checked above; identity only
    data={'DC':g.remote.read(DC,212).hex(),'screen_DC':g.remote.read(SCREEN,212).hex(),'GC_after_exact_callback_identity_checks':gc.hex(),'GAL_after_exact_callback_identity_checks':gal.hex(),
        'pixels':g.remote.read(FRONT,9664).hex(),'shadow_pixels':g.remote.read(SHADOW,9664).hex(),
        'packed_row_state':bytes(g.remote.normalize(ROW,g.remote.read(ROW,140))).hex(),'DMA':bytes(g.remote.normalize(0x48230,g.remote.read(0x48230,16))).hex()}
    if opts.get('cache_mode'):data['valid_Window_ClipState_pool']=g.remote.read(WIN,0x400).hex()
    if opts.get('button')or opts.get('static'):
        data['control_and_rectangles']=g.remote.read(CONTROL,0x400).hex();data['static_globals']=g.remote.read(0x2292590,12).hex()
    return data

def exercise(guests,lookup,out,spec):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);records=[];counts=collections.Counter()
    for name,args,label,opts in plan():
        values=[]
        for i,g in enumerate(guests):
            setup(g,lookup[i],spec,opts);handlers={}
            if opts.get('static'):
                def begin(r,v):return DC,{'outer_GUI_receiver':'BeginPaint','window':v[6]}
                def end(r,v):return 0,{'outer_GUI_receiver':'EndPaint','window':v[6]}
                def default(r,v):return 0,{'outer_GUI_receiver':'DefaultControlProc','args':list(v[6:10])}
                handlers={lookup[i]['native_gui_BeginPaint']:begin,lookup[i]['native_gui_EndPaint']:end,lookup[i]['native_gui_DefaultControlProc']:default}
            answer,events=g.run(lookup[i][name],[a&0xffffffff for a in args],handlers=handlers)
            values.append({'return':answer,'events':events,'state':snapshot(g,lookup[i],opts)})
        if values[1:]!=[values[0],values[0]]:
            (out/'first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,'options':opts,'values':values},indent=2)+'\n',encoding='utf8');raise AssertionError(name+' '+label)
        counts[name]+=1;records.append({'function':name,'label':label,'values':values[0],'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
        if len(records)%20==0:print('Frames actual three-way PASS',len(records),flush=True)
    assert set(NEW_FRAME_FUNCTIONS)<=counts.keys()
    return {'result':'PASS','cases':records,'per_function':dict(counts),'case_count':len(records),'function_calls':len(records),'intentional_differences':[],
        'scope':'Actual frame/outline/GAL/GC/packed/DMA bodies and BPP callback; ordinary valid 2bpp surfaces. Static paint has exactly three declared outer GUI receivers; cached Window/ClipState/pool are valid manually allocated fixtures. No full event loop or physical device claim.'}
