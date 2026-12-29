"""NAND family zero. All original entrypoints and ROM aliases are pinned."""
import hashlib
from fs_physical_placement import FONT
START=0x20820a2
STOP=0x2082762
BODY='2cffa91cc7d8fdb02b4763b5a958ab784247c5103d9b45d7310200bcb1524a47'
OLD_REMOVALS='772230d2aa24e385ce3ad2dea9537f859521319dd1689fe866403f364b8b55be'
NEW_REMOVALS='546d7fc1aece0fb361f2efba1e45266a25de5b96f3503ba786a66ad2e0b9e571'
PROVIDERS=(
    (0x20820a2,0x20820c0,'native_fs_Nand0CountZeroBits',36),
    (0x20820c0,0x20820e4,'native_fs_Nand0WaitReady',34),
    (0x20820e4,0x2082110,'native_fs_Nand0ReadStatus',42),
    (0x2082110,0x2082114,'native_fs_Nand0Noop0',4),
    (0x2082114,0x2082118,'native_fs_Nand0Noop1',4),
    (0x2082118,0x2082142,'native_fs_Nand0CheckBlank',52),
    (0x2082142,0x208217a,'native_fs_Nand0CheckBad',62),
    (0x208217a,0x208224a,'native_fs_Nand0EraseBlock',174),
    (0x208224a,0x208235a,'native_fs_Nand0ReadData',256),
    (0x208235a,0x20824ee,'native_fs_Nand0ProgramData',332),
    (0x20824ee,0x208255a,'native_fs_Nand0ReadSpare',96),
    (0x208255a,0x2082638,'native_fs_Nand0ProgramSpare',164),
    (0x2082638,0x2082762,'native_fs_Nand0CopyBack',222),
)
GLYPHS=(
    (0x20d49ed,0x20820f8),
    (0x20e4bcd,0x20820f8),
    (0x20e508d,0x20820d4),
    (0x20e64e1,0x2082510),
    (0x20e6e41,0x2082510),
    (0x20e74eb,0x2082510),
    (0x20ead5f,0x2082510),
    (0x20fc2b5,0x20822fe),
    (0x20fc3ab,0x2082190),
    (0x20fc90b,0x2082390),
    (0x20fc9d5,0x20822fe),
    (0x20fcbb5,0x20822fe),
    (0x20fcc4b,0x2082390),
    (0x20fcc6b,0x2082100),
    (0x20fd2ab,0x2082100),
    (0x20fd5ab,0x2082190),
    (0x20ff2cb,0x20821fc),
    (0x20ffdeb,0x20821fc),
    (0x21090db,0x20821c0),
    (0x21172ad,0x20820f8),
    (0x21176ff,0x2082510),
    (0x211db4d,0x2082254),
    (0x211e72b,0x2082108),
    (0x211eb6b,0x2082108),
    (0x211ec2b,0x2082108),
    (0x211ed8b,0x2082108),
    (0x211f36d,0x2082194),
    (0x2122deb,0x2082510),
    (0x2125e2b,0x2082510),
    (0x212790b,0x2082510),
    (0x2128f8b,0x2082510),
    (0x21292eb,0x2082510),
    (0x212ca0b,0x2082510),
    (0x212d0f9,0x2082588),
    (0x212f95b,0x2082210),
    (0x213186d,0x20820f8),
    (0x2132e0b,0x2082510),
    (0x2138615,0x20822fe),
    (0x213d4fb,0x2082210),
    (0x214074b,0x2082510),
    (0x214196d,0x20820f8),
    (0x214becb,0x2082108),
    (0x214ea3a,0x208227f),
    (0x214ec81,0x2082208),
    (0x2150225,0x2082108),
    (0x21519ab,0x2082510),
    (0x2159255,0x20821be),
    (0x2159335,0x20821f8),
    (0x215d9eb,0x2082510),
    (0x21622cd,0x20820f8),
    (0x2167feb,0x2082190),
    (0x216974b,0x2082510),
    (0x216b2ab,0x2082508),
    (0x216cdbd,0x2082510),
    (0x2170b4d,0x20820f8),
    (0x2176bff,0x2082510),
    (0x2177ccb,0x2082390),
    (0x21784cb,0x2082188),
    (0x217886b,0x2082190),
    (0x217f8e3,0x20821f8),
)
LIVE=(
    (0x20805cc,0x2082110),
    (0x20805d8,0x2082114),
    (0x20805e4,0x2082142),
    (0x20805f0,0x208217a),
    (0x20805fc,0x208224a),
    (0x2080608,0x208235a),
    (0x2080614,0x20824ee),
    (0x2080620,0x208255a),
    (0x208062c,0x2082118),
    (0x208063e,0x2082638),
)
def digest(b):return hashlib.sha256(b).hexdigest()
def require(cond,msg):
    if not cond:raise ValueError('NAND0 placement: '+msg)
