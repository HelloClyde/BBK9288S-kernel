"""Create both C33 linker layouts from project profiles, without private linker inputs."""
from pathlib import Path
import json
from hashlib import sha256
from direct_c_link import regions, MANIFEST
from rebuild_native import profile_symbols
from rebuild_subsystems import subsystem_layout_for_size
from image_map import BASE, RAM_START
from direct_sources import DATA_GENERATORS, GENERATED_C
from build_system_c import physical_profile, whole_layout
from link_reduced import rewrite, FACTORY

PROFILES = Path(__file__).resolve().parents[1] / 'profiles'
BOARD = '2210450d127820f3ea54aff690e2086520d99e8168f7d4cdf49cb3821bdf7fca'
API = '29cd9d7c8521736e1a592d98aafc9c5d66ae7664c50af4a401c67fa9cb9d1ecc'


def checked(path, digest):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != digest:
        raise ValueError('layout profile changed: '+path.name)
    return json.loads(raw)

def direct_script(spec, layout):
    profile = checked(PROFILES/'9288s-20060802.json', BOARD)
    api = checked(PROFILES/'subsystems-9288s.json', API)
    plan = checked(PROFILES/'direct-layout-9288s.json', MANIFEST)
    if not (plan['factory']==FACTORY==spec['source_sha256']==api['source_sha256']==profile['source_sha256']):
        raise ValueError('layout source identity')
    names = profile_symbols(profile)
    for module in api['modules'].values():
        for name,text in module['roots'].items():
            address = int(text,16)
            if names.setdefault(name,address) != address:
                raise ValueError('conflicting root '+name)
    entries = {int(f['start'],16):f['name'] for f in spec['functions']}
    aliases = {k:entries[v] for k,v in names.items() if v in entries}
    for adapter in spec['ROM_API_slot_adapters']:
        name = adapter['original_symbol']
        if (names.get(name)!=int(adapter['original_target'],16) or
                aliases.get(name)!=adapter['owning_provider']):
            raise ValueError('wrong SDK adapter '+name)
        aliases[name] = adapter['provider']
    text = '\n'.join(subsystem_layout_for_size(profile,api,RAM_START-BASE,regions(plan,profile)))+'\n'
    groups = [spec['ROM_'+group+'_slots'] for group in (
        'course_app', 'dictionary_method', 'dictionary_configure_method',
        'dictionary_count_method', 'dictionary_classify_method')]
    if [len(g)for g in groups]!=[17,10,10,10,10] or not spec['runtime_table']:
        raise ValueError('fixed table inventory')
    address = int(plan['layouts'][layout]['address'],16)
    text,_,_ = whole_layout(text, spec, address, aliases, names,
                            spec['runtime_table'], *groups, physical_profile(spec),
                            fixed_idle=True, fixed_speech=True, fixed_power=True, fixed_prefix=True)
    return rewrite(text,plan['retired'])

# The C profile owns the program list. The order of the two fixed groups
# is part of the existing ABI (prefix roots, runtime table and dictionaries).
PREFIX = (
    'native_registry', 'native_api_tables', 'abi_checks', 'native_course_registry',
    'native_rom_tail', 'native_fs_usb_rom', 'native_gui_rom_data', 'native_app_rom_data',
    'native_media_rom', 'native_audio_rom', 'native_format_tables', 'ros_roots',
    'boot_initial_records', 'native_callbacks', 'boot_callback_tables', 'prefix_storage',
)
SUFFIX = (
    'native_runtime_table', 'dictionary_method_table', 'dictionary_configure_table',
    'dictionary_count_table', 'dictionary_classifier_table', 'fs_physical_geometry',
)
# For both of these tables the development compiler checks the complete
# resulting object, including the absence of executable code in abi_checks.
PINNED_TABLES = {'native_course_registry', 'abi_checks'}
INPUTS = set(DATA_GENERATORS) | PINNED_TABLES
FORMAT = 'profile-link-v1'


