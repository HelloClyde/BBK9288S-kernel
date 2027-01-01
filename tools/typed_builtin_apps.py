"""Exact SDK AppEntry PFUN fields, never arbitrary equal-valued ROM words.

These slots are emitted by native_registry.c, not by an incbin rewrite. Only
actual recovered int(int) C definitions may replace a known AppEntry field.
The 19-record schema and original PFUN consumer are independently pinned.
"""
from pathlib import Path
import hashlib, json, re, struct, subprocess
from link_c_module import ROOT, config
from c_type_introspection import parse_one

SOURCE_SHA256 = '767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
BODY_SHA256 = '391e92469c273c6bf602179714e607baa5c18092db27595dc413a450b0f337e0'
REGISTRY_PROFILE = ROOT/'firmware-rebuild/profiles/9288s-20060802.json'
REGISTRY_PROFILE_SHA256 = '2210450d127820f3ea54aff690e2086520d99e8168f7d4cdf49cb3821bdf7fca'
PFUN = {'return': 'int', 'parameters': ['int'], 'variadic': False, 'unspecified_parameters': False}
TABLE, STRIDE, COUNT, ENTRY_OFFSET = 0x21e75e0, 344, 19, 4
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

def registry_facts(body, base):
    if base != 0x2000000 or len(body) != 2523268 or hashlib.sha256(body).hexdigest() != BODY_SHA256:
        raise ValueError('builtin AppEntry requires the exact original body')
    if sha(REGISTRY_PROFILE) != REGISTRY_PROFILE_SHA256:
        raise ValueError('builtin AppEntry original registry profile changed')
    native = json.loads(REGISTRY_PROFILE.read_text(encoding='utf-8'))
    table = native['registry']
    if native['source_sha256'] != SOURCE_SHA256 or (int(table['address'], 16), table['stride'], table['entry_offset']) != (TABLE, STRIDE, ENTRY_OFFSET):
        raise ValueError('builtin AppEntry fixed schema differs')
    records = table['records']
    if len(records) != COUNT:
        raise ValueError('builtin AppEntry count differs')
    for index, row in enumerate(records):
        at = TABLE + index*STRIDE
        if row['index'] != index or struct.unpack_from('<I', body, at-base+ENTRY_OFFSET)[0] != int(row['entry'], 16):
            raise ValueError('builtin AppEntry original record/target differs')
        title = body[at-base+308:at-base+340].split(b'\0', 1)[0].decode('gbk')
        if title != row['caption']:
            raise ValueError('builtin AppEntry original caption differs')
    return records

# The display order of the first twelve applications differs from
# the physical image sequence. Name every consumer and its original field.
BUILTIN_ICON_FIELDS = {
    0: (0x21e5b10, 'BBK_BUILTIN_IMAGE(contemporary)'),
    1: (0x21e5d20, 'BBK_BUILTIN_IMAGE(bilingual)'),
    2: (0x21e5f30, 'BBK_BUILTIN_IMAGE(vocabulary)'),
    3: (0x21e6560, 'BBK_BUILTIN_IMAGE(english_chinese)'),
    4: (0x21e6350, 'BBK_BUILTIN_IMAGE(modern_chinese)'),
    5: (0x21e6770, 'BBK_BUILTIN_IMAGE(idioms)'),
    6: (0x21e6b90, 'BBK_BUILTIN_IMAGE(phrases)'),
    7: (0x21e6140, 'BBK_BUILTIN_IMAGE(new_words)'),
    8: (0x21e6980, 'BBK_BUILTIN_IMAGE(chinese_english)'),
    9: (0x21e6da0, 'BBK_BUILTIN_IMAGE(classical)'),
    10: (0x21e6fb0, 'BBK_BUILTIN_IMAGE(search)'),
    11: (0x21e71c0, 'BBK_BUILTIN_IMAGE(downloads)'),
    12: (0x2233c18, 'BBK_PLAYLIST_IMAGE(player)'),
    13: (0x221e7c8, 'BBK_OPTION_GRAPHIC(settings_icon)'),
    15: (0x2231520, 'BBK_FILES_IMAGE(icon)'),
    16: (0x22300d4, 'BBK_TIME_IMAGE(icon)'),
    18: (0x21e73d0, 'BBK_BUILTIN_IMAGE(format)'),
}

def emit_builtin_registry(body, base, directory):
    from rebuild_native import emit_app_registry
    rows = registry_facts(body, base)
    reg = dict(address=TABLE, records=rows)
    emit_app_registry(body, base, reg, directory, icon_fields=BUILTIN_ICON_FIELDS)

