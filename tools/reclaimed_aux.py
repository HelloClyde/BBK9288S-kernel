"""Reassign a second set of completely replaced code sections to private C.

All exported entries remain in the primary C module. Unconverted callers
are retained only with checked absolute/relative relocations. No table
interior, data, or partially covered native assembly section may be reused.
"""
import hashlib,struct,subprocess
from pathlib import Path

START=0x2077abc
END=0x207aec6
EXTENT=END-START
OLD=tuple(range(393,402))
BEFORE='057340b48251e63d3d94009940f54411998f8a28ac56b66105bdd9f63e2a252c'
PROVIDERS=('gui_bit*','gui_ime*','gui_menu*','gui_font*','gui_tree*','gui_window*',
           'mp3*','settings*','pen*','file_dialog_*','button_proc','status_window',
           'gui_gal*','gui_text_draw','edit_proc')

def section(address):
    assert address in (0x2396000,0x2397000)
    padding=16 if address==0x2396000 else 80
    rules='\n'.join(f'    *{p}.o(.text)' for p in PROVIDERS)
    return f""" .c_reused_aux {START:#x} : {{
    . += {padding};
{rules}
    . = ALIGN(4);
 }}
 ASSERT(SIZEOF(.c_reused_aux) > 80, "empty auxiliary C region")
 ASSERT(. <= {END:#x}, "auxiliary C section too large")
"""

def insert(layout,address):
    first=f' ASSERT(. == {START:#x}, "module address mismatch")'
    last=f' ASSERT(. == {END:#x}, "module address mismatch")'
    assert layout.count(first)==layout.count(last)==1
    a=layout.index(first);b=layout.index(last)
    names=['.recovered_%04d'%i for i in OLD]
    assert all(layout[a:b].count(name)==2 for name in names)
    assert layout[a:b].count('.recovered_')==2*len(OLD)
    block=first+'\n'+section(address)+f' . = {END:#x};\n'
    layout=layout[:a]+block+layout[b:]
    mark=' /DISCARD/ : {'
    assert layout.count(mark)==1
    return layout.replace(mark,mark+' *('+' '.join(names)+')')

def extract(elf,tc,flat,origin):
    low=Path(elf).with_name('C-private-aux.bin')
    subprocess.run([str(tc/'llvm-objcopy.exe'),'--only-section=.c_reused_aux','-O','binary',str(elf),str(low)],check=True)
    data=low.read_bytes()
    assert 80<len(data)<=EXTENT and flat[START-origin:START-origin+len(data)]==data
    return dict(address=hex(START),bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),unoccupied=EXTENT-len(data))

def check(spec,body,base,rom,legacy,edges,patches):
    assert hashlib.sha256(body[START-base:END-base]).hexdigest()==BEFORE
    cursor=START
    covered=[]
    for r in spec['functions']:
        a,b=int(r['start'],16),int(r['end'],16)
        if b<=START or a>=END:continue
        assert a==cursor and b>a and not r.get('cpu_boundary')
        cursor=b
        covered.append(r['name'])
    assert cursor==END and len(covered)==59
    for group in ('bindings','imports'):
        assert not any(START<=int(v,16)<END for v in spec[group].values() if v.startswith('0x'))
    assert not any(START<=int(r['address'],16)<END for r in legacy)
    indexed={r['address']:r['new_target'] for r in patches}
    assert len(edges)==len({edge['site'] for edge in edges})==501
    for edge in edges:
        assert indexed[edge['site']]==edge['new'],edge
    mapped={int(r['address'],16)for r in rom if START<=int(r['original_target'],16)<END}
    slots=set(range(0x20002ac,0x2000300,4))|{0x200031c,0x220668c,0x22066ac,0x22066b4,
            0x22066d4,0x22066dc,0x22066fc,0x2206704,0x2206724}
    # The raw firmware contains no additional unaligned pointer matches either.
    import re
    hits={base+m.start()for m in re.finditer(rb'(?=([\x00-\xff]{2}\x07\x02))',body)
          if not 0xe54<=m.start()<0x99016 and START<=struct.unpack('<I',m[1])[0]<END}
    assert mapped==hits==slots and all(hex(x) in indexed for x in slots)
    return dict(start=hex(START),end_exclusive=hex(END),original_bytes=EXTENT,original_sha256=BEFORE,
                superseded=covered,incoming=edges,ROM_slots=sorted(map(hex,hits)),
                scope='Retained fixed-image calls and data only. Private external hardcoded addresses not supported.')

def verify_output(out,reclaimed,base,rebuilt,expected):
    data=(out/'C/C-private-aux.bin').read_bytes()
    assert 80<len(data)<=EXTENT and hashlib.sha256(data).hexdigest()==reclaimed['sha256']
    expected[START-base:END-base]=data.ljust(EXTENT,b'\0')
    assert rebuilt[START-base:END-base]==expected[START-base:END-base]
