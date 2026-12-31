"""Typed AppEntry fields for the two factory course lists, preserving file launch."""
from pathlib import Path
import hashlib,struct,subprocess,re
from c_type_introspection import parse_one
from typed_builtin_apps import SOURCE_SHA256,BODY_SHA256,PFUN
from link_c_module import config

NAME='native_diagnostic_Run'
SOURCE='diagnostic_run.c'
ENTRY={'name':NAME,'start':'0x205a29a','end':'0x205a2f8','source':SOURCE,'return':'int','C_entry_type':'int (int)','C_entry_return_type':'int'}
TABLE=0x21e4150
COUNT=17
STRIDE=344
END=TABLE+COUNT*STRIDE
FACTORY_TABLE='ae79020191f77466556bbb71d41356bedc5fa5988c6a8f0270c032e095a6b1ac'
DEPENDENCIES={'native_uart_demo_Run':0x205a762,'native_diagnostic_Build':0x205a23c,
 'native_gui_CreateMainWindow':0x203074c,'native_gui_GetMessage':0x2037720,
 'native_gui_TranslateMessage':0x20385ec,'native_gui_DispatchMessage':0x20380ba,
 'native_gui_MainWindowCleanup':0x20306f2}
digest=lambda b:hashlib.sha256(b).hexdigest()

def selectors():
    return [dict(address=hex(TABLE+i*STRIDE+4),original_target=ENTRY['start'],provider=NAME,
                 registry_index=i,attr=2 if i<8 else 3,kind='course_AppEntry_PFUN') for i in range(COUNT)]

def factory_table(body,base):
    if base!=0x2000000 or digest(body)!=BODY_SHA256:
        raise ValueError('course AppEntry requires original body')
    table=body[TABLE-base:END-base]
    if digest(table)!=FACTORY_TABLE or END!=0x21e5828:
        raise ValueError('factory course records changed')
    for row in selectors():
        pos=row['registry_index']*STRIDE
        if table[pos]!=row['attr'] or struct.unpack_from('<I',table,pos+4)[0]!=int(row['original_target'],16):
            raise ValueError('factory course type or target differs')
    return table

def validated_course_slots(body,base,spec,memory):
    selected=spec.get('ROM_course_app_slots',[])
    overlaps=[f for f in spec['functions'] if f['name']==NAME or
              int(f['start'],16)<0x205a2f8 and int(f['end'],16)>0x205a29a]
    if not selected and not overlaps:return {}
    if selected!=selectors() or overlaps!=[ENTRY] or spec['source_sha256']!=SOURCE_SHA256:
        raise ValueError('course AppEntry requires all 17 exact PFUN fields and the diagnostic provider')
    factory_table(body,base)
    if memory is None or memory.base!=base or memory.body!=body:
        raise ValueError('course AppEntry verification requires the original instruction image')
    # Flag nonzero branches into the file loader. Only attr==0 uses the PFUN
    # member of the ACTIVE record. These course rows have attr==2 or attr==3.
    if body[0x4091a:0x4094e].hex()!='53d130ccf42004680d19246cc0d1b0c7f43c53d138ccf622375200c00ec0041c0a1e146cc0d1b0c7f43c53d134ccf4300407362e':
        raise ValueError('original Home dispatch guard differs')
    if memory.decode(0x2040922).target!=0x204093c or memory.decode(0x2040934).target!=0x2042540:
        raise ValueError('original Home branch or file launch differs')
    starts={f['name']:int(f['start'],16) for f in spec['functions']}
    for n,at in DEPENDENCIES.items():
        if starts.get(n)!=at:raise ValueError('missing actual diagnostic dependency '+n)
    return {int(row['address'],16):dict(original_target=row['original_target'],
            table_kind=row['kind'],course_app_provider=NAME,registry_index=row['registry_index'],
            registry_base=hex(TABLE),registry_stride=STRIDE,field_offset=4,attr=row['attr'],
            PFUN_C_signature=PFUN,evidence='AppEntry PFUN +4 stored, nonzero attr uses file dispatch at 02040934')
            for row in selected}