def validated_builtin_slots(body, base, spec, memory):
    if spec.get('source_sha256') != SOURCE_SHA256:
        raise ValueError('builtin AppEntry source mismatch')
    if sha(REGISTRY_PROFILE) != REGISTRY_PROFILE_SHA256:
        raise ValueError('builtin AppEntry original registry profile changed')
    candidates = json.loads(REGISTRY_PROFILE.read_text(encoding='utf-8'))['registry']['records']
    touches = any(int(f['start'],16) <= int(row['entry'],16) < int(f['end'],16)
                  for row in candidates for f in spec['functions'])
    # API-only isolated validators need no new body/CFG requirement when no
    # builtin implementation is active. The first active slot is all-or-none.
    if not touches and not spec.get('ROM_builtin_app_slots'):
        return {}
    records = registry_facts(body, base)
    if memory is None or memory.body != body or memory.base != base:
        raise ValueError('builtin AppEntry requires the actual original instruction image')
    # The selected record's PFUN is loaded from +4; delayed CALL passes hWnd
    # alone in R6. These exact instructions are not a guessed generic ABI.
    load, call, delay = (memory.decode(at) for at in (0x2040944, 0x204094a, 0x204094c))
    preserved_window = memory.decode(0x2040106)
    if (load.word, load.ext, call.word, call.ext, delay.word, delay.ext) != (0x30f4, (0x1153, 0xc34), 0x0704, (), 0x2e36, ()) or (preserved_window.word,preserved_window.ext)!=(0x2e63,()):
        raise ValueError('builtin AppEntry PFUN consumer changed')
    functions = {int(f['start'], 16): f for f in spec['functions']}
    expected = {}
    for index, record in enumerate(records):
        target = int(record['entry'], 16)
        function = functions.get(target)
        if function is None:
            if any(int(f['start'], 16) < target < int(f['end'], 16) for f in spec['functions']):
                raise ValueError('builtin AppEntry enters a recovered provider interior')
            continue
        address = TABLE+index*STRIDE+ENTRY_OFFSET
        expected[address] = {'address': hex(address), 'original_target': hex(target),
            'original_symbol': record['symbol'], 'provider': function['name'],
            'registry_index': index, 'kind': 'builtin_AppEntry_PFUN'}
    selected = {}
    for row in spec.get('ROM_builtin_app_slots', []):
        try:
            address = int(row['address'], 16)
        except (KeyError, ValueError, TypeError) as error:
            raise ValueError('invalid builtin AppEntry selection') from error
        if address in selected or address not in expected or row != expected[address]:
            raise ValueError('builtin AppEntry selection is not an exact active PFUN field')
        selected[address] = row
    if set(selected) != set(expected):
        raise ValueError('missing active builtin AppEntry PFUN selection')
    return {at: {'original_target': row['original_target'], 'table_kind': row['kind'],
        'builtin_app_provider': row['provider'], 'original_symbol': row['original_symbol'],
        'registry_index': row['registry_index'], 'registry_base': hex(TABLE), 'registry_stride': STRIDE,
        'field_offset': ENTRY_OFFSET, 'PFUN_C_signature': PFUN,
        'evidence': 'SDK AppEntry + pinned profiles/9288s-20060802.json + exact Home PFUN consumer',
        'native_consumer_proof': {'selected_entry': '0x22a6c34', 'call': '0x204094a',
            'delay_argument': '0x204094c', 'argument_R6': 'window hWnd from preserved R3',
            'declared_SDK_PFUN': 'int (*)(int)', 'raw_consumer_bytes': '53d134ccf4300407362e'}}
        for at, row in selected.items()}

def validate_builtin_C_contracts(spec, slots, source_root, out):
    source_root, out = Path(source_root), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    functions = {f['name']: f for f in spec['functions']}
    cache = out/'actual-C-types'
    cache.mkdir(exist_ok=True)
    parsed, result = {}, []
    for at, row in sorted(slots.items()):
        name = row['builtin_app_provider']
        source = (source_root/functions[name]['source']).resolve()
        if source not in parsed:
            parsed[source] = parse_one(source, cache, False)
        definitions = [d for d in parsed[source]['declarations'] if d['name'] == name and d['definition']]
        if len(definitions) != 1 or definitions[0]['signature'] != PFUN or 'NakedAttr' in definitions[0]['attributes']:
            raise ValueError('builtin AppEntry provider is not an ordinary actual int(int) C definition: '+name)
        result.append({'address': hex(at), 'provider': name, 'actual_C_signature': definitions[0]['signature'],
                       'source': str(source), 'source_sha256': sha(source)})
    return result

