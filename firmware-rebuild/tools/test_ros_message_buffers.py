"""Original/image-address-C/relocated-C ROS message-buffer differential.

Real queue, timer and circular-packet helpers execute without substitutions.
Only scheduler return is a fixture; blocked-task actual resumption is outside
this micro-oracle. Full RAM, output aliases, native returns and RETI PSR/ABI
compare. Private stopped original guests; no NAND, GUI, USB or hardware.
"""
import source_tree
import argparse,collections,gzip,hashlib,json,random,struct
from pathlib import Path
from test_c_recovery import ROOT,config
from test_system_c import OracleGuest
from link_c_module import build as link_C
from c33_assembly import sha
BASE=0x2740000;SIZE=0x1800;G=0x2319df8;GS=0x400
SELF=BASE+0x100;TASKS=[BASE+0x200,BASE+0x300,BASE+0x400]
BUFFER=BASE+0x800;SOURCE=BASE+0x900;OUTPUT=BASE+0xa00;LENGTH=BASE+0xb00;REPLY=BASE+0xc00
ROOT_MBF=0x2319fa8;MBF=ROOT_MBF+4*40
READY=G+32;TIMER=0x2319e10
FUNCTIONS=[('vcre_mbf',0x2093116,0x209316e),('tsnd_mbf',0x209409c,0x2094226),
 ('trcv_mbf',0x2094226,0x2094426),('ref_mbf',0x2094426,0x209459c),
 ('ipsnd_mbf',0x2094b48,0x2094b52),('mbf_ring_send',0x2094b76,0x2094bf8),
 ('mbf_ring_receive',0x2094bf8,0x2094c80)]
def w(v):return struct.pack('<I',v&0xffffffff)
def h(v):return struct.pack('<H',v&0xffff)
def fragment():
    rows=[]
    for short,start,end in FUNCTIONS:
        name='native_ros_'+short
        row={'name':name,'start':hex(start),'end':hex(end),'source':'ros_message_buffers.c','return':'int'}
        if short in ('tsnd_mbf','trcv_mbf','ref_mbf'):
            row['cpu_boundary']={'kind':'service_reti','body':name+'_body','body_section':'.c_body_'+name}
        rows.append(row)
    return {'functions':rows,'bindings':{'native_ros_create_mbf_root':'0x22523fc',
        'native_ros_send_mbf_root':'0x225244c','native_ros_receive_mbf_root':'0x2252450',
        'native_ros_query_mbf_root':'0x2252454'},'imports':{},
        'ABI':{'vcre_mbf':'int(id,buffer,size,max_size)','tsnd_mbf':'int(id,msg,size,timeout)',
          'trcv_mbf':'int(msg,size_out,id,timeout)','ref_mbf':'int(uint output[4],id)',
          'ipsnd_mbf':'int(id,msg,size)','mbf_ring_send':'int(mbf*,msg,size)',
          'mbf_ring_receive':'int(mbf*,msg)','record_bytes':40,'record_offsets':{
           'receiver_queue':0,'sender_queue':8,'begin':16,'end':20,'read':24,'write':28,
           'maximum':32,'empty':36},'TCB_message_pointer':36,'TCB_message_size_or_output':40}}