def check_words(body,base,words):
    lo,hi,stamp=FONT
    require(digest(body[lo-base:hi-base])==stamp,'font image')
    require(len(GLYPHS)==60 and tuple(words)==GLYPHS,'full unaligned scan')
    require([(p,t)for p,t in words if not p&1]==[(0x214ea3a,0x208227f)],'halfword pair')
    for p,t in words:
        require(lo<=p and p+4<=hi and START<=t<STOP,'font extent')
        require((p|t)&1 and t not in {a for a,z,n,s in PROVIDERS},'code pointer')
        require(int.from_bytes(body[p-base:p+4-base],'little')==t,'font overlap')
def validate(spec,image,base,rom,dest,patches,edges,immediate):
    require(digest(image.body[START-base:STOP-base])==BODY,'stock region')
    rows=[q for q in spec['functions']if int(q['start'],0)<STOP and START<int(q['end'],0)]
    require(len(rows)==len(PROVIDERS)==13,'owner count')
    require([(int(q['start'],0),int(q['end'],0),q['name'])for q in rows if not q.get('cpu_boundary')]==[q[:3]for q in PROVIDERS],'owner ranges')
    require(not any(START<=int(q['original_target'],0)<STOP for q in rom),'unexpected ROM slot')
    require(tuple(sorted((int(q['site'],0),int(q['old'],0))for q in edges))==LIVE,'incoming references')
    lookup={int(q['address'],0):(q['kind'],q['bytes'],int(q['new_target'],0))for q in patches}
    for pc,old in LIVE:
        i=image.decode(pc)
        require(not i.relative and i.base=='add' and immediate(i)==old and i.end==pc+6,'old constructor')
        require(lookup.get(pc)==('code_address_constructor',6,dest[old]),'constructor relocation')
        require(START<=dest[old]<STOP and dest[old]not in {a for a,z,n,s in PROVIDERS},'constructor entry alias')
    return dict(start=hex(START),stop=hex(STOP),old_bytes=STOP-START,original_sha256=BODY,
                glyph_aliases=len(GLYPHS),live_constructors=len(LIVE),former_sections=2)
def check_link(elf,probe,base,image,found,immediate,proof):
    import low_provider,media_sections as media
    original={a:n for a,z,n,k in PROVIDERS}
    first=found[PROVIDERS[1][2]]
    require(first in (0x20820b8,0x20820f8),'provider base')
    data=image.body
    require(not any(data[START-base:first-base]),'leading bytes')
    entries=[];cursor=first
    for a,z,name,size in PROVIDERS:
        site=found[name]
        helper=(a==START)
        if helper:
            require(media.owner(site)==8 and name in media.names(8),'zero-bit helper')
            limit=media.REGIONS[8][1]
        else:
            require(site==cursor and site not in original,'provider address '+name)
            limit=STOP
        text=low_provider.code(elf,name,site,limit)
        require(len(text)==size and text==low_provider.code(probe,name,site,limit)==data[site-base:site-base+size],'code '+name)
        row=dict(name=name,address=hex(site),bytes=size,sha256=digest(text))
        if helper:proof['retained_helper']=row
        else:entries.append(row);cursor+=size
    require(cursor<=STOP and not any(data[cursor-base:STOP-base]),'trailing bytes')
    require(digest(data[FONT[0]-base:FONT[1]-base])==FONT[2],'linked font bytes')
    for pc,old in LIVE:
        i=image.decode(pc)
        require(not i.relative and i.base=='add' and i.end==pc+6 and immediate(i)==found[original[old]],'final constructor')
    require(cursor-first==1442 and len(entries)==12,'provider total')
    proof.update(entries=entries,executable_bytes=cursor-first,zero_fill=STOP-START-(cursor-first))
