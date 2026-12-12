"""Independently pinned Timesetup int(void) slot, separate from PFUN int(int).

This ordinary C helper has no original entry address. Only its exact SDK slot
may select it; other references to the stock address retain the primary.
"""
from pathlib import Path
import hashlib
SOURCE_SHA256='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
BODY_SHA256='391e92469c273c6bf602179714e607baa5c18092db27595dc413a450b0f337e0'
OWNER='native_time_settings';HELPER='native_time_settings_API'
SLOT=0x2000a5c;TARGET=0x206b0fa
SUPPORT={'name':HELPER,'source':'time_application.c','owner':OWNER,'role':'slot_specific_API_adapter'}
SELECTION={'address':hex(SLOT),'original_target':hex(TARGET),'original_symbol':'native_gui_TimeSetup',
 'provider':HELPER,'owning_provider':OWNER,'table':'gui','index':462,'kind':'SDK_GUI_Timesetup_int_void'}
SIGNATURE={'return':'int','parameters':[],'variadic':False,'unspecified_parameters':False}
PFUN={'return':'int','parameters':['int'],'variadic':False,'unspecified_parameters':False}

from typed_C_support import ordinary_C_support

def selected_API_adapters(spec,api_spec):
    helpers=ordinary_C_support(spec)
    owners=[f for f in spec['functions']if f['name']==OWNER]
    selections=spec.get('ROM_API_slot_adapters',[])
    if not owners and not selections:return {}
    if spec['source_sha256']!=SOURCE_SHA256 or api_spec['source_sha256']!=SOURCE_SHA256:
        raise ValueError('exact API adapter requires pinned original input')
    if HELPER not in helpers or selections!=[SELECTION]:raise ValueError('missing or non-exact SDK Timesetup adapter selection')
    tables=[t for t in api_spec['api_tables']if t['id']=='gui']
    if len(tables)!=1:raise ValueError('SDK GUI table is not unique')
    table=tables[0];entry=table['entries'][462]
    if int(table['address'],16)!=0x2000324 or len(table['entries'])!=table['count'] or not 462<len(table['entries']):
        raise ValueError('SDK GUI table layout differs')
    if int(entry['offset'],16)!=0x738 or entry['name']!='TimeSetup' or entry['symbol']!=SELECTION['original_symbol'] or int(entry['address'],16)!=TARGET:
        raise ValueError('SDK Timesetup exact table field differs')
    if int(table['address'],16)+4*462!=SLOT:raise ValueError('SDK Timesetup fixed slot differs')
    return {SLOT:dict(SELECTION)}

def validated_API_adapter_slots(body,base,spec,api_spec):
    selections=selected_API_adapters(spec,api_spec)
    if not selections:return {}
    if base!=0x2000000 or hashlib.sha256(body).hexdigest()!=BODY_SHA256:
        raise ValueError('exact API adapter requires the original body')
    if int.from_bytes(body[SLOT-base:SLOT-base+4],'little')!=TARGET:
        raise ValueError('original SDK Timesetup word differs')
    return selections

def validate_API_adapter_C_types(spec,selections,source_root,out):
    if not selections:return []
    from c_type_introspection import parse_one
    source_root,out=Path(source_root),Path(out);out.mkdir(parents=True,exist_ok=True)
    owner=next(f for f in spec['functions']if f['name']==OWNER)
    source=(source_root/owner['source']).resolve()
    parsed=parse_one(source,out,False)
    definitions={d['name']:d for d in parsed['declarations']if d['definition']and d['storage']!='static'}
    for name,signature in ((HELPER,SIGNATURE),(OWNER,PFUN)):
        decl=definitions.get(name)
        if not decl or decl['signature']!=signature or 'NakedAttr'in decl['attributes']:
            raise ValueError('SDK adapter/primary must have their distinct actual ordinary C types: '+name)
    return [{'address':hex(SLOT),'provider':HELPER,'actual_C_signature':SIGNATURE,
      'primary_provider':OWNER,'primary_C_signature':PFUN,'source':str(source),
      'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'ordinary_C_helper_not_original_entry':True}]
