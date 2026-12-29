"""Normal font object lifetimes with the actual heap, ROS and text providers."""
from pathlib import Path
import collections,gzip,hashlib,json,struct
from text_rendering_cases import setup as text_setup,snapshot as text_snapshot,DC,TEXT,FONT,FRONT,SHADOW,W
from console_state import prepare as prepare_console,snapshot as console_snapshot,assert_font_log

HEAP=0x2720000;HEAP_SIZE=0x10000;INPUT=0x2708000;OUTPUT=0x2709000
FONT_FUNCTIONS=('native_gui_font_Create','native_gui_CreateLogFontIndirect','native_gui_CreateLogFont','native_gui_DestroyLogFont','native_gui_SetHdcFont','native_gui_font_ISOMatches','native_gui_font_GBKMatches','native_gui_font_FindCharset','native_gui_font_RegisterSBC','native_gui_font_RegisterMBC','native_gui_font_MatchSBC','native_gui_font_MatchMBC','native_gui_font_Type','native_gui_font_NameType','native_gui_font_Family','native_gui_font_ParseStyle','native_gui_font_ParseNameStyle','native_gui_font_NameWidth','native_gui_font_NameHeight','native_gui_font_Charset','native_gui_font_CompatibleCharset','native_gui_font_InitRawFonts','native_gui_font_SetDefaultCharset','native_gui_font_Atoi','native_gui_font_Abs','native_gui_font_Strtol')
DRAW_EXTRA_RAM_FIELDS=frozenset((0x23803b8,0x23803bc,0x23803c0,0x23803e4,0x23803e8,0x23803ec,0x23803f0,0x2380418,0x238041c,0x2380420))
W32=lambda r,a:struct.unpack('<I',r.read(a,4))[0]

def initialize(g,lookup,spec,*,fonts=True):
    from initialized_data_state import run_initialized_data
    r=g.remote;run_initialized_data(g,lookup,spec,g.initialized_data_module,g.implementation)
    prepare_console(r)
    for row in spec['ROM_font_operation_slots']+spec['ROM_font_lifecycle_slots']:
        at=int(row['initialized_RAM_address'],16);value=lookup[row['provider']]
        assert W32(r,at)==value,('exact typed field',hex(at),hex(W32(r,at)),hex(value))
    r.write(HEAP,b'\x6a'*HEAP_SIZE);r.write(INPUT,bytes(0x2000));r.write(0x22930a0,bytes(76))
    r.write(0x2319a00,bytes(0xd00));r.write(0x2319df8,W(INPUT+0x1000));r.write(0x2319e00,b'\0\0')
    for sem in (0x2319ed0,0x2319ef4):r.write(sem,W(sem,sem)+b'\x01\x01\0\0')
    r.write((int(spec['fixed_RAM_objects']['native_boot_ram_storage']['address'],16)+16 if 'native_boot_ram_storage'in spec.get('fixed_RAM_objects',{})else int(spec['bindings']['native_fs_initialized'],16)),W(0));r.write(0x2268278,W(0))
    value,_=g.run(lookup['native_heap_init'],[HEAP+0x100,HEAP+HEAP_SIZE-0x100]);assert value==0
    text_setup(g,lookup,spec,text=b'ASCII \xd6\xd0\xce\xc4\0')
    if fonts:
        value,events=g.run(lookup['native_gui_font_InitRawFonts'],[])
        assert value==1 and not events;assert_font_log(r)
        assert W32(r,0x2380434)==12 and W32(r,0x2380438)==3
        assert W32(r,0x2380488)==0,'actual unmounted FS result must be null'

