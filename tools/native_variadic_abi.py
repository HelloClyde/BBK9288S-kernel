"""Known stock sprintf boundary and the pinned C33 variadic call convention.

The last named variadic parameter is stack-passed by this target. Stock
sprintf expects destination R6 and format at entrySP+4, so both parameters
must be named in its C declaration. One named parameter corrupts the call.
This validates an explicit native callable import, not equal-valued data.
"""
SOURCE_SHA256='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
SPRINTF=0x20962b4
ADDRESS_ARGUMENT_TYPES={'unsigned int','int','char *','const char *',
    'unsigned char *','const unsigned char *','void *','const void *'}

def validate_native_variadic_declarations(profile,declarations):
    selected={}
    for namespace in ('imports','bindings'):
        for name,value in profile.get(namespace,{}).items():
            try:address=int(value,16)
            except ValueError:continue
            if address!=SPRINTF:continue
            rows=declarations.get(name,())
            if namespace=='bindings'and not rows:continue
            if not rows:raise ValueError('native sprintf callable import has no actual C declaration: '+name)
            selected[name]=rows
    if selected and profile.get('source_sha256')!=SOURCE_SHA256:
        raise ValueError('native variadic ABI rule belongs to the pinned9288S source')
    evidence=[]
    for name,rows in selected.items():
        for row in rows:
            signature=row['signature']
            if (signature['return']!='int'or not signature['variadic']or signature['unspecified_parameters']
                    or len(signature['parameters'])!=2
                    or any(t not in ADDRESS_ARGUMENT_TYPES for t in signature['parameters'])):
                raise ValueError('native sprintf requires two named address arguments before varargs (destination R6, format entrySP+4): '+name+' in '+row['TU'])
            evidence.append({'name':name,'TU':row['TU'],'original_address':hex(SPRINTF),'actual_C_signature':signature,
                'native_call_contract':{'destination':'R6','format':'entrySP+4','first_variadic_word':'entrySP+8'},
                'one_fixed_argument_is_incompatible':True})
    return evidence
