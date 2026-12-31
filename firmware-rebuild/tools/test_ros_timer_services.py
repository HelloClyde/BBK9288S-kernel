"""Three-way original/image-address-C/relocated-C ROS timer-service oracle.

All callback queue mutation and ordering execute real original/C functions.
No queue, timer or scheduler traps, NAND, GUI, USB or physical device.
Synthetic intrusive callback rings, ROM-rooted native 36-byte records, signed
epochs, wrap arithmetic, deletion sentinels and output/input aliases are inputs.
"""
import source_tree
import argparse,collections,gzip,hashlib,json,random,struct
from pathlib import Path
from test_c_recovery import ROOT,config
from test_system_c import OracleGuest
from link_c_module import build as link_C
from c33_assembly import sha

BASE=0x2740000;SIZE=0x2000;G=0x2319df8;GS=0xc00
SELF=BASE+0x100;INPUT=BASE+0x1000;OUTPUT=BASE+0x1100
CYCLIC=0x231a52c;ALARM=0x231a64c;QUEUE=0x2319e60;PENDING=0x2319e68
TIMEQ=0x2319e10;EPOCH=G+12;TICK=G+16
FUNCTIONS=[('def_cyc',0x209355a,0x2093636),('act_cyc',0x2093636,0x20936e0),
 ('def_alm',0x20936e0,0x20937ee),('ref_cyc',0x20937ee,0x209386c),
 ('ref_alm',0x209386c,0x20938e2),('vchk_timer',0x20931a4,0x20931be),
 ('get_ver',0x2092bf0,0x2092c36)]
def w(v):return struct.pack('<I',v&0xffffffff)
def h(v):return struct.pack('<H',v&0xffff)
def systime(epoch,tick):return h(epoch)+b'\xa5\x5a'+w(tick)

def fragment():
    rows=[]
    for short,start,end in FUNCTIONS:
        name='native_ros_'+short
        row={'name':name,'start':hex(start),'end':hex(end),'source':'ros_timer_services.c','return':'int'}
        if short not in ('vchk_timer','get_ver'):
            row['cpu_boundary']={'kind':'service_reti','body':name+'_body','body_section':'.c_body_'+name}
        rows.append(row)
    return {'functions':rows,'bindings':{
        'native_ros_define_cyclic_root':'0x2252414','native_ros_activate_cyclic_root':'0x2252418',
        'native_ros_define_alarm_root':'0x225241c','native_ros_query_cyclic_root':'0x2252420',
        'native_ros_query_alarm_root':'0x2252424'},'imports':{},
        'ABI':{'def_cyc':'int(id,handler,action,SYSTIME*)','act_cyc':'int(id,action)',
          'def_alm':'int(id,handler,mode,SYSTIME*)','ref_cyc':'int({SYSTIME left; uint enabled;}*,id)',
          'ref_alm':'int(SYSTIME*,id)','vchk_timer':'int(void)','get_ver':'int(T_VER*)',
          'callback_bytes':36,'cyclic_and_alarm_slots':8,'SYSTIME_bytes':8,'T_VER_bytes':20,
          'PSR':'registration/activation/queries restore exact entry PSR via RETI'}}