def snapshot(g,lookup,spec):
    r=g.remote;records=bytearray(r.read(0x2380394,0x170))
    for row in spec['ROM_font_operation_slots']+spec['ROM_font_lifecycle_slots']:
        at=int(row['initialized_RAM_address'],16);assert W32(r,at)==lookup[row['provider']]
        # Preserve the frozen107 raw schema: the previous22 fields used zero;
        # these ten additional callback fields formerly held factory
        # addresses. Verify each actual target above, then canonicalize only
        # its proven pointer identity to that original address.
        canonical=int(row['original_target'],16)if at in DRAW_EXTRA_RAM_FIELDS else 0
        struct.pack_into('<I',records,at-0x2380394,canonical)
    return {'font_globals_and_typed_nonfunction_fields':records.hex(),'system_logfont_and_defaults':r.read(0x22930a0,76).hex(),
        'selected_font_globals':r.read(0x23806e0,8).hex(),'heap_globals':r.read(0x231a790,20).hex(),'whole_private_heap':r.read(HEAP,HEAP_SIZE).hex(),
        'heap_FS_semaphores':r.read(0x2319ed0,12).hex()+r.read(0x2319ef4,12).hex(),'runtime_errno':W32(r,0x2268278),
      'output':r.read(OUTPUT,256).hex(),'graphics':text_snapshot(g,lookup),'actual_console':console_snapshot(r)}

def put(r,address,value):r.write(address,value+b'\0');return address

def create(g,lookup,*,family=b'song',charset=b'GBK',size=16,style=b'rrncnn',indirect=False):
    r=g.remote;typeptr=put(r,INPUT,b'rbf');family_ptr=put(r,INPUT+32,family);charset_ptr=put(r,INPUT+64,charset)
    args=[typeptr,family_ptr,charset_ptr,*style,size,0]
    value,_=g.run(lookup['native_gui_CreateLogFont'],args);assert value
    if indirect:
        copy,_=g.run(lookup['native_gui_CreateLogFontIndirect'],[value]);assert copy
        g.run(lookup['native_gui_DestroyLogFont'],[value]);value=copy
    return value

