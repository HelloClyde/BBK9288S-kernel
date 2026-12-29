"""Exact stopped-console fixture state from original bootstrap02008510."""
import struct
CONSOLE_RANGES=((0x2268248,24),(0x2268268,12),(0x2292284,65))
FONT_LOG=b'\n fnFNT_InitSysFont Success!\n'
def prepare(remote):
    # Three8B compiler stream records: flags69, reserved bytes0, fd0/1/2.
    # Original writes flags16, reserved byte2 and descriptor32; padding byte3
    # is normal cold-zero fixture input, not claimed initialized by bootstrap.
    remote.write(0x2268248,b''.join(struct.pack('<II',69,i)for i in range(3)))
    remote.write(0x2268268,struct.pack('<III',0x2268248,0x2268250,0x2268258))
    remote.write(0x2292284,b'\x5a'*65)
def snapshot(remote):
    return [{'address':hex(at),'bytes':remote.read(at,n).hex()}for at,n in CONSOLE_RANGES]
def assert_font_log(remote):
    packet=remote.read(0x2292284,65)
    assert packet[0]==len(FONT_LOG)and packet[1:1+len(FONT_LOG)]==FONT_LOG,('actual FontInit console packet',packet.hex())
    return packet.hex()
def require_console(spec,lookup,module):
    names=('native_runtime_printf','native_runtime_fprintf','native_format_core','native_format_emit_packet')
    functions={f['name']:f for f in spec['functions']}
    alias='native_gui_font_backend_printf'
    if alias in spec['imports'] or alias in spec['bindings'] or alias in lookup:
        raise ValueError('unexpected console alias')
    if 'native_runtime_printf' not in functions or 'native_runtime_printf' in spec['imports']:
        raise ValueError('the C printf definition is required')
    for name in names:
        expected=int(module['symbols'][name]if module else functions[name]['start'],16)
        if lookup.get(name)!=expected:raise ValueError('actual console provider namespace differs: '+name)
def remove_console_handlers(handlers,lookup):
    for name,old in [('native_runtime_printf',0x2096272),('native_runtime_fprintf',0x209628a)]:
        assert name in lookup,'partial restored console namespace'
        handlers.pop(old,None)
        assert lookup[name]not in handlers,'actual console would be replaced by a result fixture'
