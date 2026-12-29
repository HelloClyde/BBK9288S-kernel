# SPDX-License-Identifier: Apache-2.0
"""Conditional C33 synchronous bounds for factory 2bpp drawing.

The complete resident_text_stack assumptions still apply. Every GC must
use the factory ClipPoint and FillRect slots and the FB2 pixel, row and
map_color methods copied by GC.Open. The original GAL must stay selected.
Only valid drawing inputs in the supported 2bpp mode are covered. This
does not bound asynchronous demand, faults, user callbacks, other GCs,
the dispatch loop or entire tasks. The input graph is left unchanged.
"""
import argparse
import gzip
import json
import struct
from pathlib import Path

from elftools.elf.elffile import ELFFile
from native_flow import Image
import resident_text_stack as text

stack, base = text.stack, text.base
need, sha, digest = text.require, text.sha, text.digest

# Same table offsets as the factory GAL and GC definitions.
GUI = 'native_gui_'
GAL = GUI+'gal_'
GC = GUI+'gc_'
FB = GUI+'fb2_'
GAL_FIELDS = {
    152:'DrawHLine', 164:'DrawVLine',
    68:'SetClipping', 84:'GetFgColor', 88:'SetFgColor', 92:'MapColor',
    96:'UnmapPixel', 124:'FillRect', 176:'DrawPixel', 180:'GetPixel',
    184:'DrawCircle', 188:'DrawLine', 192:'DrawRect',
}
GC_FIELDS = {
    100:GC+'ClipPoint', 104:GC+'FillRect', 108:FB+'DrawPixel',
    112:FB+'ReadPixel', 116:FB+'DrawHLine', 128:FB+'DrawVLine',
    160:GUI+'fb_MapColor',
}
def gdi(live, offsets, slots):
    need(len(offsets)==len(slots), 'invalid GAL slots')
    return tuple((off,live,tuple(GAL+GAL_FIELDS[s] for s in slot) if isinstance(slot,tuple) else (GAL+GAL_FIELDS[slot],)) for off,slot in zip(offsets,slots))

def driver(live, *items):
    return tuple((off,live,(GC_FIELDS[slot],)) for off,slot in items)

# Saved foreground, pen or brush setup, clipping, primitive, restore.
def outline(live, offsets, op):
    return gdi(live,offsets,(84,88,68,op,88))

SITES = {
    GUI+'FillBox':outline(76,(188,210,272,308,330),124),
    GUI+'Rectangle':outline(64,(182,206,264,290,316),192),
    GUI+'LineTo':outline(72,(210,234,340,396,420),(152,188)),
    GUI+'Circle':outline(56,(150,178,236,258,288),184),
    GUI+'SetPixel':gdi(40,(82,102,134),(84,88,88)),
    GUI+'GetPixel':gdi(36,(112,),(180,)),
    GUI+'SetPixelRGB':gdi(52,(90,114,134,168),(84,92,88,88)),
    GUI+'GetPixelRGB':gdi(52,(158,186),(180,96)),
    GUI+'RGB2Pixel':gdi(12,(46,),(92,)),
    'draw':gdi(20,(42,),(176,)),
    'select_node':gdi(12,(40,),(68,)),
    GAL+'FillRect':driver(36,(74,104)),
    GAL+'DrawPixel':driver(20,(30,108)),
    GAL+'GetPixel':driver(12,(32,112)),
    GAL+'MapColor':driver(8,(10,160)),
    GAL+'DrawHLine':driver(32,(56,116)),
    GAL+'DrawVLine':driver(32,(56,128)),
    GC+'FillRect':driver(32,(32,116)),
    GC+'DrawHSpan':driver(12,(130,116)),
    GC+'DrawVSpan':driver(12,(118,128)),
    GC+'DrawCircle':driver(44,(158,100),(176,108)),
    'draw_point':driver(20,(10,100),(30,108)),
    'circle_point':driver(20,(24,100),(42,108)),
}

