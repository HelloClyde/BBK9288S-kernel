# SPDX-License-Identifier: Apache-2.0
"""Validate the actual application table and the separate public TimeSetup ABI.

The old C33 linker emits .rela entries for both fixed words and direct calls.
Only the 19 signed int(int) PFUN entries may move through this path. The GUI
API adapter is *never* relocated here. Its call changes with the application.
"""
import re
import struct

BASE = 0x2000000
APPS = 0x21e75e0
STRIDE = 344
COUNT = 19
TIME = 'native_time_settings'
ADAPTER = 'native_time_settings_API'
API_SLOT = 0x2000a5c
EXTRA = {'native_usb_disk': ('native_usb_entry',)}
ALIAS = {13: 'native_system_settings', 16: 'native_time_setup'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def registry(spec):
    rows = spec['ROM_builtin_app_slots']
    require(len(rows) == COUNT, 'wrong AppEntry count')
    funcs = {r['name']: r for r in spec['functions']}
    result = {}
    for i, row in enumerate(rows):
        n = row['provider']
        require(n in funcs and re.fullmatch('native_[a-zA-Z0-9_]+', n)
                and n not in result and row['kind'] == 'builtin_AppEntry_PFUN'
                and row['registry_index'] == i and funcs[n]['return'] == 'int'
                and row['original_target'] == funcs[n]['start']
                and row['original_symbol'] == ALIAS.get(i, n)
                and int(row['address'], 16) == APPS + i * STRIDE + 4,
                'bad AppEntry declaration at index ' + str(i))
        result[n] = (row['original_symbol'], int(row['address'], 16))
    require(rows[13]['provider'] == 'native_settings_RunMain'
            and rows[16]['provider'] == TIME and rows[17]['provider'] == 'native_usb_disk', 'wrong application aliases')
    public = spec['ROM_API_slot_adapters']
    require(len(public) == 1 and public[0]['table'] == 'gui'
            and public[0]['index'] == 462 and public[0]['owning_provider'] == TIME
            and public[0]['provider'] == ADAPTER
            and public[0]['original_symbol'] == 'native_gui_TimeSetup'
            and public[0]['original_target'] == funcs[TIME]['start']
            and int(public[0]['address'], 16) == API_SLOT, 'wrong TimeSetup API')
    return result


def contract(spec, names):
    known = registry(spec)
    require(len(set(names)) == len(names) and set(names) <= known.keys(),
            'expected distinct builtin PFUN providers')
    lines = ['/* Enforce the existing AppEntry ABI during compilation. */']
    for name in names:
        lines.append('extern int ' + name + '(int);')
    if TIME in names:
        lines.append('extern int ' + ADAPTER + '(void);')
    return ('\n'.join(lines) + '\n').encode('ascii')


def occurrences(blob, number):
    needle = struct.pack('<I', number)
    pos = blob.find(needle)
    while pos >= 0:
        yield BASE + pos
        pos = blob.find(needle, pos + 1)


def references(elf, names, spec=None, body=None):
    """Separate approved absolute AppEntry words from branch triples.

    Read the symbol table once. Resolve addends as well as symbol names so a
    section-relative reference cannot be mistaken for an unused function.
    """
    direct = {n: [] for n in names}
    known = registry(spec) if spec else {}
    symtab = elf.get_section_by_name('.symtab')
    require(elf.elfclass == 32 and elf.little_endian and elf['e_machine'] == 'EM_SE_C33'
            and elf['e_type'] == 'ET_EXEC' and symtab is not None, 'expected linked C33 ELF')
    entries = [(s.name, s['st_value'], s['st_size'], s['st_shndx'], s['st_info']['type'])
               for s in symtab.iter_symbols()]
    absolute = {}
    addresses = {}
    slots = {}
    aliases = {}
    if known:
        apps = elf.get_section_by_name('.native_apps')
        require(apps is not None and apps['sh_addr'] == APPS and apps['sh_size'] == COUNT * STRIDE
                and apps['sh_flags'] == 2 and apps['sh_type'] == 'SHT_PROGBITS'
                and body[APPS-BASE:APPS-BASE+COUNT*STRIDE] == apps.data(), 'wrong application table')
        symbols = {}
        for name, value, size, section, kind in entries:
            if kind == 'STT_FUNC' and section != 'SHN_UNDEF':
                symbols.setdefault(name, []).append((value, size, section))

        def unique(name):
            matches = symbols.get(name, [])
            require(len(matches) == 1, 'missing or ambiguous app symbol ' + name)
            return matches[0]

        for name, (symbol, addr) in [*known.items(), (ADAPTER, ('native_gui_TimeSetup', API_SLOT))]:
            value, size, index = unique(name)
            section = elf.get_section(index)
            expected = '.c_support' if name == ADAPTER else '.c_' + name
            require(section.name == expected and section['sh_flags'] == (54 if name == ADAPTER else 6) and size > 0
                    and section['sh_addr'] <= value < value+size <= section['sh_addr']+section['sh_size'],
                    'bad builtin executable section ' + name)
            if symbol != name:
                require(unique(symbol) == (value, 0, index), 'invalid app symbol alias ' + symbol)
                aliases[name] = symbol
            for extra in EXTRA.get(name, ()):
                require(unique(extra) == (value, 0, index), 'invalid extra symbol alias ' + extra)
            require(value not in addresses, 'two AppEntry functions overlap')
            require(struct.unpack_from('<I', body, addr - BASE)[0] == value, 'wrong pointer ' + symbol)
            bank = '.native_api_gui' if name == ADAPTER else '.native_apps'
            slot = elf.get_section_by_name(bank)
            require(slot['sh_addr'] <= addr <= slot['sh_addr'] + slot['sh_size'] - 4
                    and struct.unpack_from('<I', slot.data(), addr-slot['sh_addr'])[0] == value,
                    'ELF slot word mismatch ' + symbol)
            absolute[addr] = (bank, symbol, value)
            addresses[value] = name
            slots[name] = (addr, value, size)

    pending = set(absolute)
    selected = {n: slots[n] for n in names if n in known}
    api_calls = []
    for section in elf.iter_sections():
        kind = section['sh_type']
        require(kind != 'SHT_REL', 'unsupported implicit addend')
        if kind != 'SHT_RELA':
            continue
        table = elf.get_section(section['sh_link'])
        require(table['sh_offset'] == symtab['sh_offset'] and section['sh_entsize'] == 12,
                'unexpected relocation table')
        origin = elf.get_section(section['sh_info']).name
        for at, info, add in struct.iter_unpack('<IIi', section.data()):
            idx, typ = info >> 8, info & 255
            require(idx < len(entries), 'bad relocation index')
            name, target = entries[idx][:2]
            if at in absolute:
                require(at in pending and typ == 2 and add == 0
                        and (origin, name, target) == absolute[at], 'invalid AppEntry relocation')
                pending.remove(at)
                continue
            if known:
                if APPS <= at < APPS + COUNT * STRIDE:
                    require((at - APPS) % STRIDE != 4, 'duplicate AppEntry')
                if name == TIME and origin == '.c_support':
                    api_calls.append((at, typ, add))
                for n, (_, value, size) in selected.items():
                    if value <= target + add < value + size or name == aliases.get(n) or name in EXTRA.get(n, ()):
                        require(name == n and add == 0 and typ in (7, 8, 9),
                                'unlisted pointer or interior reference to ' + n)
            if name in direct:
                direct[name].append((origin, at, typ, add))
    require(not pending, 'unrelocated AppEntry or TimeSetup API')
    if known:
        adapter = slots[ADAPTER][1]
        require(api_calls == [(adapter + 2*i, 7+i, 0) for i in range(3)],
                'TimeSetup adapter does not call its application')
        for name, (addr, target, _) in selected.items():
            require(list(occurrences(body, target)) == [addr], 'unexpected literal pointer to ' + name)
    return direct, {name: (addr, aliases.get(name)) for name, (addr, _, _) in selected.items()}
