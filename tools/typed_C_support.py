"""Named ordinary C adapters have no factory entry and no CPU ASM role."""
from pathlib import Path
TIME={'name':'native_time_settings_API','source':'time_application.c','owner':'native_time_settings','role':'slot_specific_API_adapter'}
RTC={'name':'native_rtc_read_calendar_words','source':'rtc_datetime.c','owner':'native_rtc_GetCurrDateTime','role':'legacy_FS_word_pointer_adapter'}
FORMAT={'name':'native_format_sprintf_words','source':'runtime_format.c','owner':'native_runtime_sprintf','role':'legacy_variadic_word_address_adapter'}
USB_READ={'name':'native_usb_BlockReadCAdapter','source':'fs_block_dispatch.c','owner':'native_fs_block_read','role':'legacy_USB_unsigned_status_adapter'}
USB_WRITE={'name':'native_usb_BlockWriteCAdapter','source':'fs_block_dispatch.c','owner':'native_fs_block_write','role':'legacy_USB_unsigned_status_adapter'}
FACTS=((TIME,0x206b0fa),(RTC,0x2004f34),(FORMAT,0x20962b4),(USB_READ,0x2081e62),(USB_WRITE,0x2081ec0))
FORMAT_CORE='native_format_core'
FORMAT_TYPES={
 'native_runtime_sprintf':{'return':'int','parameters':['char *','const char *'],'variadic':True,'unspecified_parameters':False},
 'native_format_sprintf_words':{'return':'int','parameters':['unsigned int','unsigned int'],'variadic':True,'unspecified_parameters':False},
 'native_format_core':{'return':'int','parameters':['unsigned int','void *','const char *','const unsigned int *'],'variadic':False,'unspecified_parameters':False}}

def ordinary_C_support(spec):
    functions={f['name']:f for f in spec['functions']};expected={}
    for row,address in FACTS:
        if row['owner']not in functions:continue
        owner=functions[row['owner']]
        if int(owner['start'],16)!=address or Path(owner['source']).name!=row['source']:
            raise ValueError('ordinary C helper has no exact compiled primary: '+row['name'])
        if row==FORMAT:
            core=functions.get(FORMAT_CORE)
            if not core or int(core['start'],16)!=0x20962e6 or Path(core['source']).name!='runtime_format.c':
                raise ValueError('variadic word adapter requires its exact recovered shared core')
        expected[row['name']]=row
    selected={}
    for row in spec.get('C_support',[]):
        name=row.get('name')
        if name not in expected or name in selected or row!=expected[name]:
            raise ValueError('unsupported or duplicated ordinary C helper role/schema')
        if name in functions or name in spec.get('bindings',{})or name in spec.get('imports',{}):
            raise ValueError('ordinary C helper cannot masquerade as an original entry or alias/import')
        selected[name]=row
    if set(selected)!=set(expected):raise ValueError('missing required ordinary C adapter declaration')
    return selected

def ordinary_C_support_targets(spec):
    """Allowed executable transfers are role-specific; owner is ROM identity."""
    return {name:({FORMAT_CORE}if row==FORMAT else{row['owner']})
            for name,row in ordinary_C_support(spec).items()}

def validate_ordinary_C_support_C_types(spec,definitions,parsed_rows):
    selected=ordinary_C_support(spec)
    proof=[]
    references=[ref for row in parsed_rows for ref in row['function_references']]
    if FORMAT['name']in selected:
        functions={f['name']:f for f in spec['functions']}
        references=[ref for row in parsed_rows for ref in row['function_references']]
        for name,expected in FORMAT_TYPES.items():
            declaration=definitions.get(name)
            if (not declaration or declaration['signature']!=expected or not declaration['definition']
                or declaration['storage']=='static'or'NakedAttr'in declaration['attributes']
                or declaration.get('contains_inline_assembly',True)):
                raise ValueError('variadic primary/word adapter/core must have exact distinct ordinary C types without ASM: '+name)
            if name in [FORMAT['name'],FORMAT['owner']]:
                callees=[r['callee']for r in references if r['caller']==name]
                if callees.count(FORMAT_CORE)!=1 or set(callees)-{FORMAT_CORE,'__builtin_va_start','__builtin_va_end'}:
                    raise ValueError('variadic adapters must each call the recovered common core exactly once')
            proof.append({'name':name,'actual_C_signature':expected,'ordinary_C_without_assembly':True,
              'two_named_variadic_arguments':expected['variadic'],'source':declaration['TU']})
    for row in(USB_READ,USB_WRITE):
        if row['name']not in selected:continue
        for name,ret in((row['name'],'unsigned int'),(row['owner'],'int')):
            expected={'return':ret,'parameters':['unsigned int']*4,'variadic':False,'unspecified_parameters':False}
            declaration=definitions.get(name)
            if(not declaration or declaration['signature']!=expected or not declaration['definition']or
               declaration['storage']=='static'or'NakedAttr'in declaration['attributes']or declaration.get('contains_inline_assembly',True)):
                raise ValueError('USB status adapter/primary must have exact distinct ordinary C types: '+name)
            proof.append({'name':name,'actual_C_signature':expected,'ordinary_C_without_assembly':True,'source':declaration['TU']})
        callees=[r['callee']for r in references if r['caller']==row['name']]
        if callees!=[row['owner']]:raise ValueError('USB status adapter must call its exact recovered owner once')
    return proof
