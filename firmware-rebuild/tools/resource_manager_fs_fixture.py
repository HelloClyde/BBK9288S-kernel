"""Generated FAT12 RAM sectors; algorithms execute in original or recovered C."""
import collections,struct
from resource_manager_oracle_common import F
import test_runtime_fs_first as S

def short(name,attribute=32,cluster=4,size=37):
    d=bytearray(32);assert len(name)==11;d[:11]=name;d[11]=attribute
    struct.pack_into('<HHHI',d,22,0x4a21,0x5822,cluster,size);return bytes(d)

def long_records(text,alias=b'LONGNA~1TXT',attribute=32,cluster=4,size=37):
    entry=short(alias,attribute,cluster,size);units=list(struct.unpack('<'+'H'*(len(text.encode('utf-16le'))//2),text.encode('utf-16le')))
    assert 0<len(units)<=260
    encoded=units+[0]+[0xffff]*12;parts=[];count=(len(units)+12)//13
    for ordinal in range(count,0,-1):
        raw=bytearray(S.lfn(ordinal,S.checksum(entry),last=ordinal==count));chunk=struct.pack('<13H',*encoded[(ordinal-1)*13:ordinal*13])
        raw[1:11]=chunk[:10];raw[14:26]=chunk[10:22];raw[28:32]=chunk[22:26];parts.append(bytes(raw))
    return parts+[entry]

def fat12(mapping):
    data=bytearray(5120);data[:3]=bytes.fromhex('f0ffff')
    for c,v in mapping.items():
        at=c*3//2
        if c&1:data[at]=(data[at]&15)|((v&15)<<4);data[at+1]=(v>>4)&255
        else:data[at]=v&255;data[at+1]=(data[at+1]&240)|((v>>8)&15)
    return bytes(data)

def disk_image(records=None):
    root=records if records is not None else [short(b'FIRST   TXT'),short(b'DIR        ',16,2,0),short(b'SECOND  BIN',32,5,512)]
    raw=b''.join(root);assert len(raw)<=1024;raw+=bytes(1024-len(raw))
    fat=fat12({2:0xfff,4:0xfff,5:0xfff,6:0xfff})
    return {**{base+i:fat[i*512:(i+1)*512]for base in [20,30]for i in range(10)},200:raw[:512],201:raw[512:],
        100:short(b'.          ',16,2,0)+short(b'..         ',16,0,0)+short(b'INNER   TXT',32,6,37)+bytes(416),
        102:bytes((i*7+29)&255 for i in range(512)),103:bytes((i*11+17)&255 for i in range(512)),
        104:bytes((i*13+23)&255 for i in range(512))}

def nested_disk(depth):
    assert 1<=depth<=59
    disk=disk_image([short(b'DIR        ',16,2,0)]);mapping={c:0xfff for c in range(2,depth+3)}
    for level in range(depth):
        cluster=2+level;parent=cluster-1 if level else 0
        contents=[short(b'.          ',16,cluster,0),short(b'..         ',16,parent,0)]
        if level+1<depth:contents.append(short(b'DIR        ',16,cluster+1,0))
        else:contents.append(short(b'LEAF    TXT',32,depth+2,37))
        data=b''.join(contents);disk[100+level]=data+bytes(512-len(data))
    disk[100+depth]=bytes((i*7+31)&255 for i in range(512));fat=fat12(mapping)
    for base in [20,30]:
        for j in range(10):disk[base+j]=fat[j*512:(j+1)*512]
    return disk

def copy_disk(size,attribute=32):
    n=(size+511)//512;chain={4+i:4+i+1 for i in range(max(n-1,0))}
    if n:chain[4+n-1]=0xfff
    fat=fat12(chain);root=short(b'FIRST   TXT',attribute,4 if n else 0,size)+bytes(480)
    return {**{base+i:fat[i*512:(i+1)*512]for base in [20,30]for i in range(10)},200:root,201:bytes(512),
        **{1002+i:bytes((i*7+j*13+19)&255 for j in range(512))for i in range(n)}}

def initialize_fs(guests,disk=None,status=None,partial=None,*,cluster_count=300,first_data=100):
    glob=bytearray(S.GLOBALS_SIZE)
    def put(at,data):glob[at-S.GLOBALS:at-S.GLOBALS+len(data)]=data
    put(0x2308a74,b'\x02');put(0x2308a8c,F.w(200));put(0x2308a9a,struct.pack('<H',2))
    put(S.SC,b''.join(S.sector_record(0,0,p)for p in S.SB))
    put(S.CC,b''.join(S.cluster_record(0,0,p)for p in S.CB))
    put(S.FC,b''.join(S.sector_record(0,0,p)for p in S.FB))
    for at,value in [(0x2308a76,1),(0x2308a78,10),(0x2308a7c,512),(0x2308a98,cluster_count),(0x2308aac,0xff8)]:put(at,struct.pack('<H',value))
    for at,value in [(0x2308a84,20),(0x2308a88,30),(0x2308a90,first_data)]:put(at,F.w(value))
    put(0x2308a9c,b'\x01');put(S.FAT_ERROR,F.w(0x12345678))
    put(0x2308aa8,struct.pack('<H',7))
    for g in guests:
        r=g.remote;r.write(S.BASE,bytes(0xc000));r.write(S.GLOBALS,glob);r.write(0x2308840,F.w(0));r.write(0x2391878,b''.join(F.w(p)for p in S.CWD))
        for at in S.CWD:r.write(at,b'\\\0'+bytes(520))
        r.write(S.READY,F.w(1));r.write(S.THRESHOLDS,struct.pack('<3H',0xfff8,0xff8,0xfff8));r.write(0x2268278,F.w(0x76543210))
        g.model={'disk':dict(disk if disk is not None else disk_image()),'status':dict(status or{}),'partial':dict(partial or{}),'counters':collections.Counter()}

REGIONS=[(S.BASE,0xc000),(S.GLOBALS,S.GLOBALS_SIZE),(0x231a790,20),(0x2268278,4),(0x2391878,26)]
