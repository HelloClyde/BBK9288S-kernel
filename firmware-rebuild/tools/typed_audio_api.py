"""Position and genuine SDK provenance for the pinned public Audio API."""
from pathlib import Path
import hashlib,json,struct
SOURCE='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
BODY='391e92469c273c6bf602179714e607baa5c18092db27595dc413a450b0f337e0'
RT_SHA='87dd69c5336847581db563f7ce4cf29fb92e5b6502bef94f9dc0e00fa3979904'
TABLE_SHA='f7a318c791d9b303e3dbf8d6c4a84d11428e6a2a316fe45cf468d40b57cc9b5d'
ROWS=[{'address': '0x200023c', 'original_target': '0x20882a4', 'provider': 'native_audio_CloseAll', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 2, 'count': 30, 'SDK_member': 'CloseAll'}, {'address': '0x2000260', 'original_target': '0x208897e', 'provider': 'native_audio_GetStatus', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 11, 'count': 30, 'SDK_member': 'GetStatus'}, {'address': '0x2000274', 'original_target': '0x208ae00', 'provider': 'native_audio_DriverSetVolume', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 16, 'count': 30, 'SDK_member': 'SetVolume'}]
SIGNATURES={
 'native_audio_CloseAll':{'return':'short','parameters':[],'variadic':False,'unspecified_parameters':False},
 'native_audio_GetStatus':{'return':'short','parameters':['int','struct tagAUDIOSTATUS *'],'variadic':False,'unspecified_parameters':False},
 'native_audio_DriverSetVolume':{'return':'void','parameters':['int'],'variadic':False,'unspecified_parameters':False}}
def validated_audio_API_slots(body,base,spec):
    selected=spec.get('ROM_audio_API_slots',[])
    names={f['name']:f for f in spec['functions']}
    required=bool({'native_audio_GetStatus','native_audio_CloseAll'}&names.keys())
    if not selected and not required:return {}
    if spec.get('source_sha256')!=SOURCE or base!=0x2000000 or hashlib.sha256(body).hexdigest()!=BODY:
        raise ValueError('Audio API requires the pinned original body')
    if selected!=ROWS:raise ValueError('Audio API selections must match all three exact SDK fields')
    if int.from_bytes(body[0x20c:0x210],'little')!=0x2000234 or hashlib.sha256(body[0x234:0x2ac]).hexdigest()!=TABLE_SHA:
        raise ValueError('Audio API original root/table differs')
    fixture=Path(__file__).resolve().parents[1]/'tests/fixtures/audio-sdk'
    if hashlib.sha256((fixture/'RT_table/RT_Audio.h').read_bytes()).hexdigest()!=RT_SHA:
        raise ValueError('Genuine SDK RT_Audio.h differs')
    source=json.loads((fixture/'PROVENANCE.json').read_text())
    if source['commit']!='38dd15f810dc69e12d754aa4d40480650dc20b5e' or source['existing_pinned22_modified']:
        raise ValueError('Audio SDK provenance differs')
    result={}
    for row in ROWS:
        at=int(row['address'],0);target=int(row['original_target'],0);name=row['provider']
        if name not in names or int(names[name]['start'],0)!=target or struct.unpack_from('<I',body,at-base)[0]!=target:
            raise ValueError('Audio API provider/position mismatch')
        result[at]=dict(original_target=row['original_target'],provider=name,table_kind=row['kind'],
            evidence='tests/fixtures/audio-sdk/PROVENANCE.json',catalog_sha256=TABLE_SHA,
            C_signature=SIGNATURES[name],native_consumer_proof=dict(SDK_record='T_Audio_RelocationTable',SDK_member=row['SDK_member'],
                SDK_offset=row['index']*4,SDK_header_sha256=RT_SHA,SDK_commit=source['commit'],
                original_root='0x200020c',original_table='0x2000234',actual_SDK_type_and_offset_compile_required=True))
    return result
