"""Place private C helpers in a contiguous set of completely superseded original functions."""
import hashlib,struct
START=0x206964c
END=0x206d6b4
EXTENT=END-START
OLD=tuple(range(376,384))
def section(address):
    # The two independent layouts also move the private text. No public
    # C entry or CPU boundary moves into this region.
    pad=16 if address==0x2396000 else 80
    return f""" .c_reused {START:#x} : {{
    . += {pad};
    *gui_multiedit*.o(.text)
    *dictionary_choice_menus.o(.text)
    *dictionary_collection_lookup.o(.text)
    *dictionary_modal_windows.o(.text)
    *dictionary_query_controllers.o(.text)
    *dictionary_result_pages.o(.text)
    *dictionary_saved_actions.o(.text)
    *dictionary_search_sources.o(.text)
    *dictionary_search_view.o(.text)
    *dictionary_viewer_menus.o(.text)
    *dictionary_viewer_pronunciation.o(.text)
    *dictionary_viewer_records.o(.text)
    *dictionary_viewer_render.o(.text)
    *dictionary_viewer_text.o(.text)
    *dictionary_wildcards.o(.text)
    *dictionary_word_match.o(.text)
    *download_dictionary.o(.text)
    *resource*.o(.text)
    *listbox*.o(.text)
    . = ALIGN(4);
 }}
 ASSERT(SIZEOF(.c_reused) > 80, "insufficient private text selected")
 ASSERT(. <= {END:#x}, "reused C section exceeds original function ranges")
"""
def insert(layout,address):
    first=f' ASSERT(. == {START:#x}, "module address mismatch")'
    last=f' ASSERT(. == {END:#x}, "module address mismatch")'
    assert layout.count(first)==layout.count(last)==1
    a=layout.index(first);b=layout.index(last)
    names=['.recovered_%04d'%i for i in OLD]
    assert all(layout[a:b].count(name)==2 for name in names)
    block=first+'\n'+section(address)+f' . = {END:#x};\n'
    layout=layout[:a]+block+layout[b:]
    mark=' /DISCARD/ : {'
    assert layout.count(mark)==1
    return layout.replace(mark,mark+' *('+' '.join(names)+')')
def check(spec,body,base,rom,legacy,edges):
    old=body[START-base:END-base]
    assert hashlib.sha256(old).hexdigest()=='b264b2c4d4524ab1db45b1332396ae0627f95ebac6fb99acb19b489df518a707'
    cursor=START
    covered=[]
    for r in spec['functions']:
        a,b=int(r['start'],16),int(r['end'],16)
        if a>=END or b<=START:continue
        assert a==cursor and not r.get('cpu_boundary')
        cursor=b
        covered.append(r['name'])
    assert cursor==END and len(covered)==51
    assert not any(START<=int(v,16)<END for v in spec['imports'].values())
    assert not any(START<=int(r['address'],16)<END for r in legacy)
    mapped={int(r['address'],16)for r in rom if START<=int(r['original_target'],16)<END}
    assert mapped=={0x2000a5c,0x21e8b64}
    # Audit aligned words in ROM data, excluding executable instructions.
    hits={base+i for i in range(0,len(body)-3,4) if not 0xe54<=i<0x99016 and START<=struct.unpack_from('<I',body,i)[0]<END}
    assert hits==mapped
    return dict(start=hex(START),end_exclusive=hex(END),superseded=covered,original_bytes=EXTENT,ROM_slots=sorted(map(hex,hits)),incoming=edges,
                scope='Static references in the fixed image only. External code using private absolute addresses is outside the contract.')
