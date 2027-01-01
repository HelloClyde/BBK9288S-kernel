"""Record exactly which inputs reach the C linker, before linker-script disposal.

These totals describe input sections, not the linked footprint. The latter
includes merging, padding, alignment and overlays and is reported separately
by image_map. Hashes identify the C files and generators, not their semantics.
"""
import source_tree
from collections import Counter
from hashlib import sha256
from pathlib import Path

# The translation units for these tables are passed to clang on stdin.
DATA_GENERATORS = {
    'native_rom_tail': 'rom_tail',
    'native_fs_usb_rom': 'rom_fs_usb',
    'native_gui_rom_data': 'gui_rom_data',
    'native_app_rom_data': 'rom_app_data',
    'native_media_rom': 'rom_media',
    'native_audio_rom': 'audio_rom',
    'native_format_tables': 'format_rom',
    'speech_iram_data': 'iram_speech_data',
}
GENERATED_C = {'native_registry', 'native_api_tables', 'native_course_registry', 'abi_checks'}
RETIRED_COUNTS = {'native_rom_tail': (4,604), 'native_fs_usb_rom': (1,364),
                  'native_gui_rom_data': (20,2408), 'native_app_rom_data': (18,728),
                  'native_audio_rom': (1,32), 'native_format_tables': (2,404)}

def require(condition,message):
    if not condition:
        raise ValueError('direct input: '+message)

def digest(path):
    return sha256(path.read_bytes()).hexdigest()

def source_inventory(fw,out,objects,external,retired,allocated):
    fw,out=Path(fw).resolve(),Path(out).resolve()
    omit={n for _,_,n in retired}
    jumps=[(a,b,n)for a,b,n in retired if n.startswith(('.old_', '.rom_old_'))]
    require(len(jumps)==46 and sum(int(b,16)-int(a,16)for a,b,n in jumps)==4540,
            'unexpected jump table inventory')
    entries={}
    totals=Counter()
    kinds=Counter()
    for item in objects:
        p=Path(item).resolve()
        require(p.parent in (out,out/'C') and p.suffix=='.o','object directory '+p.name)
        name=p.stem
        require(name not in entries,'duplicate object '+name)
        if name in DATA_GENERATORS:
            kind='generated_data'
            source=fw/'tools'/(DATA_GENERATORS[name]+'.py')
            origin=source.relative_to(fw).as_posix()
        elif name in GENERATED_C:
            kind='generated_c'
            source=out/(name+'.c')
            origin='build/'+source.name
        else:
            kind='project_c'
            source=source_tree.sources(fw/'src').file(name+'.c')
            origin='src/'+name+'.c'
        require(source.is_file(),'missing input '+origin)
        parts=allocated(p)
        require(bool(parts) or name=='abi_checks','empty input '+name)
        sizes=Counter()
        for section,(a,b,t,flags)in parts.items():
            require(section not in omit and not section.startswith(('.old_', '.rom_old_', '.recovered_')),
                    'discarded section in '+p.name+' '+section)
            require(t in (1,8) and b>a and not (flags&1 and flags&4),'input section flags '+section)
            if kind!='project_c':
                require(t==1 and not flags&5,'generator emitted non-constant data '+section)
            key='noload' if t==8 else 'executable' if flags&4 else 'data'
            sizes[key]+=b-a
        entries[name]=dict(object=p.relative_to(out).as_posix(),sha256=digest(p),
                           kind=kind,source=origin,source_sha256=digest(source),
                           input_bytes=dict(sizes),sections=len(parts))
        totals.update(sizes)
        kinds[kind]+=1
    require(set(DATA_GENERATORS).union(GENERATED_C)<=set(entries),'missing generated inputs')
    require(allocated(external)=={'.recovered_0346':(0,3186,1,6)},'external section')
    return dict(inputs=entries,counts=dict(kinds),input_bytes=dict(totals),
                excluded_jump_tables=len(jumps),excluded_jump_bytes=4540,
                external=dict(sha256=digest(external),section='.recovered_0346',bytes=3186),
                scope=__doc__)