FINGERPRINTS = {'circle_point': ('9b923e4dd86787caf94ac8c49caf26d2be2af9006579b63a7f5942571aa00b6d', {}),
 'draw': ('12c54faffbbae99ba886cfed6bb2e98b274ac3fc301410be8100c6090416000f',
          {10: 'find', 20: 'select_node'}),
 'draw_point': ('a873862afca7bf166fefb96608eec6aaa0121e7958d57c05f79f9cdb1645dfee', {}),
 'native_gui_Circle': ('98744ccadc91acf5fb3227fbfa7098a6126b4bb67e47569dda9b8e78bf0ba7a3',
                       {42: 'native_gui_internal_RefreshDCClip',
                        58: 'circular_coordinate',
                        72: 'circular_coordinate',
                        122: 'native_gui_IntersectRect',
                        196: 'native_gui_DoesIntersect'}),
 'native_gui_FillBox': ('189da74a70fac33ae359dfb6cd1a2021161216b65ccbb8a98bf872f9b9282a30',
                        {42: 'native_gui_internal_RefreshDCClip',
                         74: 'fill_map',
                         90: 'fill_map',
                         104: 'fill_map',
                         118: 'fill_map',
                         146: 'native_gui_NormalizeRect',
                         160: 'native_gui_IntersectRect',
                         232: 'native_gui_IntersectRect'}),
 'native_gui_GetPixel': ('d6d339063a075b61cab379ef51baf4ceffcc7ccdea4c62ec7a5a468bbf0ae26d',
                         {12: 'prepare', 36: 'map_point', 52: 'intersects', 72: 'find', 86: 'select_node'}),
 'native_gui_GetPixelRGB': ('1b752e9520f5ebf8c9b862fdf7ea73f26e16586a5c59b2b3ddd37ede10f53ccb',
                            {56: 'native_gui_internal_RefreshDCClip',
                             76: 'map_point',
                             92: 'intersects',
                             108: 'find',
                             122: 'select_node'}),
 'native_gui_LineTo': ('4f26a552f38c33ab77a3469941a397f9a27ca6414db9ca5c9014c3e202a993c0',
                       {58: 'native_gui_internal_RefreshDCClip',
                        80: 'outline_map',
                        96: 'outline_map',
                        110: 'outline_map',
                        124: 'outline_map',
                        154: 'native_gui_NormalizeRect',
                        166: 'native_gui_InflateRect',
                        180: 'native_gui_IntersectRect',
                        304: 'native_gui_DoesIntersect'}),
 'native_gui_RGB2Pixel': ('79f060fe34a999f84b5a915b59cacc6f2a0906f4cfe109ec6ab4ed50e36de3bf', {}),
 'native_gui_Rectangle': ('732a7d667c794c9dc8014c55f4ff0b48378c71757a88b22ac6e850425d53864e',
                          {42: 'native_gui_internal_RefreshDCClip',
                           66: 'outline_map',
                           82: 'outline_map',
                           96: 'outline_map',
                           110: 'outline_map',
                           138: 'native_gui_NormalizeRect',
                           152: 'native_gui_IntersectRect',
                           228: 'native_gui_DoesIntersect'}),
 'native_gui_SetPixel': ('41eaf6b913d20488b855e711d74e593eab57c9fa127cd674434b147271bcaf20',
                         {14: 'prepare', 36: 'map_point', 52: 'intersects', 112: 'draw'}),
 'native_gui_SetPixelRGB': ('03f4412e7095f172b3475aaa1059eb392192276a61ec3f99fb6d5892f207034f',
                            {14: 'prepare', 36: 'map_point', 52: 'intersects', 146: 'draw'}),
 'native_gui_gal_DrawHLine': ('1532338f1556c1f74e4507f247bc8dae240bece266b9fec8fb93e98bb6201543',
                              {30: 'native_gui_gc_ClipHLine'}),
 'native_gui_gal_DrawPixel': ('fcd0338bc4d3d3be4ea1c8fe3736fde5f3086db360cd022316ca3b7feb3bb1ba',
                              {10: 'native_gui_gc_ClipPoint'}),
 'native_gui_gal_DrawVLine': ('7b7ca43b14a1eb0731d36c2f6c61adce482fb4a368eee42dfc2e16e49d4e6cdc',
                              {30: 'native_gui_gc_ClipVLine'}),
 'native_gui_gal_FillRect': ('4f6bed1629fc648fcad19f29cb953716f685a26e99ab7a54ce5d9a7905f1486b',
                             {44: 'native_gui_gc_ClipBox'}),
 'native_gui_gal_GetPixel': ('7e40e1dd74db95b07a2a6189bad8bb6adaa6bde4ded212772ee5ea7c6603a6db', {}),
 'native_gui_gal_MapColor': ('da05e78107ea6dfceebc388db835ad63febb9282115398721ed0d0daa8900702', {}),
 'native_gui_gc_DrawCircle': ('d80ee4d2c91d222a73be1e514a03c06929c4d81c3ba5ff2b60b24b072caf8bf8',
                              {114: 'native_gui_gc_CircleOctants'}),
 'native_gui_gc_DrawHSpan': ('d52353449642f8eadda247eccac2d6146595d2926ddf395dad473137d6bb4c40', {}),
 'native_gui_gc_DrawVSpan': ('1bea21551468a2fce08f121630677c8fa656abdca5f76ec46c8239ab3ecb1e60', {}),
 'native_gui_gc_FillRect': ('6ec89e8d8f08be9f3a437e9adfacbf1606bd072a89eb9fb58fcf70fb96afc1ee', {}),
 'select_node': ('e11fb9a41b72e948e65af0b97b2d13cce4b7bcdda581bde1ad5c0ae79cc5e93b', {})}
