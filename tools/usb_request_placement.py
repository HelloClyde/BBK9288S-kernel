"""Relocate the 54 stock USB request and SCSI handlers to retired code."""
import hashlib,struct
from fs_physical_placement import FONT
START=0x2085c5a
STOP=0x2087ba6
BODY='59bdd71be77055984503cf292206f2e03f1fe936db8b047f8b0f491e9502e9fa'
OLD_REMOVALS='546d7fc1aece0fb361f2efba1e45266a25de5b96f3503ba786a66ad2e0b9e571'
NEW_REMOVALS='abd0b3086171d8df6aec2874cb9fe033b5a43ddd1b0fae61d21bd5d47a74ea83'
PROVIDERS=(
    (0x2085c5a,0x2085cd4,'native_usb_cbi_status_start',162),
    (0x2085cd4,0x2085d92,'native_usb_cbi_status_wait',214),
    (0x2085d92,0x2085db8,'native_usb_standard_request',126),
    (0x2085db8,0x2085df4,'native_usb_class_request',50),
    (0x2085df4,0x2085e1a,'native_usb_vendor_request',34),
    (0x2085e1a,0x20860d4,'native_usb_get_status',408),
    (0x20860d4,0x2086316,'native_usb_clear_feature',610),
    (0x2086316,0x20864b0,'native_usb_set_feature',264),
    (0x20864b0,0x2086538,'native_usb_set_address',100),
    (0x2086538,0x2086694,'native_usb_get_descriptor',268),
    (0x2086694,0x2086740,'native_usb_get_configuration',132),
    (0x2086740,0x20867fe,'native_usb_set_configuration',170),
    (0x20867fe,0x20868a8,'native_usb_get_interface',120),
    (0x20868a8,0x2086942,'native_usb_set_interface',108),
    (0x2086942,0x2086946,'native_usb_reject_request',4),
    (0x2086946,0x2086b1a,'native_usb_configure_endpoints',734),
    (0x2086b1a,0x2086c20,'native_usb_bot_reset_request',112),
    (0x2086c20,0x2086ccc,'native_usb_get_max_lun',158),
    (0x2086ccc,0x2086d80,'native_usb_adsc_request',146),
    (0x2086d80,0x2086e30,'native_usb_vendor_out',138),
    (0x2086e30,0x2086ee0,'native_usb_vendor_in',138),
    (0x2086ee0,0x2086f9c,'native_usb_check',208),
    (0x2086f9c,0x2086fb8,'native_usb_clear_sense',26),
    (0x2086fb8,0x2086fda,'native_usb_sense_03_02',32),
    (0x2086fda,0x2086ffc,'native_usb_sense_03_11',32),
    (0x2086ffc,0x208701c,'native_usb_sense_04_00',30),
    (0x208701c,0x208703e,'native_usb_sense_04_08_03',32),
    (0x208703e,0x2087060,'native_usb_sense_length',32),
    (0x2087060,0x2087084,'native_usb_sense_opcode',34),
    (0x2087084,0x20870a8,'native_usb_sense_lba',34),
    (0x20870a8,0x20870cc,'native_usb_sense_field',34),
    (0x20870cc,0x20870f0,'native_usb_sense_lun',34),
    (0x20870f0,0x2087114,'native_usb_sense_parameter',34),
    (0x2087114,0x2087138,'native_usb_sense_saving',34),
    (0x2087138,0x208715c,'native_usb_sense_changed',34),
    (0x208715c,0x2087180,'native_usb_sense_reset',34),
    (0x2087180,0x20871ce,'native_usb_test_ready',70),
    (0x20871ce,0x2087262,'native_usb_request_sense',140),
    (0x2087262,0x20872b0,'native_usb_inquiry',78),
    (0x20872b0,0x208734c,'native_usb_read_capacity',124),
    (0x208734c,0x208744a,'native_usb_read_format_capacities',200),
    (0x208744a,0x2087498,'native_usb_mode_select',86),
    (0x2087498,0x208754e,'native_usb_commit_mode_select',148),
    (0x208754e,0x20875b4,'native_usb_find_mode_page',74),
    (0x20875b4,0x208762a,'native_usb_compare_mode_page',126),
    (0x208762a,0x208778c,'native_usb_mode_sense',270),
    (0x208778c,0x20877b2,'native_usb_prevent_allow',34),
    (0x20877b2,0x20878c8,'native_usb_send_diagnostic',74),
    (0x20878c8,0x20878f6,'native_usb_unknown_command',54),
    (0x20878f6,0x20879be,'native_usb_read10',166),
    (0x20879be,0x2087a2a,'native_usb_seek10',76),
    (0x2087a2a,0x2087a64,'native_usb_start_stop',62),
    (0x2087a64,0x2087af6,'native_usb_verify10',120),
    (0x2087af6,0x2087ba6,'native_usb_write10',144),
)
GLYPHS=(
    (0x20e180d,0x2087010),
    (0x21043cd,0x208601c),
    (0x2126a4d,0x2086010),
    (0x21318ad,0x2087030),
    (0x213bb4d,0x2087070),
    (0x2150d1d,0x2087994),
    (0x2152599,0x2087a08),
    (0x21543d9,0x20872f0),
    (0x2163647,0x2086588),
    (0x2179e08,0x2087af8),
    (0x218e488,0x2087a4a),
)
CALLBACKS=(
    (0x224eb40,0x2085c5a),
    (0x224eb44,0x2085cd4),
    (0x224eb48,0x2085e1a),
    (0x224eb4c,0x20860d4),
    (0x224eb50,0x2086942),
    (0x224eb54,0x2086316),
    (0x224eb58,0x2086942),
    (0x224eb5c,0x20864b0),
    (0x224eb60,0x2086538),
    (0x224eb64,0x2086942),
    (0x224eb68,0x2086694),
    (0x224eb6c,0x2086740),
    (0x224eb70,0x20867fe),
    (0x224eb74,0x20868a8),
    (0x224eb78,0x2086942),
)
LIVE=(
    (0x2084e0a,0x2085d92),
    (0x2084e12,0x2085db8),
    (0x2084e1a,0x2085df4),
    (0x20855d2,0x2087180),
    (0x20855da,0x20871ce),
    (0x20855e2,0x2087262),
    (0x20855ea,0x2087a2a),
    (0x20855f2,0x20877b2),
    (0x20855fa,0x208778c),
    (0x2085602,0x208734c),
    (0x2085612,0x20872b0),
    (0x208561a,0x20878f6),
    (0x2085622,0x2087af6),
    (0x208562a,0x20879be),
    (0x2085632,0x2087a64),
    (0x208563a,0x208744a),
    (0x2085642,0x208762a),
    (0x208564a,0x20878c8),
    (0x208578a,0x2087498),
)
# The two reset sequences call BOT init and a shared, compiler-local helper
# that conditionally stops DMA. The four old sites must never be patched.
RESET=(
    (0x2086ba8,0x2086bc0,'native_usb_bot_reset_request',0x60),
    (0x208783e,0x2087856,'native_usb_send_diagnostic',0x32))
