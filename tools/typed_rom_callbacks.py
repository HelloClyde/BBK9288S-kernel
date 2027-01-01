"""Position/type provenance for the pinned native GAL/USB callback slots.







The profile selects recovered providers; it cannot create pointer provenance.



All original consumer bytes and CFGs are bound by the independent catalog.



"""



from pathlib import Path



import hashlib,json,struct







ROOT=Path(__file__).resolve().parents[2]



CATALOG=ROOT/'firmware-rebuild/profiles/typed-rom-callbacks-9288s.json'



SOURCE_SHA256='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'







def _sha(data):return hashlib.sha256(data).hexdigest()



def _fail(message):raise ValueError('typed ROM callback '+message)







def catalog():



    value=json.loads(CATALOG.read_text(encoding='utf-8'))



    if value.get('schema')!=3 or value.get('source_sha256')!=SOURCE_SHA256:_fail('catalog source/schema mismatch')



    rows=value['slots'];addresses=[int(r['address'],16)for r in rows]



    if len(rows)!=103 or len(set(addresses))!=103:_fail('catalog must contain 103 unique slots')



    if sum(r['kind']=='GAL_GC_framebuffer_initialization'for r in rows)!=72 or sum(r['kind']=='USB_bounded_state_callback'for r in rows)!=18 or sum(r['kind']=='USB_standard_request_callback'for r in rows)!=13:



        _fail('catalog family inventory mismatch')



    return value







def _routine(memory,row):



    start,end=int(row['start'],16),int(row['end'],16)



    if not memory.inside(start)or not memory.inside(end-2):_fail('consumer outside native code')



    raw=memory.body[start-memory.base:end-memory.base]



    if _sha(raw)!=row['bytes_sha256']:_fail('consumer bytes hash mismatch: '+row['start'])



    flow=_capability_dispatch_flow(memory,row)if 'frame_capability_table'in row else memory.trace(start)



    expected={int(i['address'],16):i for i in row['CFG_instructions']}



    if set(flow['instructions'])!=set(expected):_fail('consumer actual CFG differs: '+row['start'])



    if max(i.end for i in flow['instructions'].values())!=end:_fail('consumer actual CFG end differs')



    if flow['branches']!=row['CFG_branches']or flow['unresolved']!=row['unresolved']or flow['external_transfers']!=row['external_transfers']:



        _fail('consumer CFG edges differ: '+row['start'])



    for at,e in expected.items():



        i=flow['instructions'][at]



        if (i.end,i.word,list(i.ext),i.text)!=(int(e['end'],16),int(e['word'],16),e['EXT'],e['decoded']):



            _fail('consumer instruction/EXT differs: '+hex(at))



        if i.relative and i.target!=int(e['relative_target'],16):_fail('consumer branch target differs')



    return flow







def _constant(memory,ins,register):



    registers={15:0};memory.constant_step(ins,registers)



    return registers.get(register)







def _copy_proof(memory,row):



    flow=_routine(memory,row);ins=flow['instructions']



    rom,ram,last=[int(row[k],16)for k in ['ROM_first','RAM_first','RAM_end']]



    if int(row['ROM_end'],16)-rom!=last-ram or (last-ram)&3:_fail('initialized copy extent mismatch')



    for key,register,value in [('load_source',6,rom),('load_RAM_end',7,last),('load_RAM_first',8,ram)]:



        if _constant(memory,ins[int(row[key],16)],register)!=value:_fail('initialized copy constructor mismatch')



    expected={'load_word_postincrement':0x316a,'store_word_postincrement':0x3d8a,'loop_compare':0x2a78}



    for key,word in expected.items():



        i=ins[int(row[key],16)]



        if i.word!=word or i.ext:_fail('initialized copy word-loop mismatch')



    branch=ins[int(row['loop_branch'],16)]



    if branch.base!='jrlt'or branch.delayed or branch.target!=int(row['load_word_postincrement'],16):



        _fail('initialized copy back edge mismatch')



    return {'entry':row['start'],'end':row['end'],'bytes_sha256':row['bytes_sha256'],



        'actual_native_CFG_verified':True,'ROM_first':row['ROM_first'],'ROM_end':row['ROM_end'],



        'RAM_first':row['RAM_first'],'RAM_end':row['RAM_end'],'word_offset_preserved':True}







def _USB_proof(memory,row):



    flow=_routine(memory,row);ins=flow['instructions'];compare=ins[int(row['compare'],16)]



    if compare.word!=0x6804+((row['count']-1)<<4)or compare.ext:_fail('USB state upper bound differs')



    guard=ins[int(row['guard'],16)];shift=ins[int(row['guard_delay_shift'],16)]



    construct=ins[int(row['table_constructor'],16)];call=ins[int(row['indirect_call'],16)]



    if guard.base!='jrule'or not guard.delayed or guard.target!=construct.address or guard.end!=shift.address:



        _fail('USB unsigned state guard/delay target differs')



    if shift.word!=0x8c24 or shift.ext:_fail('USB state index is not shifted by two')



    if _constant(memory,construct,5)!=int(row['table'],16):_fail('USB table address constructor differs')



    if memory.decode(construct.end).word!=0x2254 or memory.decode(construct.end+2).word!=0x3044:



        _fail('USB indexed function-pointer load differs')



    if call.word!=0x0604 or call.ext or call.delayed:_fail('USB consumer is not normal indirect CALL r4')



    state=int(row['state_byte'],16)



    if not any(i.word==0x24f4 and len(i.ext)==2 and (i.ext[0]<<13|i.ext[1])==state for i in ins.values()):



        _fail('USB state byte read differs')



    return {'entry':row['start'],'end':row['end'],'bytes_sha256':row['bytes_sha256'],



        'actual_native_CFG_verified':True,'table':row['table'],'count':row['count'],



        'guard':row['guard'],'indirect_call':row['indirect_call'],'valid_state_domain':row['valid_state_domain'],



        'outside_valid_domain':row['outside_valid_domain']}