def verify_builtin_C_registry(body, base, spec, slots, source_root, directory, found, rebuilt):
    """Check actual C types and all 19 four-byte symbolic object relocations."""
    records = registry_facts(body, base)
    directory, source_root = Path(directory), Path(source_root)
    cache = directory/'builtin-registry-C-types'
    cache.mkdir(exist_ok=True)
    source, obj = directory/'native_registry.c', directory/'native_registry.o'
    actual = parse_one(source, cache, False, [source_root])
    source_text = source.read_text('ascii')
    icon_fields = []
    for index, (expected_icon, member) in BUILTIN_ICON_FIELDS.items():
        if source_text.count('.icon='+member+'},') != 1:
            raise ValueError('missing builtin icon field '+member)
        offset = TABLE + index * STRIDE + 340
        if struct.unpack_from('<I', rebuilt, offset-base)[0] != expected_icon:
            raise ValueError('builtin icon object offset differs from its original address')
        icon_fields.append(dict(index=index, slot=hex(offset), member=member, address=hex(expected_icon)))
    references = [r for r in actual['function_references'] if r['caller'] == 'initializer:native_builtin_apps']
    if [r['callee'] for r in references] != [r['symbol'] for r in records] or any(r['visible_type'] != 'int (int)' for r in references):
        raise ValueError('builtin registry is not emitted with all19 actual PFUN declarations')
    probe = cache/'SDK-AppEntry-PFUN-probe.c'
    probe.write_text('#include "native_registry.h"\n'
        '_Static_assert(__builtin_types_compatible_p(native_app_entry,int(*)(int)),"SDK PFUN");\n'
        '_Static_assert(sizeof(native_app_record)==344,"AppEntry extent");\n'
        '_Static_assert(offsetof(native_app_record,entry)==4,"AppEntry PFUN offset");\n'
        '_Static_assert(__builtin_types_compatible_p(__typeof__(((native_app_record*)0)->entry),int(*)(int)),"actual PFUN field");\n', encoding='utf-8')
    subprocess.run([str(config.TOOLCHAIN/'clang.exe'), '--target=s1c33-none-elf', '-ffreestanding', '-fno-builtin',
                    '-Werror', '-fsyntax-only', '-I', str(source_root), str(probe)], check=True, capture_output=True)
    text = subprocess.check_output([str(config.TOOLCHAIN/'llvm-readelf.exe'), '--relocations', '--wide', str(obj)], text=True)
    if "Relocation section '.rela.native_apps'" not in text:
        raise ValueError('builtin C registry has no actual AppEntry relocation section')
    rows = re.findall(r'^([0-9a-fA-F]{8})\s+[0-9a-fA-F]+\s+R_S1C33_32\s+[0-9a-fA-F]+\s+(\w+)\s+\+\s+0\s*$', text, re.M)
    if [(int(at, 16), name) for at, name in rows] != [(i*STRIDE+ENTRY_OFFSET, r['symbol']) for i, r in enumerate(records)]:
        raise ValueError('builtin C registry object PFUN relocations differ from exact fields')
    result = []
    for index, record in enumerate(records):
        at = TABLE+index*STRIDE
        old = body[at-base:at-base+STRIDE]
        new = rebuilt[at-base:at-base+STRIDE]
        slot = at+ENTRY_OFFSET
        if old[:4] != new[:4] or old[8:] != new[8:]:
            raise ValueError('builtin C registry changed non-PFUN record bytes')
        expected = found[slots[slot]['builtin_app_provider']] if slot in slots else int(record['entry'], 16)
        if found.get(record['symbol']) != expected:
            raise ValueError('builtin C registry symbol alias does not resolve to the actual provider')
        if struct.unpack_from('<I', new, ENTRY_OFFSET)[0] != expected:
            raise ValueError('builtin C registry PFUN does not reach the actual linked provider')
        result.append({'index': index, 'address': hex(slot), 'original_symbol': record['symbol'],
            'C_provider': slots[slot]['builtin_app_provider'] if slot in slots else None,
            'actual_target': hex(expected), 'object_relocation': 'R_S1C33_32',
            'non_PFUN_bytes_identical': True, 'actual_initializer_C_signature': PFUN})
    return {'result': 'PASS', 'records': COUNT, 'recovered_C_entries': len(slots),
            'C_source_sha256': sha(source), 'C_object_sha256': sha(obj),
            'registry_header_sha256': sha(source_root/'native_registry.h'),
            'typed_icon_fields': icon_fields,
            'actual_C_initializer_references': references, 'object_relocations_and_linked_fields': result}
