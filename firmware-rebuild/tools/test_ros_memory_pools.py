"""Three private factory-image guests compare complete ROS memory-pool C.

Native/C at 02396000/relocated C at 02700000 execute actual pool allocation,
descriptor moves, coalescing, queries and queue/timer helpers. Blocking and
wakeup microcases use a named scheduler-return fixture, not a context-switch
claim. Queue helpers' private current-TCB PSR scratch low CCR bits are recorded
then normalized; all public RETI PSRs and other memory bytes remain exact.
No NAND, hardware, USB, GUI, whole-system suite or package is opened.
"""
import source_tree
from pathlib import Path
import argparse,collections,gzip,hashlib,json,random,struct
from test_c_recovery import ROOT,config
from test_system_c import OracleGuest
from link_c_module import build
from c33_assembly import sha
BASE=0x2740000;SIZE=0x5000;G=0x2319900;GS=0x1000
ROOT_TASK=0x231a2c8;TASKS=[ROOT_TASK+72*i for i in range(9)];SELF=TASKS[1]
CURRENT=0x2319df8;DEPTH=0x2319e00;STATUS=DEPTH+1;TIMER=0x2319e10;READY=0x2319e18
MPL=0x231a0f0;MPF=0x231a1f0;OUT=BASE+0x100;START=BASE+0x1000;END=START+1024
def w(x):return struct.pack('<I',x&0xffffffff)
def h(x):return struct.pack('<H',x&0xffff)