def build_plan(spec, resources):
    import re
    if set(resources) != INPUTS:
        raise ValueError('expected eight read-only resources and two checked table identities')
    files = {row['source'] for row in spec['functions'] + spec['C_readonly_data_sources']}
    if not all(re.fullmatch(r'[A-Za-z0-9_]+[.]c', f) for f in files):
        raise ValueError('unexpected C source path')
    middle = sorted({f[:-2] for f in files} | {'iram_initial', 'speech_iram_data'})
    order = list(PREFIX) + middle + list(SUFFIX)
    if len(order)!=len(set(order)) or len(order)!=608 or len(files)+2!=len(middle):
        raise ValueError('repeated or incomplete C object inventory')
    outputs = {}
    for name in order:
        path = ('C/' if name in middle else '') + name + '.o'
        kind = 'generated_data' if name in DATA_GENERATORS else (
            'generated_c' if name in GENERATED_C else 'project_c')
        row = dict(kind=kind, object=path)
        if name in resources:
            original = resources[name]
            if original['kind'] != kind or original['object'] != path:
                raise ValueError('wrong input class or target: '+name)
            row['sha256'] = original['sha256']
            if name in DATA_GENERATORS:
                for key in ('source_sha256', 'input_bytes', 'sections'):
                    row[key] = original[key]
        outputs[name] = row
    return order, outputs


def compact(doc, spec):
    # During export compare the project plan and the accepted direct build.
    rows = {k:doc['objects'][k] for k in sorted(INPUTS)}
    order, outputs = build_plan(spec, rows)
    if doc['order']!=order or set(doc['objects'])!=set(order):
        raise ValueError('reference order and project plan differ')
    for name in order:
        for key, value in outputs[name].items():
            if doc['objects'][name][key]!=value:
                raise ValueError('reference compiler plan differs: '+name)
    doc['checked_inputs'] = rows
    doc['layout_format'] = FORMAT
    del doc['order'], doc['objects']


def restore(doc, spec):
    if doc.get('layout_format')!=FORMAT or any(k in doc for k in ('order','objects')):
        raise ValueError('expected source-owned layout')
    doc['order'], doc['objects'] = build_plan(spec,doc['checked_inputs'])
    return doc


# Old bundles describe the same four-byte template without the name of
# its writable RAM view. Only this exact source declaration can migrate.
_IDLE_OLD = ' .idle_initial 0x10 : AT(0x2001b98) { KEEP(*(.idle_initial)) }\n'
_IDLE_CURRENT = (' .idle_initial 0x10 : AT(0x2001b98) { native_boot_idle_counter = .; KEEP(*(.idle_initial)) }\n'
                 ' ASSERT(native_boot_idle_counter==0x10, "idle RAM word")\n')
_IDLE_TESTS = (' ASSERT(LOADADDR(.idle_initial)==0x2001b98, "initial load")\n'
               ' ASSERT(SIZEOF(.idle_initial)==4, "initial size")\n'
               ' ASSERT(native_idle_initial==0x10, "initial address")\n')


def idle_counter_layout(text):
    if text.count(' .idle_initial ') != 1:
        raise ValueError('missing or repeated idle counter template')
    if text.count(_IDLE_OLD + _IDLE_TESTS) == 1:
        text = text.replace(_IDLE_OLD, _IDLE_CURRENT)
    if text.count(_IDLE_CURRENT + _IDLE_TESTS) != 1 or text.count('native_boot_idle_counter') != 2:
        raise ValueError('unexpected idle counter template or alias')
    return text