def _USB_standard_proof(memory,row):



    """Classify the exact table, with its two-read stability condition explicit."""



    flow=_routine(memory,row);ins=flow['instructions'];first=ins[int(row['first_request_read'],16)]



    reload=ins[int(row['dispatch_request_reload'],16)];compare=ins[int(row['compare'],16)]



    guard=ins[int(row['guard'],16)];shift=ins[int(row['index_shift'],16)]



    constructor=ins[int(row['table_constructor'],16)];call=ins[int(row['indirect_call'],16)]



    reject=ins[int(row['reject_call'],16)]



    if _constant(memory,ins[int(row['start'],16)],5)!=int(row['request_MMIO'],16):_fail('standard request MMIO constructor differs')



    if any(i.word!=0x2454 or i.ext for i in [first,reload]):_fail('standard request must have both actual volatile byte reads')



    if compare.word!=0x6804+((row['count']-1)<<4)or compare.ext:_fail('standard request bound differs')



    if guard.base!='jrugt'or guard.delayed or guard.target!=reject.address or guard.end!=reload.address:



        _fail('standard request first-read guard differs')



    if shift.word!=0x8c24 or shift.ext or reload.end!=shift.address:_fail('standard request second-read index shift differs')



    if _constant(memory,constructor,5)!=int(row['table'],16):_fail('standard request table constructor differs')



    if memory.decode(constructor.end).word!=0x2254 or memory.decode(constructor.end+2).word!=0x3044:



        _fail('standard request indexed pointer load differs')



    if call.word!=0x0604 or call.ext or call.delayed:_fail('standard request indirect CALL differs')



    if reject.base!='call'or not reject.relative or reject.target!=0x2086942:_fail('standard request reject target differs')



    condition=row['boundedness_assumption']



    if condition['unconditional_asynchronous_boundedness_proven']is not False:_fail('standard dual-read asynchronous bound cannot be claimed')



    counter=condition['counterexample']



    if counter['first_checked_byte']!=0 or counter['second_dispatch_byte']!=row['count'] or int(counter['unguarded_read_address'],16)!=int(row['table'],16)+4*row['count']:



        _fail('standard instability counterexample differs')



    return {'entry':row['start'],'end':row['end'],'bytes_sha256':row['bytes_sha256'],



        'actual_native_CFG_verified':True,'table':row['table'],'count':row['count'],



        'guard':row['guard'],'indirect_call':row['indirect_call'],'valid_index_domain':row['valid_index_domain'],



        'boundedness_assumption':condition,'unconditional_asynchronous_boundedness_proven':False}







def _raster_typed_field_proof(memory,data,row):



    field=row['typed_field'];ram=int(row['initialized_RAM_address'],16)



    if ram!=int(field['RAM_base'],16)+field['offset']:_fail('raster actual typed field offset differs')



    consumer=next(r for r in data['raster_method_consumers']if r['start']==field['consumer'])



    flow=_routine(memory,consumer);load=flow['instructions'][int(field['consumer_load'],16)]



    call=flow['instructions'][int(field['consumer_call'],16)]



    copy_method={'blit':(0x30d4,140,60,0x2019c7c,0x2019ea0,0x2019ea4),'copy_box':(0x3064,156,76,0x2019a74,0x2019c70,0x2019c74),'put_box':(0x3064,144,64,0x2019742,0x201986c,0x2019870),'put_box_mask':(0x3064,152,72,0x201991c,0x2019a4a,0x2019a4e)}.get(field['field'])



    if copy_method:



        word,offset,driver,entry,load_at,call_at=copy_method



        if(field['GC_method_offset']!=offset or field['offset']!=driver or int(field['consumer'],16)!=entry or



           load.address!=load_at or call.address!=call_at or load.word!=word or load.ext!=(offset,)or call.word!=0x0604 or call.ext):



            _fail('software copy exact typed GC field consumer differs')



    elif load.word!=0x3004 or load.ext!=(field['GC_method_offset'],)or call.word!=0x0704 or call.ext:



        _fail('raster typed GC field consumer differs')



    setup=data['raster_GC_setup'];initialization=_routine(memory,setup)



    if _constant(memory,initialization['instructions'][0x201a50e],4)!=0x2380010:



        _fail('raster actual driver prefix constructor differs')



    if field['record']=='native_fb2_driver_drawing_prefix':



        load=initialization['instructions'][int(field['producer_load'],16)]



        store=initialization['instructions'][int(field['producer_store'],16)]



        if load.word!=0x3045 or load.ext!=(field['offset'],)or store.word!=0x3c05 or store.ext!=(field['GC_method_offset'],):



            _fail('raster driver-prefix to GC typed field propagation differs')



    elif field['record']=='native_gc_drawing_template_prefix':



        if int(field['RAM_base'],16)!=0x238019c or field['field']!='fill_rect'or field['offset']!=104:



            _fail('raster template fill field differs')



        if any(i.word==0x3c04 or i.word==0x3c05 for i in initialization['instructions'].values()if i.ext==(104,)):



            _fail('raster setup unexpectedly overwrites template fill field')



    else:_fail('unknown raster typed record')



    return {'record':field['record'],'RAM_base':field['RAM_base'],'field':field['field'],'offset':field['offset'],



        'actual_C_field_signature':row['C_signature'],'GC_method_offset':field['GC_method_offset'],



        'consumer_start':consumer['start'],'consumer_bytes_sha256':consumer['bytes_sha256'],



        'GC_setup_start':setup['start'],'GC_setup_bytes_sha256':setup['bytes_sha256'],



        'actual_native_producer_and_consumer_CFG_verified':True}







def _USB_CBI_proof(memory,row):



    """Captured normal byte, or HALT3 then an explicitly conditional reload."""



    flow=_routine(memory,row);ins=flow['instructions'];first=ins[int(row['first_state_read'],16)]



    reload=ins[int(row['state_reload'],16)];compare=ins[int(row['compare'],16)]



    for i in [first,reload]:



        if i.word!=0x24f4 or len(i.ext)!=2 or(i.ext[0]<<13|i.ext[1])!=int(row['state_byte'],16):



            _fail('CBI actual state byte load differs')



    if first.address!=int(row['start'],16)or compare.word!=0x6814 or compare.ext or row['count']!=2:



        _fail('CBI first-read/count guard differs')



    guard=ins[int(row['guard'],16)];delay=ins[int(row['guard_delay_shift'],16)]



    constructor=ins[int(row['table_constructor'],16)];diagnostic=ins[int(row['invalid_diagnostic_call'],16)]



    argument=ins[int(row['diagnostic_delay_argument'],16)];shift=ins[int(row['reload_shift'],16)]



    if guard.base!='jrule'or not guard.delayed or guard.target!=constructor.address or guard.end!=delay.address:



        _fail('CBI captured-first-read guard/target differs')



    if delay.word!=0x8c24 or delay.ext or delay.end!=diagnostic.address:_fail('CBI first captured index shift differs')



    if diagnostic.base!='call'or not diagnostic.relative or not diagnostic.delayed or diagnostic.target!=0x2084d32 or diagnostic.end!=argument.address:



        _fail('CBI invalid-state diagnostic CALL differs')



    if argument.word!=0x6c36 or argument.ext or argument.end!=reload.address:_fail('CBI diagnostic must receive3 in actual delay slot')



    if shift.word!=0x8c24 or shift.ext or reload.end!=shift.address or shift.end!=constructor.address:



        _fail('CBI post-diagnostic reload/index differs')



    if _constant(memory,constructor,5)!=int(row['table'],16):_fail('CBI table constructor differs')



    if memory.decode(constructor.end).word!=0x2254 or memory.decode(constructor.end+2).word!=0x3044:



        _fail('CBI indexed pointer load differs')



    call=ins[int(row['indirect_call'],16)]



    if call.word!=0x0604 or call.ext or call.delayed:_fail('CBI normal indirect CALL differs')



    contract=row['index_contract'];counter=contract['counterexample']



    if(contract['normal_first_read_domain']!=[0,1]or contract['normal_dispatch_uses_captured_first_read']is not True or



       contract['invalid_first_read_diagnostic_argument']!=3 or contract['after_diagnostic_return_reload_must_be_0_or1']is not True or



       contract['post_diagnostic_unconditional_bound_proven']is not False):_fail('CBI post-HALT bound cannot be unconditional')



    if(counter['first_read']!=2 or counter['post_diagnostic_reload']!=2 or



       int(counter['out_of_CBI_table_address'],16)!=int(row['table'],16)+row['count']*4 or



       counter['neighbor_is_separate_standard_request_table']is not True):_fail('CBI out-of-table counterexample differs')



    return {'entry':row['start'],'end':row['end'],'bytes_sha256':row['bytes_sha256'],'actual_native_CFG_verified':True,



        'table':row['table'],'count':row['count'],'guard':row['guard'],'indirect_call':row['indirect_call'],



        'index_contract':contract,'post_diagnostic_unconditional_bound_proven':False}