# LineTo +396 is shared. The equality branch at +352 selects the
# horizontal method from GAL+152, the other arm reads GAL+188. Even
# though DrawLine is deeper, both are part of this conditional graph.
def validate_tables(elf,code):
    sym, tables = text.validate_tables(elf,code)
    addr = sym['native_boot_calls_gc_mem']
    owner = sym['native_gui_physical_gc_template']
    need(owner == 0x238019c and addr-base.ROM+base.RAM == owner+88,'GC template')
    symtab=elf.get_section_by_name('.symtab')
    owners=symtab.get_symbol_by_name('native_boot_calls_gc_mem')
    need(len(owners)==1 and owners[0]['st_size']==20 and
         owners[0]['st_info']['type']=='STT_OBJECT','GC memory table')
    section=elf.get_section(owners[0]['st_shndx'])
    start=addr-section['sh_addr']
    data=code[addr-stack.BASE:addr-stack.BASE+20]
    need(start>=0 and len(data)==20 and section['sh_flags']&2
         and section.data()[start:start+20]==data,'GC table vs kernel')
    tables['gc_mem']=dict(source=hex(addr),destination=hex(owner+88),
                          bytes=20,sha256=sha(data),fields={})
    def bind(key,offset,method):
        table=tables[key]
        need(offset>=0 and offset+4<=table['bytes'],'table offset')
        pos=int(table['source'],16)-stack.BASE
        need(struct.unpack_from('<I',code,pos+offset)[0]==sym[method],
             'unknown '+key+'+'+str(offset))
        table['fields'][str(offset)]=method
    for slot,name in GAL_FIELDS.items():
        bind('gal_draw',slot-60,GAL+name)
    for slot,name in GC_FIELDS.items():
        if slot in (100,104):
            bind('gc_mem',slot-88,name)
        else:
            # FB2+28..84 -> GC+108..164, framebuffer starts at FB2+16.
            bind('framebuffer',slot-96,name)
    return sym,tables