def exercise(guests,lookup,out,only=None):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    counts=collections.Counter();records=[];rng=random.Random(9288164);serial=0
    returns_void={'native_ros_pool_shift_lower','native_ros_pool_shift_higher'}
    def fresh():
        arena=bytearray(rng.getrandbits(8)for _ in range(SIZE));glob=bytearray(rng.getrandbits(8)for _ in range(GS))
        def put(at,data):
            raw,start=(arena,BASE)if BASE<=at<BASE+SIZE else(glob,G)
            assert start<=at and at+len(data)<=start+len(raw),(hex(at),len(data))
            raw[at-start:at-start+len(data)]=data
        def ring(head,nodes=()):
            chain=[head]+list(nodes)
            for i,at in enumerate(chain):put(at,w(chain[(i+1)%len(chain)])+w(chain[i-1]))
        put(CURRENT,w(SELF));put(DEPTH,b'\0\0\0');put(0x2319e04,h(3));put(0x2319e08,w(100))
        for t in TASKS:
            ring(t);ring(t+8);put(t+16,w(BASE+0x3000+(t-TASKS[0])//72*16));put(t+52,w(0))
            put(t+56,h(0));put(t+60,bytes([3,3,0,1]));put(t+64,h(0x20));put(t+68,w(0xdeadbeef))
        ring(TIMER)
        for p in range(8):ring(READY+8*p,[SELF]if p==3 else[])
        put(READY+64,w(0xffffffff))
        for root,start in [(MPL,START),(MPF,START+0x1000)]:
            for ident in range(1,9):
                at=root+32*ident;ring(at);put(at+8,struct.pack('<6I',start,start+1024,start,start+1024,0,16 if root==MPF else 0))
        return arena,glob,put,ring
    state=None
    def one(short,args=(),label='',reset=True,mutate=None,expected=None):
        nonlocal state,serial
        name='native_ros_'+short
        if only and name not in only:return
        serial+=1
        if reset:
            state=fresh()
            if mutate:mutate(state[2],state[3])
            for g in guests:g.remote.write(BASE,state[0]);g.remote.write(G,state[1])
        elif mutate:
            for g in guests:
                def put(at,data):g.remote.write(at,data)
                def ring(head,nodes=()):
                    chain=[head]+list(nodes)
                    for i,at in enumerate(chain):put(at,w(chain[(i+1)%len(chain)])+w(chain[i-1]))
                mutate(put,ring)
        results=[];scratch=[]
        for index,g in enumerate(guests):
            def fixture(remote,regs):
                return -42,{'kind':'scheduler-return-fixture','status':remote.read(STATUS,1).hex()}
            value,events=g.run(lookup[index][name],[x&0xffffffff for x in args],handlers={lookup[index]['native_ros_schedule']:fixture},
                psr=0x71f if short in ['tget_blk','rel_blk','tget_blf','rel_blf','ref_mpl','ref_mpf',
                                     'ipget_blk','irel_blk','ipget_blf','irel_blf']else None)
            if name in returns_void:value=None
            if expected is not None:assert value==expected&0xffffffff,(name,label,index,value,expected)
            glob=bytearray(g.remote.read(G,GS));arena=g.remote.read(BASE,SIZE)
            saved=struct.unpack_from('<I',glob,SELF+68-G)[0];scratch.append(hex(saved))
            struct.pack_into('<I',glob,SELF+68-G,saved&~15)
            results.append({'return':value,'events':events,'globals':glob.hex(),'arena':arena.hex()})
        if results[1:]!=[results[0]]*2:
            (out/'first-difference.json').write_text(json.dumps({'function':name,'label':label,'arguments':list(args),
                'results':results,'current_TCB_raw_saved_PSR':scratch},indent=2)+'\n')
            raise AssertionError(name+' '+label+'; see first-difference.json')
        counts[name]+=1;records.append({'function':name,'label':label,'args':list(args),'current_TCB_raw_saved_PSR':scratch,
            'result_sha256':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
        if serial%100==0:print('pool cases passed:',serial,flush=True)

    for ident in [-1,0,1,8,9,0x7fffffff,0x80000000]:
        error=-35 if ident<=0 or ident>=0x80000000 else-52 if ident>8 else 0
        one('vcre_mpl',[ident,START,END],f'create-id-{ident}',expected=error)
        one('vcre_mpf',[ident,START,END,16],f'create-fixed-id-{ident}',expected=error)
    for skew in range(4):
        for span in [0,7,8,9,12,16,31,32]:
            one('vcre_mpl',[4,START+skew,START+span],f'create-alignment-{skew}-{span}')
    for size in [-1,0,1,3,4,7,16,1016,1017,0x7fffffff]:
        one('vcre_mpf',[4,START+1,END-1,size],f'create-fixed-alignment-{size}')
    for short,args in [('vcre_mpl',[4,0xfffffffc,0x100]),('vcre_mpf',[4,0xfffffffc,0x100,16])]:
        one(short,args,'create-wraparound-is-native-policy')
    for ident in [-1,0,1,8,9,0x80000000]:
        for short,args in [('tget_blk',[OUT,ident,8,0]),('tget_blf',[OUT,ident,0]),
                           ('rel_blk',[ident,START]),('rel_blf',[ident,START+0x1000]),
                           ('ref_mpl',[OUT,ident]),('ref_mpf',[OUT,ident])]:
            one(short,args,f'API-id-{ident}')
    for short,args in [('tget_blk',[OUT,4,0,-2]),('tget_blk',[OUT,4,-1,0]),('tget_blk',[OUT,4,1025,0]),
                       ('tget_blk',[OUT,4,8,-2]),('tget_blf',[OUT,4,-2])]:
        one(short,args,'invalid-size-timeout',expected=-33)
    for depth,status,timeout in [(1,0,-1),(0,1,1),(255,255,-2),(1,0,0),(0,1,0)]:
        def context(put,ring):put(DEPTH,bytes([depth,status]))
        one('tget_blk',[OUT,4,8,timeout],f'context-{depth}-{status}-{timeout}',mutate=context)
        one('tget_blf',[OUT,4,timeout],f'fixed-context-{depth}-{status}-{timeout}',mutate=context)
    for short,args in [('tget_blk',[OUT,4,8,0]),('rel_blk',[4,START]),('ref_mpl',[OUT,4]),
                       ('tget_blf',[OUT,4,0]),('rel_blf',[4,START]),('ref_mpf',[OUT,4])]:
        def absent(put,ring):put((MPF if short.endswith(('blf','mpf'))else MPL)+4*32+8,w(0))
        one(short,args,'absent-pool',mutate=absent,expected=-52)
    for count in [-1,0,1,2,7]:
        for short in ['pool_shift_lower','pool_shift_higher']:
            one(short,[BASE+0x3800,count],f'overlapping-descriptor-shift-{count}')
    for size in [0,1,4,8,16,1020,1024,0x7fffffff,0x80000000]:
        one('pool_allocate',[MPL+128,OUT,size],f'raw-allocator-size-{size}')
    for size in [1,3,4,7,16,63,128,511,1016,1017,0x7fffffff]:
        one('ipget_blk',[OUT,4,size],f'ISR-poll-aligned-size-{size}')
    one('ipget_blf',[OUT,4],'ISR-fixed-poll')
    for root in [MPL,MPF]:
        p=root+128;start=START+(0x1000 if root==MPF else 0);fresh_case=True
        outputs=[]
        for n,size in enumerate([32,64,48,80,32,64]):
            one('pool_allocate',[p,OUT+4*n,size],f'sequence-allocate-{root:x}-{size}',reset=fresh_case,expected=0)
            fresh_case=False;outputs.append(start+sum([32,64,48,80,32,64][:n]))
        for n in [1,3,2]:one('pool_release',[p,outputs[n]],f'coalesce-middle-left-right-{root:x}-{n}',reset=False,expected=0)
        one('pool_allocate',[p,OUT+32,32],'reuse-split-and-table-lower',reset=False,expected=0)
        one('pool_allocate',[p,OUT+36,160],'reuse-exact-free-record',reset=False,expected=0)
        one('pool_release',[p,outputs[5]],'tail-reclaim',reset=False,expected=0)
        one('pool_release',[p,outputs[4]],'tail-reclaim-followed-by-free-previous',reset=False,expected=0)
        one('pool_release',[p,start+1],'unknown-descriptor-address',reset=False,expected=-1)
        one('ref_mpl'if root==MPL else'ref_mpf',[OUT+64,4],'fragmented-query',reset=False,expected=0)
        # Reclaiming the tail must also reclaim its preceding free descriptor;
        # native ROS deliberately leaves that dead descriptor's old size word.
        for n in range(3):
            one('pool_allocate',[p,OUT+4*n,32],f'tail-free-previous-setup-{root:x}-{n}',reset=n==0,expected=0)
        one('pool_release',[p,start+32],'free-preceding-tail-record',reset=False,expected=0)
        one('pool_release',[p,start+64],'tail-with-free-previous',reset=False,expected=0)
        # A reusable exact-size record still fails if descriptor slack is zero.
        one('pool_allocate',[p,OUT,128],'no-table-slack-setup-first',expected=0)
        one('pool_allocate',[p,OUT+4,880],'no-table-slack-setup-last',reset=False,expected=0)
        one('pool_release',[p,start],'no-table-slack-free-middle',reset=False,expected=0)
        one('pool_allocate',[p,OUT+8,128],'native-no-slack-reuse-rejection',reset=False,expected=-1)
        poll='ipget_blk'if root==MPL else'ipget_blf'
        one(poll,[OUT+12,4,128]if root==MPL else[OUT+12,4],'exhausted-ISR-poll',reset=False,expected=-85)
        one('ref_mpl'if root==MPL else'ref_mpf',[OUT+64,4],'no-slack-query-free-existing-record',reset=False,expected=0)
    for short,start in [('rel_blk',START),('rel_blf',START+0x1000)]:
        for at in [start-1,start,start+1,start+1024]:one(short,[4,at],f'release-range-or-unallocated-{at:x}',expected=-33)
    for root,query in [(MPL,'ref_mpl'),(MPF,'ref_mpf')]:
        def query_wait(put,ring):ring(root+128,[TASKS[8]])
        one(query,[OUT,4],'empty-query-and-first-waiter-8',mutate=query_wait,expected=0)
    for root,get in [(MPL,'tget_blk'),(MPF,'tget_blf')]:
        for timeout,tick in [(-1,100),(1,0xffffffff),(0x7fffffff,0xfffffffe)]:
            start=START+(0x1000 if root==MPF else 0)
            one('pool_allocate',[root+128,OUT,1016],f'fill-before-block-{root:x}-{timeout}',expected=0)
            def clock(put,ring):put(0x2319e08,w(tick));put(0x2319e04,h(0xffff))
            args=[OUT+4,4,8,timeout]if get=='tget_blk'else[OUT+4,4,timeout]
            one(get,args,f'wait-deadline-{timeout}-{tick:x}',reset=False,mutate=clock,expected=-42)
    for root,release,flag in [(MPL,'rel_blk',512),(MPF,'rel_blf',1024)]:
        start=START+(0x1000 if root==MPF else 0)
        one('pool_allocate',[root+128,OUT,128],f'allocate-before-wake-{root:x}',expected=0)
        one('pool_allocate',[root+128,OUT+4,864],'consume-frontier-but-keep-two-split-slots',reset=False,expected=0)
        def waiters(put,ring):
            waiting=TASKS[2:5];ring(root+128,waiting);ring(TIMER,[t+8 for t in waiting])
            for n,(t,size)in enumerate(zip(waiting,[32,48,512])):
                put(t+44,w(OUT+0x40+4*n));put(t+48,w(size));put(t+60,bytes([n,3,n&1,5]))
                put(t+64,h(flag|0x20));put(t+56,h(3));put(t+52,w(1234))
        one(release,[4,start],'wake-multiple-skip-too-large-unconditional-frame-result',reset=False,mutate=waiters,expected=0)
        for g in guests:
            assert g.remote.read(TASKS[2]+63,1)==b'\x01'and g.remote.read(TASKS[3]+63,1)==b'\x01'
            assert g.remote.read(TASKS[4]+63,1)==b'\x05'
            assert g.remote.read(BASE+0x3000+2*16,4)==w(0)and g.remote.read(BASE+0x3000+3*16,4)==w(0)
        one('ref_mpl'if root==MPL else'ref_mpf',[OUT+0x80,4],'query-remaining-waiter',reset=False,expected=0)
    # ISR release wrappers execute the actual service, allocator and tail reclaim.
    for short,root in [('irel_blk',MPL),('irel_blf',MPF)]:
        start=START+(0x1000 if root==MPF else 0)
        one('pool_allocate',[root+128,OUT,16],short+'-setup',expected=0)
        one(short,[4,start],short+'-actual-release',reset=False,expected=0)
    with gzip.open(out/'cases.json.gz','wt',encoding='utf-8')as f:json.dump(records,f)
    return {'result':'PASS','cases':len(records),'per_function':dict(counts),'scope':__doc__,
            'actual_descriptor_allocators_coalescing_queries_and_queue_helpers':True,
            'public_service_PSR_exact':True,'callee_saved_registers_and_SP_checked':True,
            'only_current_TCB_private_saved_PSR_CCR_low4_normalized':True,
            'physical_device':False,'NAND_opened':False,'whole_system_acceptance':False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=ROOT/'firmware-rebuild/build/agent-pools/validation')
    p.add_argument('--profile',type=Path,default=ROOT/'firmware-rebuild/build/agent-pools/profile-fragment.json')
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    spec=json.loads(a.profile.read_text());assert spec['source_sha256']==sha(config.SOURCE)
    linked=build(out/'image-link',0x2396000,a.profile,True);moved=build(out/'relocated',0x2700000,a.profile)
    original={f['name']:int(f['start'],16)for f in spec['functions']};original['native_ros_schedule']=0x2094ea6
    lookup=[original,*[{**original,**{n:int(v,16)for n,v in r['symbols'].items()}}for r in [linked,moved]]]
    guests=[]
    try:
        guests=[OracleGuest(config.SOURCE,out,n)for n in ['factory','image-link-C','relocated-C']]
        for i,(name,r)in enumerate([('image-link',linked),('relocated',moved)],1):
            guests[i].remote.write(int(r['address'],16),(out/name/'C-probe.bin').read_bytes())
        report=exercise(guests,lookup,out)
        report.update({'factory_sha256':sha(config.SOURCE),'C_source_sha256':sha(source_tree.sources(ROOT/'firmware-rebuild/src').file('ros_memory_pools.c')),
                       'test_source_sha256':sha(Path(__file__)),'profile_sha256':sha(a.profile),'image_link':linked,'relocated':moved})
        (out/'ROS-memory-pools-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        print(json.dumps(report,indent=2))
    finally:
        for g in guests:g.close()
if __name__=='__main__':main()