def _GAL_public_field_proof(memory,data,row):



    fields={'native_gui_gal_DrawEllipse':('ellipse', 196),'native_gui_gal_DrawEllipseArc':('ellipsearc', 200),'native_gui_gal_FillEllipseArc':('fillellipsearc', 204),'native_gui_gal_GetBgColor':('GetBgColor', 76),'native_gui_gal_SetBgColor':('SetBgColor', 80),'native_gui_gal_PackColors':('PackColors', 100),'native_gui_gal_UnpackPixels':('UnpackPixels', 104),'native_gui_gal_BoxSize':('BoxSize', 120),'native_gui_gal_DrawCircle':('circle',184),'native_gui_gal_DrawArc':('arc',208),'native_gui_gal_FillRect':('FillBox',124),'native_gui_gal_DrawHLine':('DrawHLine',152),



        'native_gui_gal_DrawVLine':('DrawVLine',164),'native_gui_gal_DrawLine':('line',188),'native_gui_gal_DrawRect':('rectangle',192),'native_gui_gal_CopyBox':('CopyBox',144),'native_gui_gal_CrossBlit':('CrossBlit',148),'native_gui_gal_BytesPerPixel':('BytesPerPixel',28),'native_gui_gal_PutBox':('PutBox',128),'native_gui_gal_PutBoxMask':('PutBoxMask',136),'native_gui_gal_ScaleBox':('ScaleBox',140),'native_gui_gal_BitsPerPixel':('BitsPerPixel',32),'native_gui_gal_Width':('width',36),'native_gui_gal_Height':('height',40),'native_gui_gal_Colors':('colors',44)}



    field=row['public_GAL_field'];name=row['provider']



    if name not in fields or(field['field'],field['offset'])!=fields[name]:_fail('public GAL provider/field differs')



    ram=int(row['initialized_RAM_address'],16)



    if field['record']!='T_GAL_Output'or int(field['RAM_base'],16)!=0x23800c0 or ram!=0x23800c0+field['offset']:



        _fail('public GAL actual RAM field offset differs')



    sdk=data['GAL_public_SDK_contract']



    if sdk['target']!='s1c33-none-elf'or sdk['record']!='T_GAL_Output'or sdk['field_offsets'].get(field['field'])!=field['offset']or any(sdk[k]!=4 for k in ['signed_coordinate_bytes','unsigned_pixel_bytes','pointer_bytes']):



        _fail('public GAL fixed-target SDK contract differs')



    signature=row['C_signature'];count=5 if field['field']in ['DrawHLine','DrawVLine']else 6



    bitmap_types={'BytesPerPixel':['volatile struct raster_gc *'],'PutBox':['volatile struct raster_gc *']+['int']*4+['void *'],'PutBoxMask':['volatile struct raster_gc *']+['int']*4+['void *','unsigned int'],'ScaleBox':['volatile struct raster_gc *','int','int','void *','int','int','void *']}



    color_contracts={
        'GetBgColor':(0x2019298,0x20192a2,'int',['unsigned int *']),
        'SetBgColor':(0x20192a2,0x20192aa,'int',['unsigned int']),
        'PackColors':(0x2019396,0x2019408,'int',['void *','struct T_GUI_COLOR *','int']),
        'UnpackPixels':(0x2019408,0x2019482,'int',['void *','struct T_GUI_COLOR *','int']),
        'BoxSize':(0x20196d0,0x20196ea,'unsigned int',['int','int']),
    }
    ellipse_contracts={
        'ellipse':(0x201a1ac,0x201a1f2,4,0x202137e,0x2021398,0x202139e,0x30f5,0x3054,0x0704),
        'ellipsearc':(0x201a1f2,0x201a248,8,0x2021d94,0x2021db2,0x2021dc0,0x30f4,0x3044,0x0604),
        'fillellipsearc':(0x201a248,0x201a29e,8,0x2021d6c,0x2021d8a,0x2021dc0,0x30f4,0x3044,0x0604),
    }
    if field['field'] in ellipse_contracts:
        start,stop,count,read,load,call,read_op,load_op,call_op=ellipse_contracts[field['field']]
        expected={'return':'int','parameters':['struct T_GAL_GraphicContext *']+['int']*count+['unsigned int'],'variadic':False,'unspecified_parameters':False}
        if signature!=expected:_fail('ellipse GAL exact SDK signature differs')
        if (int(row['original_target'],16),int(row['provider_end'],16))!=(start,stop):_fail('ellipse GAL range differs')
        if sdk['ellipse_probe_sha256']!='f70aac0bfdab9e70b78d9864b28a034144e1d7dc695b113639a3cfbe6c7ba80c' or sdk['ellipse_object_sha256']!='0e6af17ba3d8a8d172c7be43076d30ea6085448385ba6de71dbe7bf929fdf438':_fail('ellipse GAL SDK probe differs')
        routine=data['ellipse_GAL_methods'][field['field']]
        if int(routine['start'],16)!=start or int(routine['end'],16)!=stop:_fail('ellipse GAL method differs')
        _routine(memory,routine)
        consumer=data['ellipse_GAL_consumer']
        if (int(consumer['start'],16),int(consumer['end'],16))!=(0x20211c8,0x2021e00):_fail('ellipse GAL consumer differs')
        ins=_routine(memory,consumer)['instructions']
        if ins[read].word!=read_op or ins[read].ext!=(0x22925bc>>13,0x22925bc&8191):_fail('ellipse GAL output pointer differs')
        if ins[load].word!=load_op or ins[load].ext!=(field['offset'],):_fail('ellipse GAL selector differs')
        if ins[call].word!=call_op or ins[call].ext:_fail('ellipse GAL call differs')
        if call_op==0x0704 and (ins[call+2].word!=0x6410 or ins[call+2].ext):_fail('ellipse GAL delay differs')
        if field['field']=='fillellipsearc' and ins[0x2021d92].target!=0x2021dba:_fail('filled ellipse GAL branch differs')
    elif field['field'] in color_contracts:
        start,stop,result,args=color_contracts[field['field']]
        expected={'return':result,'parameters':['struct T_GAL_GraphicContext *']+args,'variadic':False,'unspecified_parameters':False}
        if signature!=expected:_fail('GAL color exact SDK signature differs')
        if (int(row['original_target'],16),int(row['provider_end'],16))!=(start,stop):_fail('GAL color range differs')
        if sdk['color_probe_sha256']!='c16d7c4328c600e102567a25f60a452a64b2de80a8e6edf4fcf5399ff54ffb4b' or sdk['color_object_sha256']!='2cd7927c82f32657c0fd9657e2ac7cd473a8aba9bdc2f6bce060e72e4a9e34a4':_fail('GAL color SDK probe differs')
        routine=data['color_GAL_methods'][field['field']]
        if int(routine['start'],16)!=start or int(routine['end'],16)!=stop:_fail('GAL color method differs')
        _routine(memory,routine)
    elif field['field'] in ('circle','arc'):
        limits = {
            'circle':(0x201a0dc,0x201a11c,0x202083a,0x20209c8,0x2020988,0x2020994,0x20209a0,0x2e29,3),
            'arc':(0x201a29e,0x201a2e8,0x2021e00,0x2021fa8,0x2021f62,0x2021f74,0x2021f80,0x2e39,5),
        }
        start,stop,site,end,read,load,call,delay,count=limits[field['field']]
        if (int(row['original_target'],16),int(row['provider_end'],16))!=(start,stop):_fail('circular GAL provider range differs')
        expected={'return':'int','parameters':['struct T_GAL_GraphicContext *']+['int']*count+['unsigned int'],'variadic':False,'unspecified_parameters':False}
        if signature!=expected:_fail('circular GAL exact SDK signature differs')
        if sdk['circular_probe_sha256']!='dbb5d5fadc70eeef102b55c4364dcd84aef1c8c9a129cccf9377eb81ee662ad4':_fail('circular GAL SDK probe differs')
        methods=data['circular_GAL_methods'][field['field']]
        if any((int(methods[k]['start'],16),int(methods[k]['end'],16))!=(a,b)
                for k,a,b in [('provider',start,stop),('consumer',site,end)]):_fail('circular GAL consumer range differs')
        _routine(memory,methods['provider'])
        ins=_routine(memory,methods['consumer'])['instructions']
        if ins[read].word!=0x30f5 or ins[read].ext!=(0x22925bc>>13,0x22925bc&8191):_fail('circular GAL output pointer load differs')
        if ins[load].word!=0x3054 or ins[load].ext!=(field['offset'],):_fail('circular GAL exact selector differs')
        if ins[call].word!=0x0704 or ins[call].ext or ins[call+2].word!=delay or ins[call+2].ext:_fail('circular GAL call/delay differs')
    elif field['field']=='BitsPerPixel':



        expected={'return':'int','parameters':['struct T_GAL_GraphicContext *'],'variadic':False,'unspecified_parameters':False}



        property_sdk=data['frame_property_SDK_contract']



        if(signature!=expected or property_sdk['signature']!=expected or property_sdk['field']!='BitsPerPixel'or property_sdk['offset']!=32 or property_sdk['target']!='s1c33-none-elf'):_fail('BitsPerPixel exact SDK callback signature differs')



        _frame_callback_proofs(memory,data)



    elif field['field']in ('width','height','colors'):

        property_sdk=data['widget_property_SDK_contract']

        expected={'return':'int','parameters':['struct T_GAL_GraphicContext *'],'variadic':False,'unspecified_parameters':False}

        if property_sdk['target']!='s1c33-none-elf' or property_sdk['record']!='T_GAL_Output' or property_sdk['field_offsets']!={'width':36,'height':40,'colors':44} or property_sdk['signature']!=expected or signature!=expected:_fail('Widget property exact SDK type/field differs')

        routine=data['widget_property_native_routines'][name]

        if routine['start']!=row['original_target'] or routine['end']!=row['provider_end']:_fail('Widget property complete provider boundary differs')

        _routine(memory,routine)

        _frame_callback_proofs(memory,data)



    elif field['field']in bitmap_types:



        if signature!={'return':'int','parameters':bitmap_types[field['field']],'variadic':False,'unspecified_parameters':False}:_fail('public GAL bitmap exact C signature differs')



        consumer=data['bitmap_fill_consumer'];flow=_routine(memory,consumer)



        expected={'BytesPerPixel':(0x201d6a2,0x201d6aa,0x3044),'PutBox':(0x201d736,0x201d744,0x3044),'PutBoxMask':(0x201d75a,0x201d768,0x3054),'ScaleBox':(0x201d6d4,0x201d6e4,0x3054)}[field['field']]



        load_at,call_at,word=expected;load=flow['instructions'][load_at];call=flow['instructions'][call_at]



        if int(field['bitmap_consumer'],16)!=0x201d4dc or int(field['consumer_load'],16)!=load_at or int(field['consumer_call'],16)!=call_at or load.word!=word or load.ext!=(field['offset'],)or call.word!=0x0604 or call.ext:_fail('public GAL bitmap exact consumer differs')



    elif field['field']in ['CopyBox','CrossBlit']:



        expected=['volatile struct raster_gc *']+['int']*6 if field['field']=='CopyBox'else ['volatile struct raster_gc *']+['int']*4+['volatile struct raster_gc *']+['int']*2



        if signature!={'return':'int','parameters':expected,'variadic':False,'unspecified_parameters':False}:_fail('public GAL copy exact C signature differs')



    elif(signature['return']!='int'or len(signature['parameters'])!=count or signature['parameters'][0]!='volatile struct raster_gc *'or



       signature['parameters'][1:-1]!=['int']*(count-2)or signature['parameters'][-1]!='unsigned int'or



       signature['variadic']or signature['unspecified_parameters']):_fail('public GAL actual C signature differs')



    producer=data['GAL_public_table_producer'];flow=_routine(memory,producer)



    constructor=flow['instructions'][int(field['table_constructor'],16)];store=flow['instructions'][int(field['global_store'],16)]



    if _constant(memory,constructor,4)!=0x23800c0 or constructor.end!=store.address:_fail('public GAL actual table base constructor differs')



    if store.word!=0x3cf4 or len(store.ext)!=2 or(store.ext[0]<<13|store.ext[1])!=int(field['tpGAL_Output'],16)or int(field['tpGAL_Output'],16)!=0x22925bc:



        _fail('public GAL actual global producer differs')



    return {'record':field['record'],'field':field['field'],'offset':field['offset'],'RAM_base':field['RAM_base'],



        'actual_C_field_signature':signature,'SDK_target_layout_probe_sha256':sdk['ellipse_probe_sha256']if field['field']in ellipse_contracts else sdk['color_probe_sha256']if field['field']in color_contracts else sdk['circular_probe_sha256']if field['field']in ('circle','arc')else data['widget_property_SDK_contract']['probe_sha256']if field['field']in ('width','height','colors')else data['frame_property_SDK_contract']['actual_fixed_target_probe_SHA256']if field['field']=='BitsPerPixel'else sdk['bitmap_fixed_target_probe_sha256']if field['field']in bitmap_types else sdk['fixed_target_probe_sha256'],



        'SDK_C_tag_equivalence_claimed':field['field']in ellipse_contracts or field['field']in color_contracts or field['field']in ('BitsPerPixel','width','height','colors','circle','arc'),'producer_start':producer['start'],'producer_bytes_sha256':producer['bytes_sha256'],



        'actual_native_producer_CFG_verified':True,'tpGAL_Output':field['tpGAL_Output'],

        **({'actual_complete_consumer_CFGs_verified':1,'actual_complete_provider_CFG_verified':True}if field['field']in ellipse_contracts or field['field']in ('circle','arc')else {}),
        **({'actual_native_static_method_consumer_proven':False,'actual_complete_provider_CFG_verified':True,'direct_actual_SDK_C_consumer_required':True}if field['field']in color_contracts else {}),
        **({'actual_complete_consumer_CFGs_verified':4,'arbitrary_word_value_classification_used':False}if field['field']in ('BitsPerPixel','width','height','colors')else{})}







