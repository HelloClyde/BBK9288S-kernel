"""Audit/fix emitted S1C33 REL_H/M/L triples using actual CPU PC semantics.

Pinned LLD emits wrong high EXT bits for some distant negative calls. Resolve
only explicit ELF relocation triples; never guess a target from code bytes.
This is a build-time ELF relocation pass, not a runtime trampoline or Hook.
"""
from pathlib import Path
import json,struct
from native_flow import encoded_branch,displacement

def repair(path):
    path=Path(path);raw=bytearray(path.read_bytes())
    if raw[:6]!=b'\x7fELF\x01\x01':raise ValueError('requires ELF32 little-endian')
    shoff=struct.unpack_from('<I',raw,32)[0];stride,count=struct.unpack_from('<HH',raw,46)
    sections=[struct.unpack_from('<10I',raw,shoff+i*stride)for i in range(count)];records=[]
    for section in sections:
        if section[1]!=4:continue # SHT_RELA
        target=sections[section[7]];symtab=sections[section[6]];strings=sections[symtab[6]]
        entries=[struct.unpack_from('<IIi',raw,at)for at in range(section[4],section[4]+section[5],section[9])]
        for index,(at,info,addend)in enumerate(entries):
            if info&255!=7:continue # R_S1C33_REL_H
            if index+2>=len(entries):raise ValueError('truncated C33 relative relocation')
            middle,low=entries[index+1:index+3]
            if middle!=(at+2,(info&~255)|8,addend)or low!=(at+4,(info&~255)|9,addend):raise ValueError('invalid C33 relative triple')
            sym_at=symtab[4]+(info>>8)*symtab[9]
            name_off,value=struct.unpack_from('<II',raw,sym_at)
            ns=strings[4]+name_off;ne=raw.index(0,ns);name=raw[ns:ne].decode()
            offset=target[4]+at-target[3];w0,w1,word=struct.unpack_from('<3H',raw,offset)
            if w0&0xe000!=0xc000 or w1&0xe000!=0xc000 or not 0x800<=word<=0x1fff:raise ValueError('C33 relative relocation is not a branch')
            pc=at+4;expected=(value+addend)&0xffffffff
            before=(pc+displacement(word,(w0&8191,w1&8191)))&0xffffffff
            words=encoded_branch(word,(w0&8191,w1&8191),pc,expected)
            struct.pack_into('<3H',raw,offset,*words)
            after=(pc+displacement(words[2],(words[0]&8191,words[1]&8191)))&0xffffffff
            if after!=expected:raise ValueError('corrected relocation misses symbol')
            records.append({'address':hex(at),'symbol':name,'symbol_target':hex(expected),'LLD_target':hex(before),
                'corrected_target':hex(after),'changed':before!=after})
    path.write_bytes(raw)
    path.with_suffix('.relocations.json').write_text(json.dumps({'relative_triples':len(records),
        'corrected':sum(r['changed']for r in records),'records':records},indent=2)+'\n',encoding='utf-8',newline='\n')
    return records
