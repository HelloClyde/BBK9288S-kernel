"""Position and genuine SDK provenance for the pinned public Audio API."""
from pathlib import Path
import hashlib,json,struct
SOURCE='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
BODY='391e92469c273c6bf602179714e607baa5c18092db27595dc413a450b0f337e0'
RT_SHA='87dd69c5336847581db563f7ce4cf29fb92e5b6502bef94f9dc0e00fa3979904'
TABLE_SHA='f7a318c791d9b303e3dbf8d6c4a84d11428e6a2a316fe45cf468d40b57cc9b5d'
ROWS=[{'address': '0x200023c', 'original_target': '0x20882a4', 'provider': 'native_audio_CloseAll', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 2, 'count': 30, 'SDK_member': 'CloseAll'}, {'address': '0x2000260', 'original_target': '0x208897e', 'provider': 'native_audio_GetStatus', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 11, 'count': 30, 'SDK_member': 'GetStatus'}, {'address': '0x2000274', 'original_target': '0x208ae00', 'provider': 'native_audio_DriverSetVolume', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 16, 'count': 30, 'SDK_member': 'SetVolume'}]
ROWS += [
    {'address': '0x2000238', 'original_target': '0x208815e', 'provider': 'native_audio_Close', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 1, 'count': 30, 'SDK_member': 'Close'},
    {'address': '0x2000254', 'original_target': '0x20888b6', 'provider': 'native_audio_Stop', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 8, 'count': 30, 'SDK_member': 'Stop'},
]
ROWS += [
    {'address': '0x2000240', 'original_target': '0x208839a', 'provider': 'native_audio_Seek', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 3, 'count': 30, 'SDK_member': 'Seek'},
    {'address': '0x2000248', 'original_target': '0x20886c8', 'provider': 'native_audio_Record', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 5, 'count': 30, 'SDK_member': 'Record'},
    {'address': '0x200024c', 'original_target': '0x2088798', 'provider': 'native_audio_Pause', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 6, 'count': 30, 'SDK_member': 'Pause'},
    {'address': '0x2000250', 'original_target': '0x208881a', 'provider': 'native_audio_Resume', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 7, 'count': 30, 'SDK_member': 'Resume'},
    {'address': '0x2000258', 'original_target': '0x208892e', 'provider': 'native_audio_Read', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 9, 'count': 30, 'SDK_member': 'Read'},
    {'address': '0x200025c', 'original_target': '0x2088932', 'provider': 'native_audio_Write', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 10, 'count': 30, 'SDK_member': 'Write'},
    {'address': '0x2000264', 'original_target': '0x2088a96', 'provider': 'native_audio_GetMediaInfo', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 12, 'count': 30, 'SDK_member': 'GetMediaInfo'},
    {'address': '0x2000268', 'original_target': '0x2088ace', 'provider': 'native_audio_SetCallBack', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 13, 'count': 30, 'SDK_member': 'SetCallBack'},
    {'address': '0x200026c', 'original_target': '0x2088b26', 'provider': 'native_audio_GetLyric', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 14, 'count': 30, 'SDK_member': 'GetLyric'},
    {'address': '0x2000270', 'original_target': '0x208ae40', 'provider': 'native_audio_DriverMute', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 15, 'count': 30, 'SDK_member': 'Mute'},
    {'address': '0x2000278', 'original_target': '0x208ae38', 'provider': 'native_audio_DriverGetVolume', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 17, 'count': 30, 'SDK_member': 'GetVolume'},
    {'address': '0x200027c', 'original_target': '0x208ae76', 'provider': 'native_audio_DriverSetEQ', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 18, 'count': 30, 'SDK_member': 'SetEQ'},
    {'address': '0x2000280', 'original_target': '0x208ae9e', 'provider': 'native_audio_DriverGetEQ', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 19, 'count': 30, 'SDK_member': 'GetEQ'},
    {'address': '0x2000284', 'original_target': '0x2090586', 'provider': 'native_audio_MSourceOpen', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 20, 'count': 30, 'SDK_member': 'MSourceOpen'},
    {'address': '0x2000288', 'original_target': '0x209058a', 'provider': 'native_audio_MSourceClose', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 21, 'count': 30, 'SDK_member': 'MSourceClose'},
    {'address': '0x2000294', 'original_target': '0x209053e', 'provider': 'native_audio_MStart', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 24, 'count': 30, 'SDK_member': 'MStart'},
    {'address': '0x2000298', 'original_target': '0x2090562', 'provider': 'native_audio_MStop', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 25, 'count': 30, 'SDK_member': 'MStop'},
    {'address': '0x200029c', 'original_target': '0x20902ae', 'provider': 'native_audio_MClose', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 26, 'count': 30, 'SDK_member': 'MClose'},
    {'address': '0x20002a0', 'original_target': '0x208c828', 'provider': 'native_audio_GetFavParam', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 27, 'count': 30, 'SDK_member': 'GetFavParam'},
    {'address': '0x20002a4', 'original_target': '0x208aea6', 'provider': 'native_audio_DriverSetChannel', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 28, 'count': 30, 'SDK_member': 'SetChannel'},
    {'address': '0x20002a8', 'original_target': '0x208aec8', 'provider': 'native_audio_DriverGetChannel', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 29, 'count': 30, 'SDK_member': 'GetChannel'},
]
ROWS += [
    {'address': '0x2000244', 'original_target': '0x20884dc', 'provider': 'native_audio_Play', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 4, 'count': 30, 'SDK_member': 'Play'},
    {'address': '0x2000290', 'original_target': '0x20903c0', 'provider': 'native_audio_MSetChannel', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 23, 'count': 30, 'SDK_member': 'MSetChannel'},
]
ROWS += [
    {'address': '0x2000234', 'original_target': '0x2087cd8', 'provider': 'native_audio_Open', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 0, 'count': 30, 'SDK_member': 'Open'},
    {'address': '0x200028c', 'original_target': '0x2090224', 'provider': 'native_audio_MOpen', 'kind': 'SDK_AUDIO_Public_API', 'table': '0x2000234', 'index': 22, 'count': 30, 'SDK_member': 'MOpen'},
]
SIGNATURES={
 'native_audio_Open':{'return': 'int', 'parameters': ['struct tagAUDIOOPENPARAM *'], 'variadic': False, 'unspecified_parameters': False},
 'native_audio_MOpen':{'return': 'short', 'parameters': ['struct tagMIXEROPENPARAM *'], 'variadic': False, 'unspecified_parameters': False},

 'native_audio_Play':{'return': 'short', 'parameters': ['int', 'struct tagAUDIOPLAYPARAM *'], 'variadic': False, 'unspecified_parameters': False},
 'native_audio_MSetChannel':{'return': 'short', 'parameters': ['int', 'struct tagMIXERSOURCE *', 'int', 'int'], 'variadic': False, 'unspecified_parameters': False},

 'native_audio_Seek':{'return': 'short', 'parameters': ['int', 'long', 'int'], 'variadic': False, 'unspecified_parameters': False},
 'native_audio_Record':{'return': 'short', 'parameters': ['int', 'struct tagAUDIORECORDPARAM *'], 'variadic': False, 'unspecified_parameters': False},
 'native_audio_Pause':{'return': 'short', 'parameters': ['int'], 'variadic': False, 'unspecified_parameters': False},
 'native_audio_Resume':{'return': 'short', 'parameters': ['int'], 'variadic': False, 'unspecified_parameters': False},
 'native_audio_Read':{'return': 'long', 'parameters': ['int', 'void *', 'long'], 'variadic': False, 'unspecified_parameters': False},
 'native_audio_Write':{'return': 'long', 'parameters': ['int', 'const void *', 'long'], 'variadic': False, 'unspecified_parameters': False},
 'native_audio_GetMediaInfo':{'return': 'short', 'parameters': ['int', 'struct tagMEDIAFILEINFO *'], 'variadic': False, 'unspecified_parameters': False},
 'native_audio_SetCallBack':{'return': 'short', 'parameters': ['int', 'int', 'void *'], 'variadic': False, 'unspecified_parameters': False},
 'native_audio_GetLyric':{'return': 'const struct tagLYRICTAG *', 'parameters': ['unsigned long *'], 'variadic': False, 'unspecified_parameters': False},
 'native_audio_DriverMute':{'return': 'void', 'parameters': ['short'], 'variadic': False, 'unspecified_parameters': False},
 'native_audio_DriverGetVolume':{'return': 'int', 'parameters': [], 'variadic': False, 'unspecified_parameters': False},
 'native_audio_DriverSetEQ':{'return': 'void', 'parameters': ['int'], 'variadic': False, 'unspecified_parameters': False},
 'native_audio_DriverGetEQ':{'return': 'int', 'parameters': [], 'variadic': False, 'unspecified_parameters': False},
 'native_audio_MSourceOpen':{'return': 'short', 'parameters': ['struct tagMIXERSOURCE *'], 'variadic': False, 'unspecified_parameters': False},
 'native_audio_MSourceClose':{'return': 'short', 'parameters': ['struct tagMIXERSOURCE *'], 'variadic': False, 'unspecified_parameters': False},
 'native_audio_MStart':{'return': 'short', 'parameters': [], 'variadic': False, 'unspecified_parameters': False},
 'native_audio_MStop':{'return': 'short', 'parameters': [], 'variadic': False, 'unspecified_parameters': False},
 'native_audio_MClose':{'return': 'short', 'parameters': [], 'variadic': False, 'unspecified_parameters': False},
 'native_audio_GetFavParam':{'return': 'void *', 'parameters': [], 'variadic': False, 'unspecified_parameters': False},
 'native_audio_DriverSetChannel':{'return': 'void', 'parameters': ['int'], 'variadic': False, 'unspecified_parameters': False},
 'native_audio_DriverGetChannel':{'return': 'int', 'parameters': [], 'variadic': False, 'unspecified_parameters': False},

 'native_audio_Close':{'return':'short','parameters':['int'],'variadic':False,'unspecified_parameters':False},
 'native_audio_Stop':{'return':'short','parameters':['int'],'variadic':False,'unspecified_parameters':False},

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
    if selected!=ROWS:raise ValueError('Audio API selections must match all 30 exact SDK fields')
    if int.from_bytes(body[0x20c:0x210],'little')!=0x2000234 or hashlib.sha256(body[0x234:0x2ac]).hexdigest()!=TABLE_SHA:
        raise ValueError('Audio API original root/table differs')
    fixture=Path(__file__).resolve().parents[1]/'tests/fixtures/audio-sdk'
    if hashlib.sha256((fixture/'RT_table/RT_Audio.h').read_bytes()).hexdigest()!=RT_SHA:
        raise ValueError('Pinned RT_Audio.h fixture differs')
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