NAMES={p:n for p,z,n,w in PROVIDERS}
def digest(b):return hashlib.sha256(b).hexdigest()
def require(cond,msg):
    if not cond:raise ValueError('USB request placement: '+msg)
def check_words(body,base,words):
    lo,hi,stamp=FONT
    require(digest(body[lo-base:hi-base])==stamp,'font digest')
    require(len(GLYPHS)==11 and len(CALLBACKS)==15 and tuple(words)==GLYPHS+CALLBACKS,'unaligned scan')
    require([(p,t)for p,t in GLYPHS if not p&1]==[(0x2179e08,0x2087af8),(0x218e488,0x2087a4a)],'aligned glyph data')
    for p,t in GLYPHS:
        require(lo<=p and p+4<=hi and START<=t<STOP and t not in NAMES,'font overlap')
    require([p for p,t in CALLBACKS]==list(range(0x224eb40,0x224eb7c,4)),'table extents')
    require(all(t in NAMES for p,t in CALLBACKS),'callback entry')
    for p,t in words:require(int.from_bytes(body[p-base:p+4-base],'little')==t,'raw overlap')
def validate(spec,image,base,rom,dest,patches,edges):
    require(digest(image.body[START-base:STOP-base])==BODY,'stock image')
    rows=[q for q in spec['functions']if int(q['start'],0)<STOP and START<int(q['end'],0)]
    require(len(rows)==len(PROVIDERS)==54,'entry count')
    require([(int(q['start'],0),int(q['end'],0),q['name'])for q in rows if not q.get('cpu_boundary')]==[q[:3]for q in PROVIDERS],'entry layout')
    slots=[q for q in rom if START<=int(q['original_target'],0)<STOP]
    require(tuple(sorted((int(q['address'],0),int(q['original_target'],0))for q in slots))==CALLBACKS,'ROM tables')
    require(len(LIVE)==19 and tuple(sorted((int(q['site'],0),int(q['old'],0))for q in edges))==LIVE,'all callers')
    lookup={int(q['address'],0):(q['kind'],q['bytes'],int(q['new_target'],0))for q in patches}
    require(not any(START<=p<STOP for p in lookup),'retired source patched')
    for pc,t in LIVE:
        i=image.decode(pc)
        require(i.relative and i.base=='call' and i.target==t and i.end==pc+6,'old call')
        require(lookup.get(pc)==('relative_transfer',6,dest[t]),'call relocation')
    for q in slots:
        pc=int(q['address'],0);t=int(q['original_target'],0)
        state=pc<0x224eb48
        kind='USB_bounded_state_callback'if state else 'USB_standard_request_callback'
        origin=0x2085c30 if state else 0x2085d92
        proof=q['native_consumer_proof']
        require(q['table_kind']==kind and q['provider']==NAMES[t] and int(proof['entry'],0)==origin,'slot type')
        require(proof['actual_native_CFG_verified'] and int(proof['table'],0)==(0x224eb40 if state else 0x224eb48),'table origin')
        require(lookup.get(pc)==('ROM_pointer',4,dest[t]),'slot relocation')
    for a,b,name,delta in RESET:
        for p,t in ((a,0x2085992),(b,0x2085be0)):
            i=image.decode(p)
            require(i.relative and i.base=='call' and i.end==p+6 and i.target==t,'stock reset transfer')
            owner,=[n for lo,hi,n,size in PROVIDERS if lo<=p<hi]
            require(owner==name,'stock reset caller')
    return dict(start=hex(START),stop=hex(STOP),old_bytes=STOP-START,original_sha256=BODY,former_sections=20,
                callbacks=len(slots),glyph_aliases=len(GLYPHS),live_calls=len(LIVE),retired_calls=4)
