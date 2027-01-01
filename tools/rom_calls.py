"""Typed USB, audio and dictionary tables for the unified C33 image."""
import hashlib,struct,subprocess
from fixed_c_data_symbols import ELF32
from c_type_introspection import parse_one
SOURCE='native_callbacks.c'
ROWS=[
    (0x2000234,30,'.native_prefix_runtime_tail','native_prefix_audio_words','prefix.s'),
    (0x2000b60,28,'.native_prefix_tail','native_prefix_dictionary_words','prefix_tail.s'),
    (0x220ff7c,28,'.native_rodata_tail_before_fs_geometry','native_dictionary_mirror','data.s'),
    (0x224e994,16,'.rom_usb_transport_callbacks','native_usb_transport_callbacks','data.s'),
    (0x224eb40,15,'.native_rodata_tail_after_fs_geometry','native_usb_request_callbacks','data.s')]
def require(t,msg):
    if not t:raise ValueError('ROM callback table: '+msg)
def providers(contracts):
    rows={int(x['address'],16):x for x in contracts}
    require(len(rows)==len(contracts),'duplicate address')
    return {a:rows[a] for base,n,*rest in ROWS for a in range(base,base+4*n,4)}
def replace(out,contracts,assembly):
    slots=providers(contracts)
    moved=[v for v in assembly if int(v['address'],16) in slots]
    require(len(moved)==len(slots)==117 and {int(v['address'],16)for v in moved}==set(slots),'slot coverage')
    for base,n,section,name,file in ROWS:
        path=out/file
        text=path.read_text('utf8')
        label=f'.section {section},"a",@progbits\n'
        header=f'.globl {name}\n.type {name},@object\n{name}:\n' if file!='data.s'else ''
        footer=f'.size {name}, .-{name}\n' if header else ''
        words=''.join('.long '+slots[a]['provider']+'\n'for a in range(base,base+n*4,4))
        pattern=label+header+words+footer
        require(text.count(pattern)==1,'symbolic source '+name)
        text=text.replace(pattern,'')
        path.write_bytes(text.encode())
    assembly[:]=[v for v in assembly if int(v['address'],16)not in slots]
    return [dict(address=hex(a),provider=v['provider'],C_source=SOURCE) for a,v in slots.items()]
def compile_data(src,out,compiler,contracts):
    source=src/SOURCE
    cache=out/'ROM-record-C-types'
    cache.mkdir(exist_ok=True)
    ast=parse_one(source,cache,False)
    declarations={row['name']:row['signature'] for row in ast['declarations']}
    slots=providers(contracts)
    require(len(declarations)==86 and set(declarations)=={v['provider']for v in slots.values()},'declaration coverage')
    for name in slots.values():
        require(name['actual_C_signature']==declarations[name['provider']],'declaration discrepancy '+name['provider'])
    for base,n,section,name,file in ROWS:
        expected=[slots[a]['provider']for a in range(base,base+n*4,4)]
        actual=[v['callee']for v in ast['function_references']if v['caller']=='initializer:'+name]
        require(actual==expected,'wrong initializer order '+name)
    obj=out/'native_callbacks.o'
    subprocess.run([str(compiler),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-Wall','-Wextra','-Werror',
                    '-fno-stack-protector','-c',str(source),'-o',str(obj)],check=True)
    verify(obj,contracts,None)
    return obj
def verify(path,contracts,body):
    slots=providers(contracts)
    obj=ELF32(path.read_bytes())
    require(obj.etype==(1 if body is None else 2),'ELF type')
    syms={(x['table'],x['index']):x for x in obj.symbols}
    proofs={}
    for base,n,section,name,file in ROWS:
        item,=[x for x in obj.symbols if x['name']==name]
        require((item['size'],item['type'],item['bind'],item['value'])==(n*4,1,1,base if body else 0),'missing C object '+name)
        sec=obj.sections[item['shndx']]
        require((sec['name'],sec['type'],sec['flags'],sec['address'])==(section,1,2,item['value']),'table placement '+name)
        expected_size=156 if base==0x2000b60 and body else n*4
        require(sec['size']==expected_size,'section extent '+name)
        data=obj.payload(sec)[:n*4]
        if body:
            off=base-0x2000000
            require(body[off:off+n*4]==data,'ROM placement '+name)
        reloc,=[s for s in obj.sections if s['type']in(4,9)and s['info']==item['shndx']]
        require(reloc['type']==4 and reloc['entsize']==12 and reloc['size']==n*12,'relocation count '+name)
        refs={}
        for at,r,bias in struct.iter_unpack('<IIi',obj.payload(reloc)):
            offset=at-item['value']
            require(0<=offset<n*4 and offset%4==0 and offset not in refs,'invalid offset')
            dest=syms[reloc['link'],r>>8]
            require((r&255,bias,dest['name'])==(2,0,slots[base+offset]['provider']),'unexpected R_32 target')
            if body:
                require(dest['type']==2 and dest['bind']==1 and dest['shndx'] not in (0,0xfff1),'not a C procedure')
                require(struct.unpack_from('<I',data,offset)[0]==dest['value'],'wrong linked word')
            else:require(dest['shndx']==0 and dest['bind']==1,'external procedure declaration')
            refs[offset]=dest['name']
        proofs[name]=dict(section=section,start=hex(base),entries=n,bytes_sha256=hashlib.sha256(data).hexdigest(),targets=[refs[i]for i in range(0,n*4,4)])
    return dict(source=SOURCE,tables=proofs,pointers=len(slots),distinct_providers=len(set(x['provider']for x in slots.values())))