def exercise(guests,lookup,out,spec):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);records=[];counts=collections.Counter()
    def case(label,subject,action,*,initial_fonts=True):
        values=[]
        for i,g in enumerate(guests):
            initialize(g,lookup[i],spec,fonts=initial_fonts)
            value=action(g,lookup[i],i)
            values.append({'value':value,'memory':snapshot(g,lookup[i],spec)})
        if values[1:]!=[values[0],values[0]]:
            (out/'first-difference.json').write_text(json.dumps({'label':label,'subject':subject,'values':values},indent=2)+'\n')
            raise AssertionError(label+' '+subject+'; first-difference.json')
        counts[subject]+=1;records.append({'function':subject,'label':label,'values':values[0],'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
        print('Font lifecycle normal three-way PASS',len(records),label,flush=True)
    def invoke(name,args):
        def action(g,n,i):
            result=g.run(n[name],[x&0xffffffff for x in args])
            if name=='native_gui_font_InitRawFonts':assert_font_log(g.remote)
            return result
        return action
    case('actual-initialized-data-to-15-devfonts','native_gui_font_InitRawFonts',invoke('native_gui_font_InitRawFonts',[]),initial_fonts=False)
    for charset in (b'ISO8859-1',b'iso8859-1',b'GBK',b'gbk'):
        for subject in ('native_gui_font_ISOMatches','native_gui_font_GBKMatches','native_gui_font_FindCharset'):
            def action(g,n,i,subject=subject,charset=charset):put(g.remote,INPUT,charset);return g.run(n[subject],[INPUT])
            case(subject+'-'+charset.decode(),subject,action)
    for style in (b'rrncnn',b'brncnn',b'rincnn',b'bincnn',b'rrncun',b'rrncns',b'r*****'):
        def action(g,n,i,style=style):put(g.remote,INPUT,style);return g.run(n['native_gui_font_ParseStyle'],[INPUT])
        case('valid-style-'+style.decode(),'native_gui_font_ParseStyle',action)
    fontnames=(b'rbf-song-rrncnn-8-16-ISO8859-1',b'rbf-bsong-brncnn-16-16-GBK',b'rbf-ibsong-bincnn-24-24-GBK,ISO8859-1')
    for name in fontnames:
        for subject in ('native_gui_font_NameType','native_gui_font_Family','native_gui_font_ParseNameStyle','native_gui_font_NameWidth','native_gui_font_NameHeight','native_gui_font_Charset','native_gui_font_CompatibleCharset'):
            def action(g,n,i,name=name,subject=subject):
                put(g.remote,INPUT,name);args=[INPUT,OUTPUT]if subject in ('native_gui_font_Family','native_gui_font_Charset','native_gui_font_CompatibleCharset')else[INPUT]
                return g.run(n[subject],args)
            case(subject+'-'+name.decode(),subject,action)
    for font_type in (b'rbf',b'vbf',b'all'):
        def action(g,n,i,font_type=font_type):put(g.remote,INPUT,font_type);return g.run(n['native_gui_font_Type'],[INPUT])
        case('type-'+font_type.decode(),'native_gui_font_Type',action)
    for text in (b'0',b'8',b'12',b'16',b'24',b'  256',b'-16'):
        for subject in ('native_gui_font_Atoi','native_gui_font_Strtol'):
            def action(g,n,i,text=text,subject=subject):put(g.remote,INPUT,text);return g.run(n[subject],[INPUT,OUTPUT,10]if subject.endswith('Strtol')else[INPUT])
            case(subject+'-'+text.decode(),subject,action)
    for value in (-24,0,16):case('abs-'+str(value),'native_gui_font_Abs',invoke('native_gui_font_Abs',[value]))
    for charset in (b'ISO8859-1',b'GBK'):
        def action(g,n,i,charset=charset):put(g.remote,INPUT,charset);return g.run(n['native_gui_font_SetDefaultCharset'],[INPUT])
        case('default-'+charset.decode(),'native_gui_font_SetDefaultCharset',action)
    def logical_input(r,size,charset=b'GBK'):
        block=bytearray(72);block[0:4]=b'rbf\0';block[16:21]=b'song\0';block[32:32+len(charset)+1]=charset+b'\0';struct.pack_into('<I',block,56,size);r.write(INPUT,block)
    for size in (12,16,24):
        for subject in ('native_gui_font_MatchSBC','native_gui_font_MatchMBC'):
            def action(g,n,i,size=size,subject=subject):logical_input(g.remote,size);return g.run(n[subject],[INPUT])
            case(subject+'-'+str(size),subject,action)
    for subject,mbc in [('native_gui_font_RegisterSBC',False),('native_gui_font_RegisterMBC',True)]:
        def action(g,n,i,subject=subject,mbc=mbc):
            r=g.remote;table=W32(r,0x2380484);record=r.read(table+(12 if mbc else 0)*108,108);r.write(OUTPUT,record)
            return g.run(n[subject],[OUTPUT])
        case('append-valid-device-'+subject,subject,action)
    for size in (12,16,24):
        for subject in ('native_gui_font_Create','native_gui_CreateLogFont','native_gui_CreateLogFontIndirect'):
            def action(g,n,i,size=size,subject=subject):
                r=g.remote
                if subject.endswith('Indirect'):
                    logical_input(r,size);return g.run(n[subject],[INPUT])
                typeptr=put(r,INPUT,b'rbf');family=put(r,INPUT+32,b'song');charset=put(r,INPUT+64,b'GBK')
                args=[typeptr,family,charset,0,size,0]if subject=='native_gui_font_Create'else[typeptr,family,charset,*b'rrncnn',size,0]
                return g.run(n[subject],args)
            case('actual-object-'+subject+'-'+str(size),subject,action)
    def destroy_action(g,n,i):font=create(g,n);return g.run(n['native_gui_DestroyLogFont'],[font])
    case('actual-create-then-destroy','native_gui_DestroyLogFont',destroy_action)
    for index in range(12):
        def action(g,n,i,index=index):return g.run(n['native_gui_SetHdcFont'],[DC,index])
        case('SetHdcFont-missing-external-file-index-'+str(index),'native_gui_SetHdcFont',action)
    for family in (b'song',b'bsong',b'isong',b'ibsong'):
        for shadow in (0,1):
            def action(g,n,i,family=family,shadow=shadow):
                r=g.remote;font=create(g,n,family=family);old,_=g.run(n['native_gui_SelectFont'],[DC,font]);r.write(0x22932ec,W(shadow))
                length,events=g.run(n['native_gui_TextOutLen'],[DC,3,7,TEXT,0xffffffff]);before=text_snapshot(g,n)
                restored,_=g.run(n['native_gui_SelectFont'],[DC,old]);assert restored==font
                destroyed,trace=g.run(n['native_gui_DestroyLogFont'],[font])
                return {'length':length,'draw_events':events,'selected_then_restored':True,'font':font,'old':old,'drawing':before,'destroy_return':destroyed,'destroy_events':trace}
            case('create-select-draw-restore-destroy-'+family.decode()+'-shadow'+str(shadow),'native_gui_TextOutLen',action)
    assert set(FONT_FUNCTIONS)<=counts.keys(),sorted(set(FONT_FUNCTIONS)-counts.keys())
    return {'result':'PASS_NORMAL_FONT_LIFECYCLE_THREE_WAY','cases':records,'case_count':len(records),'function_calls':sum(counts.values()),'per_function':dict(counts),'intentional_differences':[]}

def exercise_builtin_variants(guests,lookup,out,spec):
    """Six additional valid SDK uses; original101 remains a separate exercise."""
    out=Path(out);out.mkdir(parents=True,exist_ok=True);records=[];counts=collections.Counter()
    def case(label,subject,action):
        values=[]
        for i,g in enumerate(guests):
            initialize(g,lookup[i],spec);value=action(g,lookup[i]);values.append({'value':value,'memory':snapshot(g,lookup[i],spec)})
        if values[1:]!=[values[0],values[0]]:
            (out/'first-difference.json').write_text(json.dumps({'label':label,'subject':subject,'values':values},indent=2)+'\n');raise AssertionError(label)
        counts[subject]+=1;records.append({'function':subject,'label':label,'values':values[0],'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
    for charset,style,label,null_type in [(b'ISO8859-1',b'rrncnn','ASCII-only-SBC-object',False),(b'GBK',b'rrncnn','SDK-null-type-default',True),(b'GBK',b'brncnn','SDK-bold-style',False),(b'GBK',b'rincnn','SDK-italic-style',False)]:
        def action(g,n,charset=charset,style=style,null_type=null_type):
            r=g.remote;typeptr=put(r,INPUT,b'rbf');family=put(r,INPUT+32,b'song');chars=put(r,INPUT+64,charset)
            font,events=g.run(n['native_gui_CreateLogFont'],[0 if null_type else typeptr,family,chars,*style,16,0]);assert font
            r.write(TEXT,b'ASCII 9288S\0'if charset==b'ISO8859-1'else b'Ab \xd6\xd0\xce\xc4\0')
            old,_=g.run(n['native_gui_SelectFont'],[DC,font]);length,draw=g.run(n['native_gui_TextOutLen'],[DC,3,7,TEXT,0xffffffff]);pixels=text_snapshot(g,n)
            restored,_=g.run(n['native_gui_SelectFont'],[DC,old]);assert restored==font
            g.run(n['native_gui_DestroyLogFont'],[font])
            return {'font':font,'create_events':events,'length':length,'draw_events':draw,'drawing':pixels,'font_restored_and_destroyed':True}
        case(label,'native_gui_CreateLogFont',action)
    def system_font(g,n):
        value,events=g.run(n['native_gui_GetSystemFont'],[]);assert value==0x22930a0;return value,events
    case('actual-SDK-GetSystemFont','native_gui_GetSystemFont',system_font)
    def select_default(g,n):
        font=create(g,n);g.run(n['native_gui_SelectFont'],[DC,font]);value,events=g.run(n['native_gui_SelectFont'],[DC,0]);assert value==font
        assert W32(g.remote,DC+84)==0x22930a0;g.run(n['native_gui_DestroyLogFont'],[font]);return value,events
    case('actual-SDK-SelectFont-default-and-destroy','native_gui_SelectFont',select_default)
    assert len(records)==6
    return {'result':'PASS_SIX_VALID_SDK_FONT_VARIANTS_THREE_WAY','cases':records,'case_count':6,'function_calls':6,'per_function':dict(counts),'intentional_differences':[]}