def _capability_dispatch_flow(memory,row):



    """Complete the one original bounded index table; no guessed jump targets."""



    data=row['frame_capability_table'];targets=(0x20250b2,0x20250be,0x20250ca,0x20250dc,0x20250e8,0x202509a,0x20250a6)



    if(row['start']!='0x202507a'or row['end']!='0x20250fc'or data['address']!='0x209a3ac'or data['count']!=7 or tuple(int(a,16)for a in data['targets'])!=targets):_fail('capability exact table differs')



    if tuple(memory.read32(0x209a3ac+4*i)for i in range(7))!=targets:_fail('capability original table words differ')



    base=memory.trace(0x202507a);ins=base['instructions']



    words={0x2025086:0x6867,0x2025088:0x1039,0x202508a:0x2e74,0x202508c:0x8c24,0x2025094:0x2254,0x2025096:0x3044,0x2025098:0x0684}



    if any(ins[at].word!=word or ins[at].ext for at,word in words.items()):_fail('capability bounded dispatch idiom differs')



    if ins[0x2025088].target!=0x20250fa or _constant(memory,ins[0x202508e],5)!=0x209a3ac:_fail('capability guard/table constructor differs')



    result={'instructions':{},'calls':{},'branches':[],'unresolved':[],'external_transfers':[]}



    for flow in [base]+[memory.trace(at)for at in targets]:



        result['instructions'].update(flow['instructions'])



        for at,sites in flow['calls'].items():



            result['calls'].setdefault(at,[])



            result['calls'][at].extend(site for site in sites if site not in result['calls'][at])



        for key in ('branches','unresolved','external_transfers'):



            for record in flow[key]:



                if key=='unresolved'and record=={'address':'0x2025098','kind':'indirect_jump','register':4}:continue



                if record not in result[key]:result[key].append(record)



    for key in ('branches','unresolved','external_transfers'):result[key].sort(key=lambda r:int(r['address'],16)if isinstance(r['address'],str)else r['address'])



    if {b for i in result['instructions'].values()for b in range(i.address,i.end)}!=set(range(0x202507a,0x20250fc)):_fail('capability complete function extent differs')



    return result











