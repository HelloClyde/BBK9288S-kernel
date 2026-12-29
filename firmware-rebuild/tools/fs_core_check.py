"""Reclaim the stock cache/volume/path interval in the full C link.

Old labels exist in the subsystem reconstruction only. Before removing the
interval we validate its exact generated assembly, factory entry boundaries,
SDK addresses, retained inbound calls and older cross-region edge evidence.
"""
import hashlib,struct
from fs_core_map import API,ENTRIES,INCOMING,CROSS_LINKS,PROVIDERS,START,STOP,ORIGINAL,ASSEMBLY
def require(ok,message):
    if not ok:raise ValueError('FS relocation: '+message)
def digest(blob):return hashlib.sha256(blob).hexdigest()
def cut(text,i,j,x,y):
    chunk=text[j:x]
    require(digest(chunk.encode())==ASSEMBLY,'unexpected cache assembly')
    symbols=[r.split()[1]for r in chunk.splitlines()if r.startswith('.globl ')]
    require(symbols==[name for a,name in ENTRIES if a in dict(API).values()],'unexpected API labels')
    require('.section 'not in chunk,'interior section')
    require(text[:i].endswith('.section .recovered_0403,"ax",@progbits\n'),'missing region')
    return text[:i-len('.section .recovered_0403,"ax",@progbits\n')]+'.section .fs_tail,"ax",@progbits\n'+text[y:]
def proof(spec,memory,rom,dest,patches,auxiliary_edges,region_edges,owner):
    entries=tuple((int(f['start'],0),f['name'])for f in spec['functions'] if START<=int(f['start'],0)<STOP)
    require(entries==ENTRIES,'entry names or order')
    require(len(PROVIDERS)==17 and len(ENTRIES)==18,'coverage')
    lookup={a:r for a,r in ENTRIES}
    capacity={name:dest[a]for a,name in entries}
    require(all((START<=at<STOP)==(n in PROVIDERS)and at not in lookup for n,at in capacity.items()),'provider placement')
    exposed=[(int(t['address'],0),int(t['original_target'],0))for t in rom if START<=int(t['original_target'],0)<STOP]
    require(tuple(exposed)==API and all(t['table_kind']=='fs_API'for t in rom if START<=int(t['original_target'],0)<STOP),'eight FS directory pointers')
    indexed={int(p['address'],0):(p['kind'],p['bytes'],int(p['new_target'],0))for p in patches}
    for at,target in API:
        require(indexed.get(at)==('ROM_pointer',4,dest[target]),'missing directory relocation')
    observed=tuple(sorted((int(q['site'],0),int(q['old'],0))for q in region_edges[owner]))
    require(observed==tuple((pc,t)for pc,t,_,_ in INCOMING),'surviving FS incoming transfers')
    for at,old,kind,size in INCOMING:
        ins=memory.decode(at)
        require(ins.relative and ins.target==old and ins.end-at==size,'incoming source instruction')
        require(indexed.get(at)==(kind,size,dest[old]),'incoming relocation')
    cross=[]
    for group in [auxiliary_edges,*region_edges]:
        for row in group:
            pc=int(row['site'],0);old=int(row['old'],0)
            if not START<=pc<STOP:continue
            ins=memory.decode(pc)
            require(ins.relative and ins.target==old and indexed.get(pc)==('relative_transfer',ins.end-pc,dest[old]),'former cross-region transfer')
            cross.append((pc,old))
    require(tuple(sorted(cross))==CROSS_LINKS,'retired FS outbound transfers')
    return dict(start=hex(START),end=hex(STOP),bytes=STOP-START,
        providers={k:hex(v)for k,v in capacity.items()},removed_assembly=ASSEMBLY,
        live_API_words=[hex(a)for a,t in API],surviving_relative_transfers=len(INCOMING),
        retired_cross_region_sources=[hex(a)for a,t in CROSS_LINKS],
        scope='The 22 outgoing legacy sources were validated before omission. Their C replacements use ELF relocations instead.')
def verify_link(elf,probe,base,body,rebuilt,found,Image,opcodes,report):
    import low_provider
    require(digest(body[START-base:STOP-base])==ORIGINAL,'stock text')
    require(not any(name.startswith('legacy_')and name[7:]in set(dict(ENTRIES).values())for name in found),'obsolete label')
    image=Image(rebuilt,base,0x2000e54,0x209a000,opcodes)
    for at,t in API:
        name=dict(ENTRIES)[t]
        require(struct.unpack_from('<I',rebuilt,at-base)[0]==found[name],'SDK destination')
    for pc,t,kind,n in INCOMING:
        instruction=image.decode(pc)
        require(instruction.relative and instruction.target==found[dict(ENTRIES)[t]]and instruction.end==pc+n,'final inbound destination')
    cursor=START;occupied=0
    for name in PROVIDERS:
        at=found[name]
        require(cursor<=at<STOP and not any(rebuilt[cursor-base:at-base]),'nonzero padding or overlap')
        code=low_provider.code(elf,name,at,STOP)
        require(code==low_provider.code(probe,name,at,STOP)==rebuilt[at-base:at-base+len(code)],'provider bytes '+name)
        cursor=at+len(code);occupied+=len(code)
    require(cursor<=STOP and not any(rebuilt[cursor-base:STOP-base]),'trailing bytes')
    report.update(executable_C_bytes=occupied,trailing_zero_bytes=STOP-cursor,verified_live_edges=56)
    return report
