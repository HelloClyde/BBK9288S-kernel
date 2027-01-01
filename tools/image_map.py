"""Cross-check a directly linked guest image and its ELF32 memory map.

The raw binary is a load-address image, not an ELF loader. A RAM object in
NOLOAD has no payload, but can receive bytes during the startup copy. The
power and speech overlays are separate sources with overlapping runtime
addresses. A per-task initial SP does not establish a worst-case stack bound.
"""
import hashlib
import struct
from collections import Counter

BASE = 0x2000000
HEAP = (0x2400000, 0x2700000)   # native_heap_init rounds both endpoints up
INIT = (0x225270c, 0x2380000, 88440)
# The 88440-byte startup template ends at 0x2268084 (exclusive).
# The RTC byte arrays at 0x2268085 and 0x226808e precede the framebuffer
# pointer at 0x2268098. Neither the two gaps nor the framebuffer pointer
# define the lower bound for RAM. No loaded payload may cross this limit.
RAM_START = INIT[0] + INIT[2]
FRAMES = {'gui':0x2280280,'idle':0x2283280,'audio':0x2286280,'usb':0x2292280}
# Preserve the observed empty interval from the end of the runtime state
# to the console cursor. A down-growing task starts at each upper endpoint.
# These are static exclusion ranges, not runtime stack allocation sizes.
TASK_BASE = 0x2268280
TASK_ORDER = ('gui','idle','audio','usb')
SAVED_FRAME = 80

# Per-image load bias, first VMA and upper bound. Do not sum overlay VMAs.
OVERLAYS = {'boot':(0x2001b88,0x10,0x15e), 'speech':(0x20014f6,0x800,0x3194),
            'power':(0x1fffa54,0x1400,0x2116)}

def require(value,why):
    if not value:
        raise ValueError('image map: '+why)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def sections(raw):
    require(len(raw)>=52 and raw[:7]==b'\x7fELF\x01\x01\x01','ELF32 little endian')
    phoff,shoff=struct.unpack_from('<II',raw,28)
    phsize,phnum,shsize,shnum,names=struct.unpack_from('<5H',raw,42)
    require(phsize==32 and shsize==40 and phnum and 0<names<shnum and
            52<=phoff<=len(raw)-phnum*32 and 52<=shoff<=len(raw)-shnum*40,'table extent')
    records=[struct.unpack_from('<10I',raw,shoff+i*40)for i in range(shnum)]
    strings=records[names]
    require(strings[1]==3 and strings[4]+strings[5]<=len(raw),'name table')
    table=raw[strings[4]:strings[4]+strings[5]]
    loads=[]
    for i in range(phnum):
        typ,off,vma,lma,size,mem,flags,alignment=struct.unpack_from('<8I',raw,phoff+i*32)
        if typ!=1:
            continue
        require(size<=mem and off+size<=len(raw) and vma+mem<=2**32 and lma+size<=2**32,'load range')
        require(flags in (4,5,6) and ((flags==6 and not size) or (flags!=6 and size==mem)),'segment flags')
        require(alignment in (0,1) or not (alignment&(alignment-1)) and (vma-off)%alignment==0,'load alignment')
        loads.append((off,vma,lma,size,mem,flags))
    seen=set()
    owners=set()
    for start,kind,flags,vma,offset,n,_,_,align,_ in records:
        if not flags&2 or not n:
            continue
        end=table.find(b'\0',start)
        require(0<start<end,'section name')
        name=table[start:end].decode('ascii')
        require(name not in seen,'duplicate '+name)
        seen.add(name)
        require(align and not align&(align-1) and vma%align==0,'section alignment '+name)
        # Pinned LLD propagates merge and string flags from pooled constants.
        if name in ('.ro_adp_mode','.ro_support'):
            require(kind==1 and flags==(2 if name=='.ro_adp_mode' else 50),
                    'support constant section '+name)
        else:
            require((kind==8 and flags==3) or (kind==1 and flags in (2,6,54)),'section kind '+name)
        # A VMA alone is ambiguous for overlaid sections. ELF file offset and
        # VMA must both pick the very same bytes in a single PT_LOAD.
        matches=[]
        for i,(p,v,l,f,m,mode) in enumerate(loads):
            pos=vma-v
            if pos<0 or pos+n>m:
                continue
            if kind==8:
                if mode!=6 or f or v!=l:
                    continue
            elif p+pos!=offset or pos+n>f or (flags&4 and not mode&1):
                continue
            if name in ('.ro_adp_mode','.ro_support'):
                require(mode==4 and v==l,'constant load permissions '+name)
            matches.append((i,l+pos))
        require(len(matches)==1,'load ownership '+name)
        owner,lma=matches[0]
        owners.add(owner)
        yield name,kind,flags,vma,lma,n,offset
    require(owners==set(range(len(loads))),'orphan segment')

def task_ranges(slots):
    lower=slots.get('native_runtime_console_state')
    upper=slots.get('native_console_cursor')
    require(lower=={'address':hex(TASK_BASE-4),'bytes':4} and
            upper=={'address':hex(FRAMES['usb']),'bytes':4},'task area anchors')
    low=TASK_BASE
    spans={}
    for role in TASK_ORDER:
        high=FRAMES[role]
        require(low+SAVED_FRAME<=high and high%4==0,'task frame order '+role)
        spans[role]=dict(start=hex(low),stop=hex(high),span=high-low,
                         initial_frame_start=hex(high-SAVED_FRAME))
        low=high
    return spans