def emit_registry(body,base,slots,source_root,out):
    if not slots:return []
    table=factory_table(body,base)
    out=Path(out);source=Path(source_root)/SOURCE
    cache=out/'course-C-types'
    cache.mkdir(exist_ok=True)
    parsed=parse_one(source,cache,False)
    actual=[d for d in parsed['declarations']if d['name']==NAME and d['definition']]
    if len(actual)!=1 or actual[0]['signature']!=PFUN or 'NakedAttr'in actual[0]['attributes']:
        raise ValueError('course PFUN provider lacks an ordinary int(int) definition')
    lines=['/* Generated from the validated course records. No dispatch override. */',
           '#include "native_registry.h"',f'extern int {NAME}(int);',
           '__attribute__((used,aligned(4),section(".native_course_apps")))',
           f'const native_app_record native_course_apps[{COUNT}]={{']
    def values(data):return '{'+','.join(str(b)for b in data)+'}'
    for i in range(COUNT):
        b=table[i*STRIDE:(i+1)*STRIDE]
        lines.extend(['{.attr='+str(b[0])+',.reserved='+values(b[1:4])+',.entry='+NAME+',',
                       '.filename='+values(b[8:308])+',',
                       '.title='+values(b[308:340])+',.icon='+str(struct.unpack_from('<i',b,340)[0])+'},'])
    lines.append('};')
    (out/'native_course_registry.c').write_bytes(('\n'.join(lines)+'\n').encode('ascii'))
    return [dict(provider=NAME,actual_C_signature=actual[0]['signature'],source_sha256=digest(source.read_bytes()))]

def split_course_data(text,enabled):
    if not enabled:return text
    anchor='.incbin "original-body.bin", 630784, 1365472'
    if text.count(anchor)!=1:raise ValueError('course data input range mismatch')
    return text.replace(anchor,
        f'.incbin "original-body.bin", 630784, {TABLE-0x209a000}\n'
        '.section .native_after_course_apps,"a",@progbits\n'
        f'.incbin "original-body.bin", {END-0x2000000}, {0x21e75e0-END}')

def course_layout(layout,enabled):
    if not enabled:return layout
    original=' .native_rodata_head : { *(.native_rodata_head) }'
    if layout.count(original)!=1:raise ValueError('unexpected course region')
    return layout.replace(original,original+'\n'
        ' ASSERT(. == 0x21e4150, "course AppEntry address changed")\n'
        ' .native_course_apps : { *(.native_course_apps) }\n'
        ' ASSERT(. == 0x21e5828, "course AppEntry extent changed")\n'
        ' .native_after_course_apps : { *(.native_after_course_apps) }')

def verify_course_registry(body,base,slots,source_root,out,found,rebuilt):
    if not slots:return None
    before=factory_table(body,base)
    expected=bytearray(before)
    target=found[NAME]
    if found.get('native_course_apps')!=TABLE or target==0x205a29a:
        raise ValueError('course AppEntry array address or target differs')
    out=Path(out)
    source=out/'native_course_registry.c'
    obj=out/'native_course_registry.o'
    parsed=parse_one(source,out/'course-C-types',False,[Path(source_root)])
    refs=[r for r in parsed['function_references']if r['caller']=='initializer:native_course_apps']
    if [(r['callee'],r['visible_type'])for r in refs]!=[(NAME,'int (int)')]*COUNT:
        raise ValueError('course registry does not use exact C PFUN declarations')
    rel=subprocess.check_output([str(config.TOOLCHAIN/'llvm-readelf.exe'),'-r','--wide',str(obj)],text=True)
    section="Relocation section '.rela.native_course_apps'"
    if rel.count('Relocation section ')!=1 or section not in rel or rel.count('R_S1C33_')!=COUNT:
        raise ValueError('course registry relocation section differs')
    rows=re.findall(r'^([0-9a-fA-F]{8})\s+[0-9a-fA-F]+\s+R_S1C33_32\s+[0-9a-fA-F]+\s+(\w+)\s+\+\s+0\s*$',rel,re.M)
    if [(int(addr,16),name)for addr,name in rows]!=[(i*STRIDE+4,NAME)for i in range(COUNT)]:
        raise ValueError('course registry object relocations differ from the 17 typed PFUNs')
    positions=sorted(slots)
    if positions!=[TABLE+i*STRIDE+4 for i in range(COUNT)]:raise ValueError('course PFUN selection differs')
    for at in positions:struct.pack_into('<I',expected,at-TABLE,target)
    actual=rebuilt[TABLE-base:END-base]
    if actual!=expected:raise ValueError('course target or non-PFUN bytes changed')
    return dict(result='PASS',factory_sha256=digest(before),linked_sha256=digest(actual),
        provider=NAME,target=hex(target),records=COUNT,word_positions=list(map(hex,positions)),
        non_PFUN_identical_bytes=len(before)-4*COUNT,object_relocations=COUNT,PFUN_C_signature=PFUN,
        source_sha256=digest(source.read_bytes()),object_sha256=digest(obj.read_bytes()),
        scope='Stored address fields only. No type-zero route added for these nonzero-attribute records.')

