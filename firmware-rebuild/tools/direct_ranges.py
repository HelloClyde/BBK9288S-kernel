"""Attribute executable output ranges to linker inputs, separating constants and alignment.

A source classification is not a proof of instruction reachability. C-origin
code may still contain inline CPU assembly. Input sections and padding use
physical load addresses so the different IRAM overlays remain distinguishable.
"""
import bisect
from collections import Counter
import hashlib
from pathlib import Path
import re

LINE=re.compile(r'^\s*([0-9a-f]+)\s+([0-9a-f]+)\s+([0-9a-f]+)\s+(\d+)\s+(.+?\.o|<internal>):\((.*?)\)$')
CONSTANT=re.compile(r'\.rodata\.(cst(8|16|32)|str(1\.1|1\.4|4\.4))$')

def check(ok,msg):
    if not ok:raise ValueError('executable map: '+msg)

def aligned_float_table(directory,inventory,output,origin,stop,name,tag,size,align):
    """The 80-byte table is aligned to 8 on the input ELF, independently of its map."""
    from elftools.elf.elffile import ELFFile
    check(output=='.c_support' and name=='runtime_format_float' and tag=='.rodata'
          and align==8 and size==80,'unknown padding target')
    check(stop-origin==4 and origin%8==4 and stop%8==0,'unexpected double alignment')
    path=directory/inventory['inputs'][name]['object']
    with path.open('rb')as stream:
        elf=ELFFile(stream)
        sec=elf.get_section_by_name(tag)
        check(elf['e_type']=='ET_REL' and sec and sec['sh_type']=='SHT_PROGBITS' and
              sec['sh_size']==size and sec['sh_addralign']==align and
              sec['sh_flags']==2,'float table input alignment')


def attribute(directory,external,inventory,report,raw,body,allocated,sections,layout):
    """Check map rows against ET_REL ownership and ELF VMA/LMA section bounds."""
    directory=Path(directory).resolve()
    reserve={'system-linked':16,'system-moved':80}[layout]
    # These two leading holes are deliberate relocation probes, not general padding.
    locations={'.c_reused':0x206964c,'.c_reused_aux':0x2077abc}
    holes=re.findall(r'(?m)^[ \t]*([0-9a-f]+)\s+([0-9a-f]+)\s+([0-9a-f]+)\s+1\s+\. \+= (\d+)[ \t]*$',report)
    check(sorted((int(v,16),int(l,16),int(n,16),int(d)) for v,l,n,d in holes)==
          [(x,x,reserve,reserve) for x in sorted(locations.values())],'layout reservation')
    sources={}
    expected={}
    linked={}
    for name,r in inventory['inputs'].items():
        path=directory/r['object']
        check(path.stem==name and path not in sources,'duplicate input')
        check(hashlib.sha256(path.read_bytes()).hexdigest()==r['sha256'],'changed object '+name)
        sources[path]=name
    external=Path(external).resolve()
    check(external not in sources and hashlib.sha256(external.read_bytes()).hexdigest()==inventory['external']['sha256'],'external object')
    sources[external]='external'
    for path,name in sources.items():
        for sec,(a,b,t,flags) in allocated(path).items():
            if flags&4:
                check(t==1,'executable input type')
                expected[(name,sec)]=b-a
            elif t==1 and sec=='.rodata':
                linked[(name,sec)]=b-a
    spans=sorted((l,l+n,v,key)for key,t,flags,v,l,n,_ in sections(raw) if t==1 and flags&4)
    starts=[a for a,b,v,key in spans]
    check(spans and all(spans[i][1]<=starts[i+1] for i in range(len(spans)-1)),'output ordering')
    used={k:[] for _,_,_,k in spans}
    for line in report.splitlines():
        m=LINE.match(line)
        if not m:continue
        vma,lma,n=[int(m[i],16)for i in (1,2,3)]
        if not n:continue
        i=bisect.bisect_right(starts,lma)-1
        if i<0 or lma>=spans[i][1]:continue
        begin,end,virtual,key=spans[i]
        check(lma+n<=end and vma==virtual+(lma-begin),'run/load range '+key)
        owner,tag=m[5],m[6]
        if owner=='<internal>':
            check(key=='.c_support' and CONSTANT.fullmatch(tag),'unknown pooled constant')
            name,kind='linker','constant'
        else:
            path=Path(owner)
            check(path in sources,'unknown map input '+path.name)
            name=sources[path]
            label=(name,tag)
            if label in expected:
                check(expected.pop(label)==n,'input size '+tag)
                kind='external' if name=='external' else 'project_code'
                if kind=='external':
                    check(key==tag=='.recovered_0346' and n==3186,'external placement')
                else:check(inventory['inputs'][name]['kind']=='project_c','unexpected code producer')
            else:
                check(key=='.c_support' and linked.pop(label,None)==n,'unknown or repeated input '+tag)
                kind='constant'
        used[key].append((lma,lma+n,kind,name,tag,int(m[4])))
    check(not expected,'missing executable input')
    totals=Counter()
    ranges=[]
    for lo,hi,vma,key in spans:
        cursor=lo
        def emit(stop,kind,name,tag,following=None):
            nonlocal cursor
            check(cursor<stop<=hi,'overlap '+key)
            length=stop-cursor
            if kind=='alignment':
                # S1C33 lld executable fill is the repeating byte pair 60 00.
                pad=body[cursor-0x2000000:stop-0x2000000]
                if key in locations and cursor==lo:
                    check(locations.pop(key)==cursor and length==reserve,'unexpected layout gap')
                    kind='layout_reserve'
                elif length>3:
                    check(following is not None,'unexpected trailing padding')
                    aligned_float_table(directory,inventory,key,cursor,stop,*following)
                check(pad==(b'\x60\x00'*((length+1)//2))[:length],'unowned bytes '+key)
            totals[kind]+=length
            ranges.append([hex(cursor),hex(vma+cursor-lo),length,key,kind,name,tag])
            cursor=stop
        check(used[key],'empty output '+key)
        for start,stop,kind,name,tag,align in sorted(used[key]):
            check(start>=cursor,'duplicate or overlapping contribution')
            if start>cursor:emit(start,'alignment','linker','',(name,tag,stop-start,align))
            emit(stop,kind,name,tag)
        if cursor<hi:emit(hi,'alignment','linker','')
    check(not locations,'missing reservation')
    check(totals['project_code']==inventory['input_bytes']['executable'],'input/output executable totals')
    check(totals['external']==3186 and sum(totals.values())==sum(b-a for a,b,_,_ in spans),'total')
    return dict(totals=dict(totals),outputs=len(spans),columns=['load','run','bytes','output','kind','object','section'],
                ranges=ranges,scope=__doc__)