def helper(elf):
    b=elf.read_bytes()
    def read(fmt,p):return struct.unpack_from('<'+fmt,b,p)
    pos,=read('I',32);stride,n,shstr=read('HHH',46)
    sect=[read('10I',pos+i*stride)for i in range(n)]
    def text(i,k):
        p=sect[i][4]+k
        return b[p:b.index(b'\0',p)]
    syms,=[row for row in sect if row[1]==2]
    rec,=[q for q in struct.iter_unpack('<IIIBBH',b[syms[4]:syms[4]+syms[5]])if text(syms[6],q[0])==b'reset_bulk_pipes']
    _,pc,size,typ,vis,j=rec
    row=sect[j]
    require(text(shstr,row[0])==b'.c_support' and typ==2 and size==130,'local helper symbol')
    require(row[1]==1 and row[2]&7==6 and row[3]<=pc and pc+size<=row[3]+row[5],'support section')
    off=row[4]+pc-row[3]
    return pc,b[off:off+size]
def check_link(elf,probe,base,image,found,proof):
    import low_provider
    from native_flow import Image
    data=image.body
    first=found[PROVIDERS[0][2]]
    require(first in (0x2085c74,0x2085cb4)and not any(data[START-base:first-base]),'initial placement')
    cursor=first;entries=[]
    for old,stop,name,size in PROVIDERS:
        pc=found[name]
        require(pc==cursor and pc not in NAMES,'entry collision '+name)
        text=low_provider.code(elf,name,pc,STOP)
        require(len(text)==size and text==low_provider.code(probe,name,pc,STOP)==data[pc-base:pc+size-base],'executable '+name)
        entries.append(dict(name=name,address=hex(pc),bytes=size,sha256=digest(text)))
        cursor+=size
    require(cursor-first==6906 and cursor<=STOP and not any(data[cursor-base:STOP-base]),'end padding')
    require(digest(data[FONT[0]-base:FONT[1]-base])==FONT[2],'linked font')
    def call(img,p,t):
        i=img.decode(p)
        require(i.base=='call' and i.relative and i.target==t and i.end==p+6,'linked transfer '+hex(p))
    for pc,t in LIVE:call(image,pc,found[NAMES[t]])
    for pc,t in CALLBACKS:require(image.read32(pc)==found[NAMES[t]],'linked ROM '+hex(pc))
    pc,buf=helper(elf)
    require(helper(probe)==(pc,buf),'helper link')
    require(data[pc-base:pc+len(buf)-base]==buf,'linked helper bytes')
    support=Image(buf,pc,pc,pc+len(buf),image.opcodes)
    call(support,pc+0x26,found['native_usb_stop_dma'])
    routed=[]
    for a,b,name,delta in RESET:
        here=found[name]+delta
        call(image,here,found['native_usb_bot_init'])
        call(image,here+6,pc)
        routed.append(dict(name=name,old_init=hex(a),old_stop=hex(b),new_init=hex(here),shared_call=hex(here+6),new_stop=hex(pc+0x26)))
    proof.update(entries=entries,executable_bytes=cursor-first,zero_fill=STOP-START-(cursor-first),reset_routes=routed,
                 reset_helper=dict(address=hex(pc),bytes=len(buf),sha256=digest(buf)))
def check_displaced(image,dest,patches):
    # The relocation planner first accounts for all stock references, then
    # removes records owned by replaced ranges. Preserve both invariants.
    rows=[q for q in patches if START<=int(q['address'],0)<STOP]
    require(len(rows)==len({q['address']for q in rows})==69,'retired source inventory')
    internal=0
    for row in rows:
        p=int(row['address'],0);i=image.decode(p)
        require(i.base=='call' and i.relative and i.end==p+6,'old USB call '+hex(p))
        require(row['kind']=='relative_transfer' and row['bytes']==6 and int(row['new_target'],0)==dest[i.target],'old USB relocation')
        internal+=int(START<=i.target<STOP)
    require(internal==56,'internal stock calls')