def _frame_callback_proofs(memory,data):



    expected={



        0x200cf54:{(0x200cf8e,0x200cf96,32)},



        0x2020590:{(0x2020712,0x202071e,84),(0x2020726,0x2020736,88),(0x202076c,0x2020770,68),(0x2020792,0x20207b8,152),(0x20207ae,0x20207b8,152),(0x20207cc,0x20207da,188),(0x20207ea,0x20207f8,88)},



        0x20209c8:{(0x2020b2a,0x2020b36,84),(0x2020b3e,0x2020b4e,88),(0x2020b84,0x2020b88,68),(0x2020b9c,0x2020baa,192),(0x2020bba,0x2020bc8,88)},



        0x202507a:{(0x20250a0,0x20250d8,32),(0x20250ac,0x20250d8,28),(0x20250b8,0x20250d8,44),(0x20250c4,0x20250d8,36),(0x20250d0,0x20250d8,40),(0x20250e2,0x20250f6,36),(0x20250ee,0x20250f6,40)}}



    rows=data['frame_GAL_consumers']



    if len(rows)!=4 or {int(r['start'],16)for r in rows}!=set(expected):_fail('frame complete consumer inventory differs')



    for row in rows:



        flow=_routine(memory,row);fields=row['actual_GAL_fields'];entry=int(row['start'],16)



        if {(int(r['load'],16),int(r['call'],16),r['offset'])for r in fields}!=expected[entry]:_fail('frame exact GAL field-call positions differ')



        for field in fields:



            load=flow['instructions'][int(field['load'],16)];call=flow['instructions'][int(field['call'],16)]



            if(load.word&0xff0f)!=0x3004 or list(load.ext)!=[field['offset']]or call.word not in(0x0604,0x0704)or call.ext:_fail('frame actual GAL field load/CALL differs')



        if entry==0x200cf54:



            load=flow['instructions'][0x200cf92]



            if load.word!=0x3056 or load.ext!=(16,):_fail('frame property argument is not the real DC GC')



    return {'complete_consumer_CFGs':4,'arbitrary_word_classification':False}











