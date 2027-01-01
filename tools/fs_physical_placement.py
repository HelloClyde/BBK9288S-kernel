"""Validate the stock translation and linked placement of seven physical FS providers."""
import hashlib
START=0x2080b8e
STOP=0x2081da0
BODY='40d9b02fe9f1f6135981fb78e34efe69ea43e57d8675c71016f6b6ff7e99f6e7'
OLD_REMOVALS='ded948e0653bf2259303db196a1e3d301eafb058041a292b6e9c41dad3d62b57'
NEW_REMOVALS='772230d2aa24e385ce3ad2dea9537f859521319dd1689fe866403f364b8b55be'
FONT=(0x20d40d0,0x218f150,"f6dc9086e22981d230e67ada07350f2b5c98f2c6adf77c0ede8102231ad50619")
PROVIDERS=(
    (0x2080b8e,0x2080bca,'native_fs_EncodeBlockParity',68),
    (0x2080bca,0x2080d3a,'native_fs_FindFreePhysicalBlock',314),
    (0x2080d3a,0x2080eba,'native_fs_device_format',362),
    (0x2080eba,0x2080ec2,'native_fs_device_sector_count',10),
    (0x2080ec2,0x2081004,'native_fs_ReadPhysicalSector',356),
    (0x2081004,0x208105a,'native_fs_MarkRejectedPhysicalBlock',92),
    (0x208105a,0x2081da0,'native_fs_WritePhysicalRange',3362),
)
GLYPHS=(
    (0x20e267f,0x2081208),
    (0x20eac4d,0x2081408),
    (0x20eb82d,0x20811f8),
    (0x211de2d,0x2080c30),
    (0x21238cd,0x20810f8),
    (0x2144b0d,0x2081194),
    (0x214d995,0x2081248),
    (0x2153755,0x20811f8),
    (0x2158f95,0x2081200),
    (0x2169935,0x20811fc),
    (0x216d9eb,0x2081108),
)
SPANS=(
    (0x2011d99,0x2080c18,0x2011ce6,'native_gui_multiedit_Proc',((0x2011d96,'jreq',0x1811,0x2011d9a),(0x2011d9a,'jrgt',0x80c,0x2011d9c),(0x2011d9c,'cmp',0x6b14,0x2011da0),)),
    (0x2015e7b,0x2081a2e,0x2015e62,'native_gui_progressbar_proc',((0x2015e7a,'ld.w',0x2e40,0x2015e7c),(0x2015e7c,'jrgt',0x81a,0x2015e7e),(0x2015e7e,'cmp',0x6b01,0x2015e82),)),
    (0x20161d7,0x2081518,0x2016160,'native_gui_static_proc',((0x20161d4,'jreq',0x18c8,0x20161d8),(0x20161d8,'jrgt',0x815,0x20161da),(0x20161da,'cmp',0x6b05,0x20161de),)),
    (0x204e013,0x2080c18,0x204dfc0,'native_dictionary_ResultViewProc',((0x204e010,'jreq',0x189f,0x204e014),(0x204e014,'jrgt',0x80c,0x204e016),(0x204e016,'cmp',0x6b15,0x204e01a),)),
    (0x2054995,0x2081418,0x2054910,'native_dictionary_TextViewProc',((0x2054992,'jreq',0x1891,0x2054996),(0x2054996,'jrgt',0x814,0x2054998),(0x2054998,'cmp',0x6b17,0x205499c),)),
    (0x205ac75,0x2080c6a,0x205ac24,'native_filedlg_MainProc',((0x205ac72,'cmp',0x6a33,0x205ac76),(0x205ac76,'jrgt',0x80c,0x205ac78),(0x205ac78,'cmp',0x6b13,0x205ac7c),)),
    (0x2098f33,0x2081b68,0x2098f00,'native_soft_double_to_float',((0x2098f30,'cmp',0x6801,0x2098f34),(0x2098f34,'jrgt',0x81b,0x2098f36),(0x2098f36,'or',0x7407,0x2098f3c),)),
)
LIVE=(
    (0x2081e8e,0x2080ec2),
    (0x2081f3e,0x208105a),
    (0x2081faa,0x208105a),
    (0x2082022,0x208105a),
)
CACHE=(
    (0x207d26c,0x2080d3a),
    (0x207d282,0x2080eba),
)
def require(ok,why):
    if not ok:raise ValueError('physical FS placement: '+why)

def digest(raw):return hashlib.sha256(raw).hexdigest()