# Only these two consecutive entries lose a register frame. Reconstruct the
# old metadata to prove that entry extents, signatures and all other fields
# are unchanged. Legacy stored scripts and compact scripts use the same rule.
_FRAMED = '485c3b12564e9791ad297e1abd3645cc35d5f13a2e329486d2f4ee42cfda832c'
_LEGACY = 'b8264004a7ef4760c3d8b74ee002f97912b1e7f6f2bd13aaf2ab4ed28180bf95'
_PLAIN = '37fa5a9dca4329adddfb18a66d24f8a3c6a2474ffda9ba2ce591f5b95e4c55cf'
_FRAMED_CONTENT = 'c9fbd2bfe0e08aa2376f3e607192bf90aa4be478926371bfe807a933b01dbcee'
_PLAIN_CONTENT = 'b631b82ef62e3320d29033dc1551a79c9be054d2f427f513b81e97dc1e7e6fb6'
_NEG = ('native_soft_double_neg','native_soft_float_neg')


def _content(spec):
    return sha256(json.dumps(spec,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def framed_profile(spec):
    if _content(spec)!=_PLAIN_CONTENT:
        raise ValueError('unrecognized plain negation profile')
    previous = dict(spec,functions=list(spec['functions']))
    for i,entry in enumerate(spec['functions']):
        name = entry['name']
        if name in _NEG:
            previous['functions'][i] = dict(entry,
                cpu_boundary=dict(kind='soft_register_frame',body=name+'_body',
                                  body_section='.c_body_'+name),
                architectural_result_contract='all 21 words; raw R4:R5 where applicable; PSR/ALR/AHR are explicit C policy outputs')
    if _content(previous)!=_FRAMED_CONTENT:
        raise ValueError('unexpected negation transition')
    return previous


def source_compatible(spec, source, current):
    if source==current:
        return True
    if (source,current)!=(_FRAMED,_PLAIN):
        return False
    framed_profile(spec)
    return True


def prior_functions(previous, spec):
    # Do not permit partial conversion or a reverse transition. Only replace
    # the comparison target. The existing alias and RAM checks still apply.
    def negations(doc):
        return [row for row in doc['functions'] if row['name'] in _NEG]
    if negations(previous)==negations(spec):
        return spec['functions']
    framed = framed_profile(spec)
    if negations(previous)!=negations(framed):
        raise ValueError('incorrect legacy negation declarations')
    return framed['functions']


def _negation_block(framed):
    def line(section):
        return ' '+section+' : { *('+section+') }\n'
    return ''.join(line('.c_'+name)+(line('.c_body_'+name) if framed else '') for name in _NEG)


def _verify_block(text, framed):
    block = _negation_block(framed)
    if text.count('\n'+block)!=1 or any(text.count(n)!=(4 if framed else 2) for n in _NEG):
        raise ValueError('unexpected negation section order or multiplicity')
    return block


def stored_script(text, spec, source, current):
    if current==_PLAIN:
        framed_profile(spec)
        if source not in (_LEGACY,_FRAMED,_PLAIN):
            raise ValueError('unrecognized stored negation profile')
        block = _verify_block(text,source!=_PLAIN)
        text = text.replace(block,_negation_block(False))
        _verify_block(text,False)
    return text


def checked_script(spec, layout, stamp, code_base, source_profile=None):
    plan = checked(PROFILES/'direct-layout-9288s.json', MANIFEST)
    if layout not in plan['layouts'] or plan['layouts'][layout]['address'] != code_base:
        raise ValueError('layout address changed')
    text = direct_script(spec, layout)
    if idle_counter_layout(text) != text:
        raise ValueError('generated script lacks RAM view of the idle counter')
    accepted = text
    if source_profile==_FRAMED and _content(spec)!=_FRAMED_CONTENT:
        framed_profile(spec)
        plain = _verify_block(text,False)
        accepted = text.replace(plain,_negation_block(True))
        _verify_block(accepted,True)
    previous = accepted.replace(_IDLE_CURRENT, _IDLE_OLD)
    if stamp not in {sha256(s.encode('utf8')).hexdigest() for s in (accepted, previous)}:
        raise ValueError('generated linker script differs from accepted layout: '+layout)
    return text