def _GC_lifecycle_proof(memory,data,row):



    fixed={'native_gui_gal_AllocateGC': ('0x22527fc', '0x23800f0', 'GAL', 48), 'native_gui_gal_FreeGC': ('0x2252800', '0x23800f4', 'GAL', 52), 'native_gui_gal_SetColorfulPalette': ('0x2252840', '0x2380134', 'GAL', 116), 'native_gui_gc_Open': ('0x22528f0', '0x23801e4', 'GC', 72), 'native_gui_gc_Close': ('0x22528f4', '0x23801e8', 'GC', 76), 'native_gui_gc_AllocateMemGC': ('0x2252900', '0x23801f4', 'GC', 88), 'native_gui_gc_MapMemGC': ('0x2252904', '0x23801f8', 'GC', 92), 'native_gui_gc_FreeMemGC': ('0x2252908', '0x23801fc', 'GC', 96), 'native_gui_fb2_Open': ('0x225272c', '0x2380020', 'driver', 16), 'native_gui_fb2_SetPalette': ('0x2252730', '0x2380024', 'driver', 20), 'native_gui_fb2_GetPalette': ('0x2252734', '0x2380028', 'driver', 24)}



    name=row['provider'];field=row['gc_lifecycle_field']



    expected=(row['address'],row['initialized_RAM_address'],field['record'],field['offset'])



    if fixed.get(name)!=expected:_fail('GC lifecycle exact typed position differs')



    routine=data['gc_lifecycle_native_routines'][name]



    if row['original_target']!=routine['start']or row['provider_end']!=routine['end']:_fail('GC lifecycle provider full boundary differs')



    signatures={'native_gui_gal_AllocateGC': {'return': 'int', 'parameters': ['struct T_GAL_GraphicContext *', 'int', 'int', 'int', 'struct T_GAL_GraphicContext * *'], 'variadic': False, 'unspecified_parameters': False}, 'native_gui_gal_FreeGC': {'return': 'void', 'parameters': ['struct T_GAL_GraphicContext *'], 'variadic': False, 'unspecified_parameters': False}, 'native_gui_gal_SetColorfulPalette': {'return': 'int', 'parameters': ['struct T_GAL_GraphicContext *'], 'variadic': False, 'unspecified_parameters': False}, 'native_gui_gc_Open': {'return': 'struct T_GAL_GraphicContext *', 'parameters': ['struct T_GAL_GraphicContext *'], 'variadic': False, 'unspecified_parameters': False}, 'native_gui_gc_Close': {'return': 'void', 'parameters': ['struct T_GAL_GraphicContext *'], 'variadic': False, 'unspecified_parameters': False}, 'native_gui_gc_AllocateMemGC': {'return': 'struct T_GAL_GraphicContext *', 'parameters': ['struct T_GAL_GraphicContext *'], 'variadic': False, 'unspecified_parameters': False}, 'native_gui_gc_MapMemGC': {'return': 'int', 'parameters': ['struct T_GAL_GraphicContext *', 'int', 'int', 'int', 'int', 'int', 'int', 'void *'], 'variadic': False, 'unspecified_parameters': False}, 'native_gui_gc_FreeMemGC': {'return': 'void', 'parameters': ['struct T_GAL_GraphicContext *'], 'variadic': False, 'unspecified_parameters': False}, 'native_gui_fb2_Open': {'return': 'volatile unsigned char *', 'parameters': ['struct T_GAL_GraphicContext *'], 'variadic': False, 'unspecified_parameters': False}, 'native_gui_fb2_SetPalette': {'return': 'void', 'parameters': ['struct T_GAL_GraphicContext *', 'int', 'int', 'struct T_GUI_COLOR *'], 'variadic': False, 'unspecified_parameters': False}, 'native_gui_fb2_GetPalette': {'return': 'void', 'parameters': ['struct T_GAL_GraphicContext *', 'int', 'int', 'struct T_GUI_COLOR *'], 'variadic': False, 'unspecified_parameters': False}}



    if row['C_signature']!=signatures[name]:_fail('GC lifecycle actual SDK pointer/color type differs')



    for routine in data['gc_lifecycle_native_routines'].values():_routine(memory,routine)



    return {'record':field['record'],'offset':field['offset'],'actual_C_signature':row['C_signature'],



        'complete_native_lifecycle_CFGs_verified':True,'SDK_full_record_equivalence_claimed':False,



        'static_consumer_coverage_is_not_all_fields':True}