def check_words(body,base,hits):
    # An unaligned word touching a C33 instruction is still rejected unless
    # the exact stream below is proved. The glyphs are in immutable GBK data.
    expect=tuple((a,target)for a,target,*_ in SPANS)+GLYPHS
    require(len(SPANS)==7 and len(GLYPHS)==11 and tuple(hits)==expect,'word inventory')
    lo,hi,font_digest=FONT
    require(digest(body[lo-base:hi-base])==font_digest,'font bytes')
    for pc,t in expect:
        require(pc&1 and START<=t<STOP and t not in {a for a,z,n,k in PROVIDERS},'target class')
        require(int.from_bytes(body[pc-base:pc-base+4],'little')==t,'word bytes')
    require(all(lo<=pc and pc+4<=hi for pc,t in GLYPHS),'glyph extent')

def check_sources(spec,image,base,rom,dest,patches,edges):
    rows={int(q['start'],16):(int(q['end'],16),q['name'],q.get('cpu_boundary'))for q in spec['functions']}
    expect={a:(z,name)for a,z,name,size in PROVIDERS}
    require(len(expect)==7 and {a:(z,n)for a,(z,n,cpu)in rows.items()if a<STOP and START<z}==expect,'complete owners')
    require(all(not rows[a][2] for a in expect),'CPU boundary')
    require(digest(image.body[START-base:STOP-base])==BODY,'stock bytes')
    for pc,t,owner,name,stream in SPANS:
        end,label,_=rows[owner]
        require(label==name and owner<=pc and pc+4<=end,'instruction owner')
        pos=owner;seen=[]
        while pos<pc+4:
            i=image.decode(pos)
            require(i.end>pos and i.end<=end,'decode extent')
            if i.end>pc:seen.append((pos,i.base,i.word,i.end))
            pos=i.end
        require(len(seen)==3 and tuple(seen)==stream,'instruction overlap')
    require(not any(START<=int(q['original_target'],16)<STOP for q in rom),'unexpected ROM slot')
    require(tuple(sorted((int(q['site'],16),int(q['old'],16))for q in edges))==LIVE,'live incoming edges')
    lookup={int(q['address'],16):(q['kind'],q['bytes'],int(q['new_target'],16))for q in patches}
    for pc,old in LIVE+CACHE:
        i=image.decode(pc)
        require(i.base=='call' and i.relative and i.end==pc+6 and i.target==old,'old transfer')
        require(dest[old] not in expect and START<=dest[old]<STOP,'new target')
        if (pc,old)in LIVE:
            require(lookup.get(pc)==('relative_transfer',6,dest[old]),'live relocation')
        else:
            source,=[name for a,(z,name,c)in rows.items()if a<=pc<z]
            require(source=='native_fs_format','retired format call')
    return dict(start=hex(START),stop=hex(STOP),old_bytes=STOP-START,original_sha256=BODY,
                opcode_spans=len(SPANS),glyphs=len(GLYPHS),glyph_sha256=FONT[2],
                live_sources=[hex(a)for a,t in LIVE],former_sections=3)

def check_link(elf,probe,base,image,found,proof):
    import low_provider
    expected={a:n for a,z,n,k in PROVIDERS}
    cursor=found[PROVIDERS[0][2]]
    require(cursor in (0x2080ba0,0x2080bc0),'provider base')
    data=image.body
    require(not any(data[START-base:cursor-base]),'leading fill')
    records=[]
    for a,z,name,size in PROVIDERS:
        require(found[name]==cursor and cursor not in expected,'provider order '+name)
        region=low_provider.code(elf,name,cursor,STOP)
        require(region==low_provider.code(probe,name,cursor,STOP)==data[cursor-base:cursor-base+size] and len(region)==size,'C text '+name)
        records.append(dict(name=name,address=hex(cursor),bytes=size,sha256=digest(region)))
        cursor+=size
    require(cursor<=STOP and not any(data[cursor-base:STOP-base]),'trailing fill')
    require(digest(data[FONT[0]-base:FONT[1]-base])==FONT[2],'unchanged GBK data')
    for pc,t in LIVE:
        i=image.decode(pc)
        require(i.base=='call' and i.relative and i.end==pc+6 and i.target==found[expected[t]],'final relocation')
    owner=found['native_fs_format']
    calls=image.trace(owner)['calls']
    cache=[]
    for (pc,t),off in zip(CACHE,(18,58)):
        dest=found[expected[t]]
        require(t not in calls and len(calls.get(dest,()))==1,'cache destination')
        entry=calls[dest][0];site=int(entry['address'],16)
        ins=image.decode(site)
        require(site==owner+off and entry['resolution']=='encoded_relative' and ins.base=='call' and ins.target==dest,'cache call')
        cache.append(dict(old=hex(pc),new=hex(site),target=expected[t]))
    total=sum(q['bytes']for q in records)
    require(total==4564 and STOP-START-total==62,'text extent')
    proof.update(entries=records,executable_bytes=total,zero_fill=62,cache_calls=cache)
