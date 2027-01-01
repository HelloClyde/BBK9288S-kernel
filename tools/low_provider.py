"""Check exact ELF and flat-image ownership of a low C API provider."""
import hashlib,struct
import media_sections as media

def code(path,name,expected,limit):
    blob=path.read_bytes()
    if blob[:6]!=b'\x7fELF\x01\x01':raise ValueError('expected ELF32 little-endian')
    table=struct.unpack_from('<I',blob,32)[0]
    stride,n,strings=struct.unpack_from('<HHH',blob,46)
    rows=[struct.unpack_from('<10I',blob,table+i*stride)for i in range(n)]
    def text(index,start):
        s=rows[index][4]+start
        return blob[s:blob.index(b'\0',s)].decode()
    index,=[i for i,r in enumerate(rows)if text(strings,r[0])=='.c_'+name]
    _,kind,flags,pc,off,size,*_=rows[index]
    if kind!=1 or flags&7!=6 or pc!=expected or size<=0 or pc+size>limit:
        raise ValueError('wrong executable C section for '+name)
    syms,=[s for s in rows if s[1]==2]
    defs=[row for row in struct.iter_unpack('<IIIBBH',blob[syms[4]:syms[4]+syms[5]])
          if row[-1]==index and text(syms[6],row[0])==name]
    sym,=defs
    if sym[1:4]!=(pc,size,0x12):raise ValueError('expected entire symbol STB_GLOBAL/STT_FUNC '+name)
    data=blob[off:off+size]
    if len(data)!=size:raise ValueError('truncated section')
    return data

def check(kernel,candidate,name,expected):
    slot=media.owner(expected)
    if slot is None or name not in media.names(slot):raise ValueError('no C section owner: '+name)
    start,end=media.REGIONS[slot][:2]
    base=0x2000000
    flat=(kernel.parent/'C'/media.filename(slot)).read_bytes()
    if len(flat)!=end-start or candidate[start-base:end-base]!=flat:
        raise ValueError('linked region bytes differ')
    data=code(kernel.parent/'system-C.elf',name,expected,end)
    if data!=code(kernel.parent/'C/C-probe.elf',name,expected,end) or candidate[expected-base:expected-base+len(data)]!=data:
        raise ValueError('linked function bytes differ')
    return dict(section='.c_'+name,entry=hex(expected),size=len(data),sha256=hashlib.sha256(data).hexdigest())