def _remaining_transfer_proof(memory,data,row):

    fixed={'native_gui_fb2_PutHLine': {'ROM': '0x2252744', 'RAM': '0x2380038', 'start': '0x200728a', 'end': '0x20072d2', 'record': 'driver', 'field': 'PutHLine', 'driver_offset': 40, 'GC_offset': 120, 'load': '0x201a5d8', 'store': '0x201a5dc', 'signature': {'return': 'void', 'parameters': ['struct T_GAL_GraphicContext *', 'int', 'int', 'int', 'void *'], 'variadic': False, 'unspecified_parameters': False}}, 'native_gui_fb2_GetHLine': {'ROM': '0x2252748', 'RAM': '0x238003c', 'start': '0x20072d2', 'end': '0x20072e6', 'record': 'driver', 'field': 'GetHLine', 'driver_offset': 44, 'GC_offset': 124, 'load': '0x201a5e0', 'store': '0x201a5e4', 'signature': {'return': 'void', 'parameters': ['struct T_GAL_GraphicContext *', 'int', 'int', 'int', 'void *'], 'variadic': False, 'unspecified_parameters': False}}, 'native_gui_fb2_PutVLine': {'ROM': '0x2252750', 'RAM': '0x2380044', 'start': '0x20073c2', 'end': '0x20074ae', 'record': 'driver', 'field': 'PutVLine', 'driver_offset': 52, 'GC_offset': 132, 'load': '0x201a5f0', 'store': '0x201a5f4', 'signature': {'return': 'void', 'parameters': ['struct T_GAL_GraphicContext *', 'int', 'int', 'int', 'void *'], 'variadic': False, 'unspecified_parameters': False}}, 'native_gui_fb2_GetVLine': {'ROM': '0x2252754', 'RAM': '0x2380048', 'start': '0x20074ae', 'end': '0x20074ea', 'record': 'driver', 'field': 'GetVLine', 'driver_offset': 56, 'GC_offset': 136, 'load': '0x201a5f8', 'store': '0x201a5fc', 'signature': {'return': 'void', 'parameters': ['struct T_GAL_GraphicContext *', 'int', 'int', 'int', 'void *'], 'variadic': False, 'unspecified_parameters': False}}, 'native_gui_fb2_GetBox': {'ROM': '0x2252760', 'RAM': '0x2380054', 'start': '0x200753a', 'end': '0x200755a', 'record': 'driver', 'field': 'GetBox', 'driver_offset': 68, 'GC_offset': 148, 'load': '0x201a610', 'store': '0x201a614', 'signature': {'return': 'void', 'parameters': ['struct T_GAL_GraphicContext *', 'int', 'int', 'int', 'int', 'void *', 'int'], 'variadic': False, 'unspecified_parameters': False}}, 'native_gui_fb2_PutImageArea': {'ROM': '0x2252770', 'RAM': '0x2380064', 'start': '0x200708e', 'end': '0x20070f0', 'record': 'driver', 'field': 'PutImageArea', 'driver_offset': 84, 'GC_offset': 164, 'load': '0x201a630', 'store': '0x201a634', 'signature': {'return': 'int', 'parameters': ['struct T_GAL_GraphicContext *', 'unsigned int', 'unsigned int', 'unsigned int', 'unsigned int', 'unsigned char *', 'int', 'int', 'int'], 'variadic': False, 'unspecified_parameters': False}}, 'native_gui_gal_GetPalette': {'ROM': '0x2252838', 'RAM': '0x238012c', 'start': '0x2019482', 'end': '0x201948c', 'record': 'GAL', 'field': 'GetPalette', 'offset': 108, 'signature': {'return': 'int', 'parameters': ['struct T_GAL_GraphicContext *', 'int', 'int', 'struct T_GUI_COLOR *'], 'variadic': False, 'unspecified_parameters': False}}, 'native_gui_gal_SetPalette': {'ROM': '0x225283c', 'RAM': '0x2380130', 'start': '0x201948c', 'end': '0x2019496', 'record': 'GAL', 'field': 'SetPalette', 'offset': 112, 'signature': {'return': 'int', 'parameters': ['struct T_GAL_GraphicContext *', 'int', 'int', 'struct T_GUI_COLOR *'], 'variadic': False, 'unspecified_parameters': False}}, 'native_gui_gal_GetBox': {'ROM': '0x2252850', 'RAM': '0x2380144', 'start': '0x2019878', 'end': '0x201991c', 'record': 'GAL', 'field': 'GetBox', 'offset': 132, 'signature': {'return': 'int', 'parameters': ['struct T_GAL_GraphicContext *', 'int', 'int', 'int', 'int', 'void *'], 'variadic': False, 'unspecified_parameters': False}}, 'native_gui_gal_PutHLine': {'ROM': '0x2252868', 'RAM': '0x238015c', 'start': '0x2019ef4', 'end': '0x2019f88', 'record': 'GAL', 'field': 'PutHLine', 'offset': 156, 'signature': {'return': 'int', 'parameters': ['struct T_GAL_GraphicContext *', 'int', 'int', 'int', 'void *'], 'variadic': False, 'unspecified_parameters': False}}, 'native_gui_gal_GetHLine': {'ROM': '0x225286c', 'RAM': '0x2380160', 'start': '0x2019f88', 'end': '0x2019f98', 'record': 'GAL', 'field': 'GetHLine', 'offset': 160, 'signature': {'return': 'int', 'parameters': ['struct T_GAL_GraphicContext *', 'int', 'int', 'int', 'void *'], 'variadic': False, 'unspecified_parameters': False}}, 'native_gui_gal_PutVLine': {'ROM': '0x2252874', 'RAM': '0x2380168', 'start': '0x2019fe0', 'end': '0x201a076', 'record': 'GAL', 'field': 'PutVLine', 'offset': 168, 'signature': {'return': 'int', 'parameters': ['struct T_GAL_GraphicContext *', 'int', 'int', 'int', 'void *'], 'variadic': False, 'unspecified_parameters': False}}, 'native_gui_gal_GetVLine': {'ROM': '0x2252878', 'RAM': '0x238016c', 'start': '0x201a076', 'end': '0x201a086', 'record': 'GAL', 'field': 'GetVLine', 'offset': 172, 'signature': {'return': 'int', 'parameters': ['struct T_GAL_GraphicContext *', 'int', 'int', 'int', 'void *'], 'variadic': False, 'unspecified_parameters': False}}, 'native_gui_gal_PutImageArea': {'ROM': '0x22528a0', 'RAM': '0x2380194', 'start': '0x2019020', 'end': '0x201914e', 'record': 'GAL', 'field': 'PutImageArea', 'offset': 212, 'signature': {'return': 'int', 'parameters': ['struct T_GAL_GraphicContext *', 'int', 'int', 'int', 'int', 'unsigned char *'], 'variadic': False, 'unspecified_parameters': False}}, 'native_gui_gal_PutSubImageArea': {'ROM': '0x22528a4', 'RAM': '0x2380198', 'start': '0x201a2e8', 'end': '0x201a426', 'record': 'GAL', 'field': 'PutSubImageArea', 'offset': 216, 'signature': {'return': 'int', 'parameters': ['struct T_GAL_GraphicContext *', 'int', 'int', 'int', 'int', 'unsigned char *', 'int', 'int'], 'variadic': False, 'unspecified_parameters': False}}}

    name=row['provider'];expected=fixed.get(name)

    if expected is None:_fail('unknown remaining transfer provider')

    if (row['address'],row['initialized_RAM_address'],row['original_target'],row['provider_end'],row['C_signature'])!=(expected['ROM'],expected['RAM'],expected['start'],expected['end'],expected['signature']):_fail('remaining transfer exact provider/position/signature differs')

    field=row['remaining_transfer_field']

    wanted={'record':expected['record'],'field':expected['field'],'offset':expected.get('driver_offset',expected.get('offset'))}

    if expected['record']=='driver':wanted['GC_method_offset']=expected['GC_offset']

    if field!=wanted:_fail('remaining transfer exact typed field differs')

    sdk=data['remaining_transfer_SDK_contract']

    if sdk['target']!='s1c33-none-elf'or sdk['GC_size']!=172 or sdk['native_GC_prefix']!=168 or sdk['SDK_fields'].get(name)!=expected:_fail('remaining transfer SDK contract differs')

    if sdk['source_sha256']!='52df1e0016fc8c6da9deaf6aa7bad078b2b57558350ff738d500d06604ef2905'or sdk['object_sha256']!='7e08b0d88c12ecfee59d1905fe3ae674eb4aefc0ecacbea2f90ca274d2cf2a8a':_fail('remaining transfer fixed SDK probe differs')

    routines=data['remaining_transfer_native_routines'];flow=_routine(memory,routines[name])

    if expected['record']=='driver':

        owner=next(r for r in data['slots']if r['provider']=='native_gui_gc_Open')

        _GC_lifecycle_proof(memory,data,owner)

        original=memory.trace(0x201a50c)['instructions'];load=original[int(expected['load'],16)];store=original[int(expected['store'],16)]

        register=4 if name=='native_gui_fb2_PutImageArea'else 5

        if load.word!=0x3040+register or load.ext!=(expected['driver_offset'],)or store.word!=0x3c00+register or store.ext!=(expected['GC_offset'],)or load.end!=store.address:_fail('remaining driver actual producer copy differs')

        consumers={'PutHLine':[('native_gui_gal_PutHLine',0x2019f7c,0x2019f80)],'PutVLine':[('native_gui_gal_PutVLine',0x201a06a,0x201a06e)],'GetBox':[('native_gui_gal_GetBox',0x2019910,0x2019914)],'PutImageArea':[('native_gui_gal_PutImageArea',0x2019142,0x2019146),('native_gui_gal_PutSubImageArea',0x201a41a,0x201a41e)]}.get(expected['field'],[])

        for consumer,load_at,call_at in consumers:

            ins=_routine(memory,routines[consumer])['instructions'];ld=ins[load_at];call=ins[call_at]

            if ld.word!=0x3064 or ld.ext!=(expected['GC_offset'],)or call.word!=0x0604 or call.ext:_fail('remaining driver actual native field call differs')

        static_consumer=bool(consumers)

    else:

        producer=data['GAL_public_table_producer'];_routine(memory,producer)

        old_public=next(r for r in data['slots']if r['provider']=='native_gui_gal_DrawHLine')

        _GAL_public_field_proof(memory,data,old_public)

        static_consumer=False

    return {'record':expected['record'],'field':expected['field'],'actual_C_field_signature':expected['signature'],'SDK_target_probe_sha256':sdk['object_sha256'],'actual_native_producer_CFG_verified':True,'provider_complete_native_CFG_verified':True,'actual_native_static_method_consumer_proven':static_consumer,'direct_actual_SDK_C_consumer_required':True,'native_stub_is_not_a_method_consumer':expected['field']in ('GetHLine','GetVLine')}