def audit(raw,body,spec,code_start):
    """Account precisely for every loaded byte, gap and named RAM interval."""
    upper=BASE+len(body)
    init_src,init_base,init_size=INIT
    init_end=init_base+init_size
    require(init_end<=code_start<upper<=HEAP[0],'image, initialized data or heap limit')
    intervals=[]
    slots=spec['fixed_RAM_objects']
    spans=task_ranges(slots)
    ram=[]
    seen={}
    overlays={k:[]for k in OVERLAYS}
    totals=Counter()
    entries=list(sections(raw))
    separate=any(k in ('.ro_adp_mode','.ro_support') for k,*_ in entries)
    for name,kind,flags,vma,lma,size,offset in entries:
        stop=lma+size
        if kind==8:
            label=name.removeprefix('.bss.')
            require(label!=name and label in slots and slots[label]=={'address':hex(vma),'bytes':size},'RAM profile '+name)
            require(RAM_START<=vma<stop<=init_end and not vma<init_base<stop,'RAM extent '+name)
            require(not any(vma<sp and sp-SAVED_FRAME<stop for sp in FRAMES.values()),'initial task frame '+name)
            require(stop<=TASK_BASE or vma>=FRAMES['usb'],'static RAM in task area '+name)
            ram.append((vma,stop,label))
            continue
        require(BASE<=lma<stop<=upper,'payload extent '+name)
        require(stop<=RAM_START or lma>=code_start,'RAM or startup copy overwritten '+name)
        if vma!=lma:
            keys=[key for key,(bias,a,b)in OVERLAYS.items()if lma-vma==bias and a<=vma<vma+size<=b]
            require(len(keys)==1,'unknown IRAM mapping '+name)
            overlays[keys[0]].append((vma,vma+size,name))
        require(raw[offset:offset+size]==body[lma-BASE:stop-BASE],'payload mismatch '+name)
        if name=='.recovered_0346':
            require((lma,stop,flags)==(0x2065ad6,0x2066748,6),'external range')
            role='external'
        elif flags&4:
            require(name.startswith(('.c_', '.cpu_')) or name in ('.rotate_entry','.rotate_body'),'unclassified executable '+name)
            # Older strict-replay scripts combine helper text and literals.
            role='mixed_support' if name=='.c_support' and not separate else 'executable_sections'
        elif name in ('.ro_adp_mode','.ro_support'):
            role='support_constants'
        else:
            role='startup_template' if name=='.native_after_runtime' else 'read_only'
        totals[role]+=size
        intervals.append((lma,stop,name))
        seen[name]=(vma,size)
    require(seen.get('.native_after_runtime')==(init_src,init_size),'startup template')
    # Development builds no longer contain an external blob.  Older strict
    # replay layouts may still contain the one approved 3186-byte section;
    # this audit remains able to account for either form.
    require(totals['external'] in (0,3186) and '.c_support' in seen,
            'external or support section')
    if separate:
        pool=sum(seen['.c_support'])
        require('.ro_support' in seen and pool%4==0, 'incomplete support split')
        if pool%8:
            require(seen.get('.ro_adp_mode')==(pool,4),'support prefix')
            pool+=4
        else:
            require('.ro_adp_mode' not in seen,'unexpected support prefix')
        require(seen['.ro_support'][0]==pool,'support placement')
    else:
        require(totals['mixed_support']>0,'missing mixed support')
    require(set(slots)=={name for a,b,name in ram},'missing RAM slot')
    require(seen.get('.c_native_input_EnterIdleHalt2',(None,))[0]==0x14,'boot placement')
    cursor=BASE
    holes=0
    for a,b,name in sorted(intervals):
        require(cursor<=a,'overlapping payload '+name)
        require(not any(body[cursor-BASE:a-BASE]),'nonzero unowned bytes before '+name)
        holes+=a-cursor
        cursor=b
    require(cursor==upper and holes+sum(totals.values())==len(body),'image accounting')
    cursor=RAM_START
    named=initialized=0
    for a,b,label in sorted(ram):
        require(cursor<=a,'RAM alias '+label)
        named+=b-a
        if a>=init_base:
            initialized+=b-a
        cursor=b
    banks={}
    for key,entries in overlays.items():
        bias,low,high=OVERLAYS[key]
        require(entries and min(entries)[0]==low and max(entries)[1]==high,'IRAM span '+key)
        banks[key]=dict(load=hex(low+bias),execution=hex(low),span=high-low,
                        occupied=sum(b-a for a,b,_ in entries),sections=len(entries))
    return dict(elf=digest(raw),body=digest(body),image_bytes=len(body),payload_bytes=dict(totals),
                unassigned_zero_bytes=holes,code_base=hex(code_start),startup_end=hex(init_end),
                startup_to_code_gap=code_start-init_end,heap_base=hex(HEAP[0]),heap_end=hex(HEAP[1]),
                image_to_heap_gap=HEAP[0]-upper,named_ram_bytes=named,ram_objects=len(ram),
                initialized_named_bytes=initialized,other_named_bytes=named-initialized,
                task_exclusions=spans,task_capacity_proven=False,
                initial_frame_bytes=SAVED_FRAME,initial_sp={k:hex(v)for k,v in FRAMES.items()},
                iram=banks,whole_system_stack_bound_proven=False,overlay_lifetimes_proven=False)