def verify_code(rows,sym,code,ops):
    text.validate_code(rows,sym,code,ops)
    need(set(FINGERPRINTS)==set(SITES),'consumer list')
    # The linker also contains unrelated static map_point/intersects.
    # Bind only the contiguous local helpers in gui_gdi_pixel.o.
    sym = dict(sym)
    for name,delta,size in (('map_point',160,120),('intersects',40,40)):
        addr=sym['draw']-delta
        need(rows[addr]['name']==name and rows[addr]['bytes']==size,'pixel helper '+name)
        sym[name]=addr
    for n,(expected,targets) in FINGERPRINTS.items():
        start=sym[n]
        record=rows[start]
        end=start+record['bytes']
        pc=start
        data=bytearray(code[start-stack.BASE:end-stack.BASE])
        need(record['name']==n and sha(data)==record['code'],'machine body '+n)
        mem=Image(code,stack.BASE,start,end,ops)
        seen={}
        while pc<end:
            op=mem.decode(pc)
            if op.relative and op.base=='call':
                d=pc-start
                need(d in targets,'CALL offset '+n)
                target=targets[d]
                if n=='draw':
                    # Two compact local calls. Keep both opcodes in the digest.
                    need(op.end==pc+2 and not op.ext and not op.delayed
                         and op.target==sym[target],'local CALL')
                else:
                    need(op.end==pc+6,'CALL extent '+n)
                    base.vectors.call(op,sym[target])
                    data[d:d+6]=bytes(6)
                seen[d]=rows[op.target]['name']
            pc=op.end
        graph_calls={int(e['at'],16)-start:int(e['target'],16)for e in record['calls']}
        need(graph_calls=={d:sym[v]for d,v in targets.items()},'CALL graph '+n)
        need(pc==end and seen==targets and sha(data)==expected,'instruction contract '+n)


def geometry(rows,sym):
    before=stack.solve(text.graph(rows,sym,text.SITES,True)[0])
    graph,sites,excluded=text.graph(rows,sym,{**text.SITES,**SITES},True)
    bounds=stack.solve(graph)
    need(all(a in bounds and peak==bounds[a][0] for a,(peak,_) in before.items()),
         'resident demand changed')
    new=sorted(set(bounds)-set(before))
    need(all(sym[n] in new for n in SITES),'caller still open')
    need(all(sym[n] in new for n in ('native_time_DrawTextCells','native_time_PaintTimeFields')),
         'time fields still open')
    paths={}
    for a in new:
        cursor=a
        path=[]
        while True:
            peak,via=bounds[cursor]
            step=dict(name=rows[cursor]['name'],entry=hex(cursor),peak=peak)
            path.append(step)
            if not via:
                break
            at,dst=via
            live=next(c[2]for c in graph[cursor]['calls'] if c[:2]==via)
            need(peak==live+bounds[dst][0],'peak edge')
            step.update(site=hex(at),live=live)
            cursor=dst
        paths[hex(a)]=path
    return dict(bounds=dict(original=sum(r['peak'] is not None for r in rows.values()),
                            resident=len(before),geometry=len(bounds),entries=len(rows)),
                added=paths,sites={n:sites[n]for n in SITES},excluded_file_calls=excluded)


def analyze(elf,kernel,profile,opcodes):
    graph=stack.analyze(elf,kernel,profile,opcodes)
    code=kernel.read_bytes()[64:]
    ops=json.loads(gzip.decompress(opcodes.read_bytes()))['entries']
    rows={int(a,16):r for a,r in graph['functions'].items()}
    with elf.open('rb')as stream:
        sym,tables=validate_tables(ELFFile(stream),code)
    verify_code(rows,sym,code,ops)
    deps=(__file__,text.__file__,base.__file__,base.vectors.__file__,
          stack.ros.compiler_integer_exports.__file__)
    return dict(result='SCOPED_FB2_GEOMETRY',scope=__doc__,text_scope=text.__doc__,
                font_scope=base.__doc__,ELF=graph['ELF'],kernel=graph['kernel'],
                instructions=graph['instructions'],source_profile=graph['source_profile'],
                tables=tables,tools={**graph['tools'],**{Path(k).name:digest(Path(k)) for k in deps}},
                **geometry(rows,sym),whole_system_stack_bound_proven=False,interrupt_nesting_proven=False)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('elf','kernel','opcodes','out'):
        parser.add_argument('--'+key,type=Path,required=True)
    args=parser.parse_args()
    profile=Path(__file__).resolve().parents[1]/'profiles/system-c-recovery-9288s.json'
    value=analyze(args.elf,args.kernel,profile,args.opcodes)
    with args.out.open('x')as file:
        json.dump(value,file,indent=2,sort_keys=True)
    print(value['bounds'])