def validated_callback_slots(body,base,spec,memory=None):



    """Return exactly the catalog slots whose exact C providers are active."""



    data=catalog()



    if spec.get('source_sha256')!=SOURCE_SHA256 or base!=int(data['base'],16):_fail('original source/base mismatch')



    if len(body)!=data['body_bytes']or _sha(body)!=data['body_sha256']:_fail('original body hash mismatch')



    functions={f['name']:f for f in spec['functions']}



    starts={int(f['start'],16):f for f in spec['functions']}



    allowed={int(r['address'],16):r for r in data['slots']};active={}



    for at,row in allowed.items():



        target=int(row['original_target'],16);provider=row['provider'];f=functions.get(provider)



        if target in starts and starts[target]['name']!=provider:_fail('known slot target has wrong provider name')



        if f is not None:



            if int(f['start'],16)!=target or int(f['end'],16)!=int(row['provider_end'],16):_fail('provider entry/range mismatch: '+provider)



            active[at]=row



        elif any(int(other['start'],16)<=target<int(other['end'],16)for other in spec['functions']):



            _fail('known callback is inside an incompatible recovered provider range')



    selected={}



    for row in spec.get('ROM_provider_slots',[]):



        try:at=int(row['address'],16)



        except (KeyError,TypeError,ValueError):_fail('selection has invalid address')



        if at in selected:_fail('duplicate selected slot: '+hex(at))



        if at not in allowed:_fail('unknown selected slot: '+hex(at))



        expected=allowed[at]



        for key in ['original_target','provider','kind']:



            if row.get(key)!=expected[key]:_fail('selection target/provider/type mismatch: '+hex(at)+' '+key)



        for key in ['initialized_RAM_address','table','index','count','native_consumer']:



            if key in row and row[key]!=expected.get(key):_fail('selection evidence metadata mismatch: '+key)



        if at not in active:_fail('selected slot provider is not recovered: '+expected['provider'])



        selected[at]=row



    if set(selected)!=set(active):_fail('missing known active slots: '+','.join(hex(at)for at in sorted(set(active)-set(selected))))



    if not active:return {}



    if memory is None or memory.base!=base or memory.body!=body:_fail('active slots require the actual native Image/CFG')



    copy=_copy_proof(memory,data['initialized_data_copy'])



    consumers={int(row['start'],16):_USB_proof(memory,row)for row in data['USB_consumers']}



    consumers.update({int(row['start'],16):_USB_standard_proof(memory,row)for row in data['USB_standard_consumers']})



    consumers.update({int(row['start'],16):_USB_CBI_proof(memory,row)for row in data['USB_CBI_consumers']})



    _routine(memory,data['USB_diagnostic'])



    result={}



    for at,row in active.items():



        target=int(row['original_target'],16)



        if at&3 or not base<=at<=base+len(body)-4 or struct.unpack_from('<I',body,at-base)[0]!=target:



            _fail('input word differs from catalog')



        if row['kind']=='GAL_GC_framebuffer_initialization':



            offset=at-int(copy['ROM_first'],16);ram=int(row['initialized_RAM_address'],16)



            if offset!=int(row['initialization_offset'],16)or ram!=int(copy['RAM_first'],16)+offset or not 0<=offset<int(copy['RAM_end'],16)-int(copy['RAM_first'],16):



                _fail('ROM to initialized RAM offset mismatch')



            proof={**copy,'ROM_to_RAM_offset':hex(offset),'initialized_RAM_address':hex(ram)}



            if 'typed_field'in row:proof['typed_field']=_raster_typed_field_proof(memory,data,row)



            if 'public_GAL_field'in row:proof['typed_field']=_GAL_public_field_proof(memory,data,row)



            if 'gc_lifecycle_field'in row:proof['typed_field']=_GC_lifecycle_proof(memory,data,row)

            if 'remaining_transfer_field'in row:proof['typed_field']=_remaining_transfer_proof(memory,data,row)



        else:



            proof=consumers[int(row['native_consumer'],16)]



            if row['table']!=proof['table']or row['count']!=proof['count']or not 0<=row['index']<row['count']or at!=int(row['table'],16)+4*row['index']:



                _fail('USB table/index metadata mismatch')



        result[at]={'original_target':row['original_target'],'table_kind':row['kind'],'provider':row['provider'],



            'evidence':'profiles/typed-rom-callbacks-9288s.json','catalog_sha256':_sha(CATALOG.read_bytes()),



            'C_signature':row['C_signature'],'native_consumer_proof':proof}



    from typed_audio_api import validated_audio_API_slots
    audio=validated_audio_API_slots(body,base,spec)
    if set(result)&set(audio):_fail('Audio API overlaps existing callback catalog')
    result.update(audio)
    return result







def validate_C_callback_contracts(spec,slots,source_root,out):



    """Check typed catalog contracts against the actual selected C definitions."""



    from c_type_introspection import parse_fresh



    out=Path(out);out.mkdir(parents=True,exist_ok=True);source_root=Path(source_root)



    functions={f['name']:f for f in spec['functions']};rows={};proof=[]



    for at,slot in sorted(slots.items()):



        name=slot['provider'];path=(source_root/functions[name]['source']).resolve()



        if path not in rows:rows[path]=parse_fresh(path,out)



        actual=[d for d in rows[path]['declarations']if d['name']==name and d['definition']]



        if len(actual)!=1 or actual[0]['signature']!=slot['C_signature']:_fail('actual C provider signature differs: '+name)



        proof.append({'address':hex(at),'provider':name,'actual_C_signature':actual[0]['signature'],



            'actual_source':str(path),'source_sha256':rows[path]['source_sha256']})



    return proof







def rewrite_ROM_incbin(line,pointer_names,base):



    """Split one actual incbin into untouched spans and typed .long symbols."""



    if not line.startswith('.incbin "original-body.bin",'):return None



    fields=line.split(',');offset,length=int(fields[1]),int(fields[2]);last=offset+length;cursor=offset



    result=[];references=[]



    for absolute,name in sorted(pointer_names.items()):



        at=absolute-base



        if not offset<=at<last:continue



        if at+4>last:raise ValueError('typed ROM slot crosses original incbin boundary')



        if cursor<at:result.append(f'.incbin "original-body.bin", {cursor}, {at-cursor}')



        result.append(f'.long {name}');references.append({'address':hex(absolute),'provider':name});cursor=at+4



    if cursor<last:result.append(f'.incbin "original-body.bin", {cursor}, {last-cursor}')



    return result,references