def exercise(guests,lookup,out,only=None):
    names={'native_ros_'+n for n,_,_ in FUNCTIONS}
    if only and not only&names:return {'per_function':{},'cases':[],'scope':{}}
    counts=collections.Counter();records=[];rng=random.Random(92881231)
    def one(short,args=(),fix=(),label='',psr=0x71f,expected=None,queued=(),pending=()):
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
        ring(SELF,[]);ring(SELF+8,[]);put(G,w(SELF));put(G+8,b'\x00\x00\x00');put(SELF+68,w(0x5a5aa5a5))
        put(EPOCH,h(3));put(TICK,w(100));put(INPUT,systime(0,7))
        for root,flag in [(CYCLIC,1),(ALARM,2)]:
            for ident in range(1,9):
                cb=root+ident*36;ring(cb,[]);put(cb+8,w(0x2004000));put(cb+12,w(1));put(cb+16,w(1))
                put(cb+20,w(7));put(cb+24,h(0));put(cb+28,w(110+ident*10));put(cb+32,h(3));put(cb+34,bytes([flag]))
        ring(QUEUE,queued);ring(PENDING,pending);ring(TIMEQ,[])
        for a,b in fix:
            if isinstance(b,list):ring(a,b)
            else:put(a,b)
        result=[]
        for index,g in enumerate(guests):
            r=g.remote;r.write(BASE,arena);r.write(G,glob)
            value,events=g.run(lookup[index][name],[v&0xffffffff for v in args],psr=psr if short not in ('get_ver','vchk_timer')else None)
            if expected is not None:assert value==expected&0xffffffff,(name,label,index,hex(value),expected)
            result.append({'return':value,'events':events,'arena':r.read(BASE,SIZE).hex(),'globals':r.read(G,GS).hex()})
        if any(r!=result[0]for r in result[1:]):
            differences=[]
            for index in [1,2]:
                for region,start in [('arena',BASE),('globals',G)]:
                    a,b=map(bytes.fromhex,[result[0][region],result[index][region]])
                    differences.extend({'implementation':index,'address':hex(start+i),'original':v,'C':b[i]}
                        for i,v in enumerate(a)if v!=b[i])
            (out/'timer-services-first-difference.json').write_text(json.dumps({'name':name,'label':label,
                'args':list(args),'fix':[(hex(a),b if isinstance(b,list)else b.hex())for a,b in fix],
                'differences':differences,'results':result},indent=2)+'\n')
            raise AssertionError(name+' '+label+'; see timer-services-first-difference.json')
        counts[name]+=1;records.append({'function':name,'label':label,'digest':hashlib.sha256(json.dumps(result[0],sort_keys=True).encode()).hexdigest()})
        if len(records)%200==0:print(f'Timer services: {len(records)} three-way cases passed',flush=True)
    # Invalid numbers must fail without dereferencing the sentinel/invalid input.
    for ident in [-0x80000000,-1,0,1,8,9,0x7fffffff]:
        for short in ['def_cyc','def_alm']:
            for mode in [0,1,2,0xffffffff]:
                one(short,[ident,0,mode,0xffffffff],label=f'delete-id-{ident}-mode-{mode}',expected=0 if 1<=ident<=8 else -33)
        for action in [0,1,2,3,4,0xffffffff]:
            one('act_cyc',[ident,action],label=f'activate-id-{ident}-action-{action}',expected=0 if 1<=ident<=8 and action<=3 else -33)
        for short in ['ref_cyc','ref_alm']:
            one(short,[OUTPUT,ident],label=f'query-id-{ident}',expected=0 if 1<=ident<=8 else -33)
    for ident in [1,4,8]:
        for action in [0,1,2,3,0x80000000,0xffffffff]:
            for epoch,tick in [(0,0),(0,1),(1,0),(0x7fff,0xffffffff),(0x8000,0),(0xffff,1)]:
                one('def_cyc',[ident,0x2004566,action,INPUT],[(INPUT,systime(epoch,tick))],
                    f'cyclic-validation-{ident}-{action}-{epoch}-{tick}',expected=-33 if action>1 or not(epoch or tick)else 0)
        for mode in [0,1,2,0xffffffff]:
            for epoch,tick in [(0,0),(2,100),(3,99),(3,100),(3,101),(4,0),(0x7fff,0xffffffff),(0x8000,1),(0xffff,0)]:
                valid=mode<=1 and ((epoch<0x8000)if mode else((epoch if epoch<0x8000 else epoch-0x10000)>3 or epoch==3 and tick>=100))
                one('def_alm',[ident,0x2005678,mode,INPUT],[(INPUT,systime(epoch,tick))],
                    f'alarm-validation-{ident}-{mode}-{epoch}-{tick}',expected=0 if valid else -33)
    for short,root in [('act_cyc',CYCLIC),('ref_cyc',CYCLIC),('ref_alm',ALARM)]:
        for flag in [0,1,2,3,0x81,0xff]:
            for action in [0,1,2,3]:
                want=2 if short=='ref_alm'else 1
                args=[4,action]if short=='act_cyc'else[OUTPUT,4]
                one(short,args,[(root+4*36+34,bytes([flag]))],f'exact-type-{short}-{flag}-{action}',expected=0 if flag==want else -52)
    for current_epoch in [0,0x7fff,0x8000,0xffff]:
        for epoch in [0,1,0x7fff,0x8000,0xffff]:
            for tick in [99,100,101]:
                signed=lambda e:e if e<0x8000 else e-0x10000
                valid=signed(epoch)>signed(current_epoch)or(epoch==current_epoch and tick>=100)
                one('def_alm',[4,0,0,INPUT],[(EPOCH,h(current_epoch)),(INPUT,systime(epoch,tick))],
                    f'alarm-absolute-signed-{current_epoch}-{epoch}-{tick}',expected=0 if valid else -33)
    # Deadline arithmetic uses all epoch bits, signed sorting, and native carry.
    for epoch,now in [(0,0),(3,100),(3,0xfffffffe),(0x7fff,0xffffffff),(0x8000,1),(0xffff,0xffffffff)]:
        for delta_epoch,delta_tick in [(0,0),(0,1),(0,0xffffffff),(1,0),(0x7fff,0xffffffff),(0x8000,7),(0xffff,1)]:
            changes=[(EPOCH,h(epoch)),(TICK,w(now)),(INPUT,systime(delta_epoch,delta_tick))]
            for action in [0,1]:
                one('def_cyc',[4,0,action,INPUT],changes,f'cyclic-wrap-{epoch}-{now}-{delta_epoch}-{delta_tick}-{action}',expected=0 if delta_epoch or delta_tick else -33)
            one('def_alm',[4,0,1,INPUT],changes,f'alarm-relative-wrap-{epoch}-{now}-{delta_epoch}-{delta_tick}',expected=-33 if delta_epoch&0x8000 else 0)
            for action in [0,1,2,3]:
                one('act_cyc',[4,action],[(EPOCH,h(epoch)),(TICK,w(now)),(CYCLIC+4*36+24,h(delta_epoch)),(CYCLIC+4*36+20,w(delta_tick))],
                    f'reinit-{epoch}-{now}-{delta_epoch}-{delta_tick}-{action}',expected=0)
    # Sorted, equal-deadline, sign-boundary and pending-ring removal/reinsertion.
    nodes=[CYCLIC+i*36 for i in [1,2,3,4]]
    for deadline_epoch,deadline in [(-32768,0),(-1,0),(0,99),(3,99),(3,100),(3,107),(3,108),(32767,0xffffffff)]:
        for where in ['self','sorted','pending']:
            changes=[]
            for j,n in enumerate(nodes):changes.extend([(n+32,h(deadline_epoch)),(n+28,w(deadline+j))])
            queued=nodes if where=='sorted'else nodes[:3]
            pending=[nodes[3]]if where=='pending'else[]
            one('def_cyc',[4,0x2004566,1,INPUT],changes,f'ordering-{deadline_epoch}-{deadline}-{where}',queued=queued,pending=pending,expected=0)
            one('act_cyc',[4,3],changes,f'reordering-{deadline_epoch}-{deadline}-{where}',queued=queued,pending=pending,expected=0)
            one('def_cyc',[4,0,0xffffffff,0xffffffff],changes,f'delete-ring-{deadline_epoch}-{deadline}-{where}',queued=queued,pending=pending,expected=0)
    for clock_epoch,now in [(0,0),(3,100),(0x7fff,0xffffffff),(0x8000,1),(0xffff,0xffffffff)]:
        for epoch,deadline in [(0,0),(2,99),(3,100),(3,101),(0x8000,0),(0xffff,0xffffffff)]:
            for short,root in [('ref_cyc',CYCLIC),('ref_alm',ALARM)]:
                cb=root+4*36
                one(short,[OUTPUT,4],[(EPOCH,h(clock_epoch)),(TICK,w(now)),(cb+32,h(epoch)),(cb+28,w(deadline)),(cb+12,w(0xa5a5a5a5))],
                    f'query-borrow-{short}-{clock_epoch}-{now}-{epoch}-{deadline}',expected=0)
    # Input alias stores and re-reads: no helper substitutes for queue behavior.
    for short,root in [('def_cyc',CYCLIC),('def_alm',ALARM)]:
        cb=root+4*36
        for at in [cb+8,cb+12,cb+16,cb+20,cb+24,cb+28,EPOCH,SELF+68]:
            one(short,[4,0x2004566,1,at],[(at,systime(0,7))],f'input-alias-{short}-{at:x}',expected=0)
    for short,root in [('ref_cyc',CYCLIC),('ref_alm',ALARM)]:
        cb=root+4*36
        for at in [cb+8,cb+12,cb+16,cb+20,cb+24,cb+28,EPOCH,SELF+56,OUTPUT]:
            one(short,[at,4],label=f'output-alias-{short}-{at:x}',expected=0)
    for psr in [0,1,0x10,0x71f,0xfffff71f]:
        one('def_cyc',[4,0,1,INPUT],label=f'exact-psr-define-{psr}',psr=psr,expected=0)
        one('act_cyc',[4,3],label=f'exact-psr-reinit-{psr}',psr=psr,expected=0)
        one('ref_cyc',[OUTPUT,4],label=f'exact-psr-query-{psr}',psr=psr,expected=0)
    for head in [TIMEQ,TIMEQ+8,SELF+8,0,0xffffffff]:
        one('vchk_timer',fix=[(TIMEQ,w(head))],label=f'timer-head-{head:x}',expected=int(head!=TIMEQ))
    one('get_ver',[0],label='version-null',expected=-33)
    for at in [OUTPUT,OUTPUT+2,CYCLIC+4*36+8,SELF+56,EPOCH]:
        one('get_ver',[at],label=f'version-{at:x}',expected=0)
    return {'per_function':dict(counts),'cases':records,'scope':{'description':__doc__,
        'real_callback_and_queue_functions':True,'all_RAM_bytes_exact':True,'service_entry_PSR_exact':True,
        'callee_saved_registers_SP_exact':True,'timer_traps':False,'physical_device':False,'NAND_opened':False}}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=ROOT/'firmware-rebuild/build/agent-timers');a=parser.parse_args()
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    frag=fragment();(out/'profile-fragment.json').write_text(json.dumps(frag,indent=2)+'\n')
    spec=json.loads((ROOT/'firmware-rebuild/profiles/system-c-recovery-9288s.json').read_text())
    existing={f['name']for f in spec['functions']};spec['functions'].extend(f for f in frag['functions']if f['name']not in existing)
    spec['bindings'].update(frag['bindings']);spec.setdefault('imports',{}).update(frag['imports'])
    profile=out/'profile-merged.json';profile.write_text(json.dumps(spec,indent=2)+'\n')
    assert sha(config.SOURCE)=='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
    linked=link_C(out/'image-address-C',address=0x2396000,profile=profile,image_link=True)
    moved=link_C(out/'relocated-C',address=0x2700000,profile=profile)
    original={f['name']:int(f['start'],16)for f in spec['functions']}
    lookup=[original]+[{n:int(v,16)for n,v in report['symbols'].items()}for report in [linked,moved]]
    guests=[]
    try:
        for index,name in enumerate(['original','image-address-C','relocated-C']):
            guests.append(OracleGuest(config.SOURCE,out,name))
            if index:
                report=[linked,moved][index-1];directory=[out/'image-address-C',out/'relocated-C'][index-1]
                guests[-1].remote.write(int(report['address'],16),(directory/'C-probe.bin').read_bytes())
        result=exercise(guests,lookup,out)
        with gzip.open(out/'timer-services-cases.json.gz','wt',encoding='utf-8')as f:json.dump(result['cases'],f)
        report={'result':'PASS','cases':len(result['cases']),'per_function':result['per_function'],
            'reference_sha256':sha(config.SOURCE),'source_sha256':sha(source_tree.sources(ROOT/'firmware-rebuild/src').file('ros_timer_services.c')),
            'profile_sha256':sha(profile),'modules':[linked,moved],'scope':result['scope']}
        (out/'timer-services-validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
    finally:
        for g in guests:g.close()
if __name__=='__main__':main()