def exercise(guests,lookup,out,only=None):
    names={'native_ros_'+n for n,_,_ in FUNCTIONS}
    if only and not only&names:return {'per_function':{},'cases':[],'scope':{}}
    counts=collections.Counter();records=[];rng=random.Random(92881232)
    def one(short,args=(),fix=(),label='',expected=None,psr=0x71f,reply=0,
            receivers=(),senders=(),packet=None,capacity=64,read_offset=0,maximum=32):
        name='native_ros_'+short
        if only and name not in only:return
        arena=bytearray(rng.getrandbits(8)for _ in range(SIZE));glob=bytearray(rng.getrandbits(8)for _ in range(GS))
        def put(a,b):
            raw,start=(arena,BASE)if BASE<=a<BASE+SIZE else(glob,G)
            assert start<=a<=start+len(raw)-len(b),(hex(a),len(b))
            raw[a-start:a-start+len(b)]=b
        def ring(head,nodes):
            chain=[head]+list(nodes)
            for i,n in enumerate(chain):put(n,w(chain[(i+1)%len(chain)])+w(chain[i-1]))
        put(G,w(SELF));put(G+8,b'\x00\x00\x00');put(G+12,h(3));put(G+16,w(100))
        for i,t in enumerate([SELF]+TASKS):
            ring(t,[]);ring(t+8,[]);put(t+16,w(REPLY+i*4));put(t+36,w(OUTPUT if i else SOURCE))
            put(t+40,w(LENGTH));put(t+52,w(150));put(t+56,h(3));put(t+60,bytes([3,3,0,5 if i else 1]));put(t+64,h(0x180));put(t+68,w(0x5a5aa5a5))
        for i in range(8):ring(READY+8*i,[])
        ring(READY+3*8,[SELF]);ring(TIMER,[])
        for ident in range(1,9):
            mbf=ROOT_MBF+ident*40;ring(mbf,[]);ring(mbf+8,[])
            put(mbf+16,w(BUFFER));put(mbf+20,w(BUFFER+capacity));put(mbf+24,w(BUFFER+read_offset));put(mbf+28,w(BUFFER+read_offset));put(mbf+32,w(maximum));put(mbf+36,b'\x01')
        ring(MBF,receivers);ring(MBF+8,senders)
        if packet is not None:
            assert capacity and len(packet)+4<=capacity
            for i,b in enumerate(w(len(packet))+packet):put(BUFFER+(read_offset+i)%capacity,bytes([b]))
            put(MBF+28,w(BUFFER+(read_offset+len(packet)+4)%capacity));put(MBF+36,b'\x00')
        for a,b in fix:
            if isinstance(b,list):ring(a,b)
            else:put(a,b)
        results=[]
        for index,g in enumerate(guests):
            r=g.remote;r.write(BASE,arena);r.write(G,glob)
            def scheduler(remote,regs):return reply&0xffffffff,{'kind':'scheduler-return-fixture'}
            value,events=g.run(lookup[index][name],[v&0xffffffff for v in args],
                handlers={lookup[index]['native_ros_schedule']:scheduler},
                psr=psr if short in ('tsnd_mbf','trcv_mbf','ref_mbf')else None)
            if expected is not None:assert value==expected&0xffffffff,(name,label,index,value,expected)
            results.append({'return':value,'events':events,'arena':r.read(BASE,SIZE).hex(),'globals':r.read(G,GS).hex()})
        if any(r!=results[0]for r in results[1:]):
            differences=[]
            for index in [1,2]:
                for region,start in [('arena',BASE),('globals',G)]:
                    a,b=map(bytes.fromhex,[results[0][region],results[index][region]])
                    differences.extend({'implementation':index,'address':hex(start+i),'original':v,'C':b[i]}
                        for i,v in enumerate(a)if v!=b[i])
            (out/'message-buffers-first-difference.json').write_text(json.dumps({'function':name,'label':label,
                'args':list(args),'fix':[(hex(a),b if isinstance(b,list)else b.hex())for a,b in fix],
                'differences':differences,'results':results},indent=2)+'\n')
            raise AssertionError(name+' '+label+'; see message-buffers-first-difference.json')
        counts[name]+=1;records.append({'function':name,'label':label,
            'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
        if len(records)%200==0:print(f'Message buffers: {len(records)} three-way cases passed',flush=True)
    for ident in [-0x80000000,-1,0,1,4,8,9,0x7fffffff]:
        for maximum in [-1,0,1,4,0x7fffffff]:
            for size in [-1,0,1,5,8,36,0x7fffffff]:
                error=-35 if ident<=0 else -52 if ident>8 else -33 if maximum<=0 or(size<(maximum+4 if maximum+4<0x80000000 else maximum+4-0x100000000)and size!=0)else 0
                one('vcre_mbf',[ident,BUFFER,size,maximum],label=f'create-{ident}-{size}-{maximum}',expected=error)
    for ident in [-1,0,1,8,9,0x7fffffff]:
        for size in [-1,0,1,32,33]:
            for timeout in [-2,-1,0,1]:
                error=-35 if ident<=0 else -52 if ident>8 else -33 if size<=0 or size>32 or timeout<=-2 else 0
                one('tsnd_mbf',[ident,SOURCE,size,timeout],label=f'send-validation-{ident}-{size}-{timeout}',expected=error)
        for timeout in [-2,-1,0,1]:
            error=-35 if ident<=0 else -52 if ident>8 else -33 if timeout<=-2 else -85 if timeout==0 else 0
            one('trcv_mbf',[OUTPUT,LENGTH,ident,timeout],label=f'receive-validation-{ident}-{timeout}',expected=error)
        one('ref_mbf',[OUTPUT,ident],label=f'query-id-{ident}',expected=-35 if ident<=0 else -52 if ident>8 else 0)
    for short in ['tsnd_mbf','trcv_mbf','ipsnd_mbf']:
        for depth,status in [(0,0),(1,0),(0,1),(0,2),(255,255)]:
            for timeout in [-2,-1,0,1]:
                args=[4,SOURCE,1,timeout]if short=='tsnd_mbf'else[4,SOURCE,1]if short=='ipsnd_mbf'else[OUTPUT,LENGTH,4,timeout]
                bad=bool(depth or status&1)
                error=-69 if bad and(short=='trcv_mbf'or short=='tsnd_mbf'and timeout!=0)else -33 if short!='ipsnd_mbf'and timeout<=-2 else -85 if short=='trcv_mbf'and timeout==0 else 0
                one(short,args,[(G+8,bytes([depth,status]))],f'context-{short}-{depth}-{status}-{timeout}',expected=error)
    for maximum in [0,-1,1,32]:
        for short in ['tsnd_mbf','trcv_mbf','ref_mbf']:
            args=[4,SOURCE,1,0]if short=='tsnd_mbf'else[OUTPUT,LENGTH,4,0]if short=='trcv_mbf'else[OUTPUT,4]
            error=-52 if maximum==0 else -33 if short=='tsnd_mbf'and maximum<1 else -85 if short=='trcv_mbf'else 0
            one(short,args,label=f'existence-{short}-{maximum}',maximum=maximum,expected=error)
    for capacity in [0,5,8,16,32,64]:
        for offset in ([0]if not capacity else[0,capacity-1,capacity-2,capacity-4]):
            for size in [0,1,3,7,20,32]:
                error=-2 if capacity==0 else -1 if size+4>capacity else 1
                one('mbf_ring_send',[MBF,SOURCE,size],label=f'ring-send-{capacity}-{offset}-{size}',capacity=capacity,read_offset=offset,expected=error)
                if capacity and size+4<=capacity:
                    packet=bytes((i*17+3)&255 for i in range(size))
                    one('mbf_ring_receive',[MBF,OUTPUT],label=f'ring-receive-{capacity}-{offset}-{size}',capacity=capacity,read_offset=offset,packet=packet,expected=size)
                    one('ref_mbf',[OUTPUT,4],label=f'query-packet-{capacity}-{offset}-{size}',capacity=capacity,read_offset=offset,packet=packet,expected=0)
            one('mbf_ring_receive',[MBF,OUTPUT],label=f'ring-empty-{capacity}-{offset}',capacity=capacity,read_offset=offset,expected=-2 if not capacity else -1)
    for empty in [0,1,2,255]:
        one('mbf_ring_send',[MBF,SOURCE,1],[(MBF+36,bytes([empty]))],f'ring-full-flag-{empty}',expected=-1 if empty==0 else 1)
        # zero packet permits raw nonstandard flag receive without an unbounded length.
        one('mbf_ring_receive',[MBF,OUTPUT],[(MBF+36,bytes([empty])),(BUFFER,w(0))],f'ring-receive-flag-{empty}',expected=-1 if empty==1 else 0)
    for value in [0,1,0x100,0x12345678,0x80000000,0xffffffff]:
        one('ref_mbf',[OUTPUT,4],[(MBF+36,b'\x00'),(BUFFER,w(value))],f'query-header-all-bytes-{value:x}',expected=0)
    for offset in [0,297,299]:
        packet=bytes(i&255 for i in range(256))
        one('mbf_ring_send',[MBF,SOURCE,256],label=f'ring-send-256-{offset}',capacity=300,read_offset=offset,expected=1)
        one('mbf_ring_receive',[MBF,OUTPUT],label=f'ring-receive-256-{offset}',capacity=300,read_offset=offset,packet=packet,expected=256)
        one('ref_mbf',[OUTPUT,4],label=f'query-packet-256-{offset}',capacity=300,read_offset=offset,packet=packet,expected=0)
    for timeout in [-1,1,7,0x7fffffff]:
        for epoch,tick in [(0,0),(3,100),(3,0xfffffffe),(0xffff,0xffffffff)]:
            for short in ['tsnd_mbf','trcv_mbf']:
                args=[4,SOURCE,3,timeout]if short=='tsnd_mbf'else[OUTPUT,LENGTH,4,timeout]
                one(short,args,[(G+12,h(epoch)),(G+16,w(tick))],f'block-{short}-{timeout}-{epoch}-{tick}',capacity=0,reply=-42,expected=-42)
    # Rendezvous copies, timer removal and ready-list updates execute real helpers.
    for size in [1,3,7,32]:
        for timed in [False,True]:
            for context in [0,1,2,255]:
                target=TASKS[0];fix=[(target+62,bytes([context])),(TIMER,[target+8]if timed else[])]
                one('tsnd_mbf',[4,SOURCE,size,0],fix,f'wake-receiver-{size}-{timed}-{context}',receivers=[target],reply=-42,expected=0)
                one('trcv_mbf',[OUTPUT,LENGTH,4,0],fix+[(target+36,w(SOURCE)),(target+40,w(size))],
                    f'wake-sender-{size}-{timed}-{context}',senders=[target],capacity=0,reply=-42,expected=0)
    for sizes in [(1,1,1),(20,1,3),(32,32,1),(7,20,7)]:
        changes=[]
        for t,size in zip(TASKS,sizes):changes.extend([(t+36,w(SOURCE)),(t+40,w(size))])
        one('trcv_mbf',[OUTPUT,LENGTH,4,0],changes,f'refill-senders-{sizes}',senders=TASKS,packet=b'first packet',capacity=40,expected=0)
    for capacity in [0,32]:
        for receivers,senders in [([],[]),([TASKS[0]],[]),([],[TASKS[1]]),([TASKS[0]],[TASKS[1],TASKS[2]])]:
            for empty in [0,1]:
                one('ref_mbf',[OUTPUT,4],[(TASKS[1]+40,w(7)),(MBF+36,bytes([empty])),(BUFFER,w(3))],
                    f'query-waiters-{capacity}-{receivers}-{senders}-{empty}',capacity=capacity,
                    receivers=receivers,senders=senders,expected=0)
    for flags in [0,1,0x80,0x100,0xffff]:
        for short in ['tsnd_mbf','trcv_mbf']:
            args=[4,SOURCE,3,7]if short=='tsnd_mbf'else[OUTPUT,LENGTH,4,7]
            one(short,args,[(SELF+64,h(flags))],f'block-wait-flags-{short}-{flags}',capacity=0,expected=0)
    for at in [BUFFER,BUFFER+1,BUFFER+4,MBF+16,MBF+24,SELF+36]:
        one('mbf_ring_send',[MBF,at,7],label=f'ring-input-alias-{at:x}',expected=1)
        one('mbf_ring_receive',[MBF,at],label=f'ring-output-alias-{at:x}',packet=b'ABCDEFG',expected=7)
    for short in ['ref_mbf','trcv_mbf']:
        for at in [OUTPUT,MBF+16,MBF+20,MBF+24,MBF+28,MBF+32,BUFFER,SELF+36,G+12]:
            args=[at,4]if short=='ref_mbf'else[OUTPUT,at,4,0]
            one(short,args,label=f'output-alias-{short}-{at:x}',packet=b'ABCDEFG',expected=0)
    return {'per_function':dict(counts),'cases':records,'scope':{'description':__doc__,
        'all_RAM_bytes_exact':True,'TCB68_exact':True,'service_entry_PSR_exact':True,
        'callee_saved_SP_exact':True,'scheduler_return_fixture':True,'ring_queue_timer_fixtures':False,
        'actual_blocked_task_resumption_tested':False,'physical_device':False,'NAND_opened':False,
        'unbounded_malformed_lengths_executed':False}}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=ROOT/'firmware-rebuild/build/agent-mbf');a=parser.parse_args()
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    frag=fragment();(out/'profile-fragment.json').write_text(json.dumps(frag,indent=2)+'\n')
    spec=json.loads((ROOT/'firmware-rebuild/profiles/system-c-recovery-9288s.json').read_text())
    existing={f['name']for f in spec['functions']};spec['functions'].extend(f for f in frag['functions']if f['name']not in existing)
    spec['bindings'].update(frag['bindings']);spec.setdefault('imports',{}).update(frag['imports'])
    profile=out/'profile-merged.json';profile.write_text(json.dumps(spec,indent=2)+'\n')
    assert sha(config.SOURCE)=='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
    linked=link_C(out/'image-address-C',address=0x2396000,profile=profile,image_link=True)
    moved=link_C(out/'relocated-C',address=0x2700000,profile=profile)
    lookup=[{f['name']:int(f['start'],16)for f in spec['functions']}]+[{n:int(v,16)for n,v in r['symbols'].items()}for r in [linked,moved]]
    guests=[]
    try:
        for index,name in enumerate(['original','image-address-C','relocated-C']):
            guests.append(OracleGuest(config.SOURCE,out,name))
            if index:
                report=[linked,moved][index-1];directory=[out/'image-address-C',out/'relocated-C'][index-1]
                guests[-1].remote.write(int(report['address'],16),(directory/'C-probe.bin').read_bytes())
        result=exercise(guests,lookup,out)
        with gzip.open(out/'message-buffers-cases.json.gz','wt',encoding='utf-8')as f:json.dump(result['cases'],f)
        report={'result':'PASS','cases':len(result['cases']),'per_function':result['per_function'],
            'reference_sha256':sha(config.SOURCE),'source_sha256':sha(source_tree.sources(ROOT/'firmware-rebuild/src').file('ros_message_buffers.c')),
            'profile_sha256':sha(profile),'modules':[linked,moved],'scope':result['scope']}
        (out/'message-buffers-validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
    finally:
        for g in guests:g.close()
if __name__=='__main__':main()
