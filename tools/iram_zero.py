"""Audit reset state, counter and two independent 16-byte reserved ranges."""
from pathlib import Path
import hashlib,struct
SOURCE='iram_initial.c'
REGIONS=(
 ('native_wake_initial','.wake_initial',0x1400,0x2000e54,20),
 ('native_idle_initial','.idle_initial',0x10,0x2001b98,4),
 ('native_boot_reserved','.boot_reserved',0x14e,0x2001cd6,16),
 ('native_speech_alignment','.speech_alignment',0x2001ce6,0x2001ce6,16))
def require(ok,message):
    if not ok:raise ValueError('IRAM initial data: '+message)
def sources(spec):
    return [SOURCE]if any('fixed_wake_entry'in f for f in spec.get('functions',()))else[]
def cut(text):
    # Called after the independently checked idle, display, speech and
    # power cuts. No labels, nonzero words or additional slots are taken.
    for n,sec,v,a,extent in REGIONS:
        words=''.join(' nop ; '+format(i,'08x')+' nop\n'for i in range(a,a+extent,2))
        require(text.count(words)==1,'unqualified zero bytes '+n)
        text=text.replace(words,'')
    return text
def layout(text,whole):
    if whole:
        for anchor,end in (
            (' .recovered_0000 : { *(.recovered_0000) }',0x2000e68),
            (' .native_between_power_idle : { *(.native_between_power_idle) }',0x2001b9c),
            (' .native_after_idle : { *(.native_after_idle) }',0x2001cf6)):
            require(text.count(anchor)==1,'ROM owner '+anchor)
            sec=anchor.split()[0]
            text=text.replace(anchor,anchor+f'\n ASSERT(SIZEOF({sec})==0, "nonempty initial data placeholder")\n . = {end:#x};')
    anchor=' /DISCARD/ :'
    require(text.count(anchor)==1,'linker end')
    for n,sec,v,a,size in REGIONS:
        require(sec not in text and n+' ='not in text,'duplicate owner '+n)
        rule=f' {sec} {v:#x} : AT({a:#x}) {{ KEEP(*({sec})) }}'
        if sec=='.idle_initial':
            # Keep the ROM template read-only. Its reset copy is ordinary
            # writable IRAM, not an ELF-loader mapping or a second object.
            rule=f' {sec} {v:#x} : AT({a:#x}) {{ native_boot_idle_counter = .; KEEP(*({sec})) }}'
            rule+='\n ASSERT(native_boot_idle_counter==0x10, "idle RAM word")'
        if v==0x1400:
            # The speech overlay reuses this VMA later, at a different LMA.
            rule=f' OVERLAY {v:#x} : AT({a:#x}) {{ {sec} {{ KEEP(*({sec})) }} }}'
        rule+=f'''
 ASSERT(LOADADDR({sec})=={a:#x}, "initial load")
 ASSERT(SIZEOF({sec})=={size}, "initial size")
 ASSERT({n}=={v:#x}, "initial address")
'''
        text=text.replace(anchor,rule+anchor)
    return text
def inspect(elf):
    data=Path(elf).read_bytes()
    require(data[:6]==b'\x7fELF\x01\x01','ELF type')
    po,so=struct.unpack_from('<II',data,28)
    ps,pn,ss,sn,st=struct.unpack_from('<5H',data,42)
    secs=[struct.unpack_from('<10I',data,so+i*ss)for i in range(sn)]
    segs=[struct.unpack_from('<8I',data,po+i*ps)for i in range(pn)]
    def name(table,at):
        start=secs[table][4]+at
        return data[start:data.index(0,start)].decode()
    entries=[];expected={};seen=set();indices=set()
    for n,sec,v,a,size in REGIONS:
        (i,s),=[(j,r)for j,r in enumerate(secs)if name(st,r[0])==sec]
        require(s[1:4]==(1,2,v)and s[5]==size,'non-executable read-only section '+n)
        off=s[4]
        segment,=[r for r in segs if r[0]==1 and r[1]<=off and off+size<=r[1]+r[4]]
        require(segment[2]+off-segment[1]==v and segment[3]+off-segment[1]==a and segment[6]==4,'mapping '+n)
        require(data[off:off+size]==bytes(size),'nonzero template '+n)
        indices.add(i);expected[n]=(v,size,17,i)
        entries.append(dict(name=n,section=sec,VMA=hex(v),LMA=hex(a),bytes=size,copied=v!=a,
                            sha256=hashlib.sha256(bytes(size)).hexdigest()))
    for tab in secs:
        require(tab[1]not in (4,9)or tab[7]not in indices,'unexpected relocation')
        if tab[1]!=2:continue
        for p in range(tab[4],tab[4]+tab[5],tab[9]):
            k,at,size,info,other,idx=struct.unpack_from('<IIIBBH',data,p)
            n=name(tab[6],k)
            if n in expected:
                require(n not in seen and (at,size,info,idx)==expected[n],'STT_OBJECT '+n)
                seen.add(n)
            elif info&15 in (1,2):
                require(idx not in indices and all(not(a<=at<a+length)for _,_,_,a,length in REGIONS),'alias '+n)
    require(seen==expected.keys(),'missing object')
    return dict(entries=entries,bytes=56,mutable_after_copy_bytes=24,copied_reserved_bytes=16,ROM_padding_bytes=16,functions_added=0)
def split(full,elf):
    inspect(elf)
    for n,sec,v,a,size in REGIONS:
        p=a-REGIONS[0][3]
        require(full[p:p+size]==bytes(size),'prelink '+n)
    return full[20:]
def verify(elf,probe,stock,rebuilt):
    proof=inspect(elf)
    require(proof==inspect(probe),'prelink vs image')
    for n,sec,v,a,size in REGIONS:
        p=a-0x2000000
        require(stock[p:p+size]==rebuilt[p:p+size]==bytes(size),'changed '+n)
    return proof
