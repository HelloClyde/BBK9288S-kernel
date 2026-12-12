"""Three-way ROS ref_sys/ref_sem/iwup_tsk oracle.

Full global/arena bytes and returns are compared without masks. Real C
queue/timer helpers execute; only iwup_tsk's scheduler context transfer is
a return fixture. No NAND, GUI, IRQ delivery or physical device is used.
"""
from pathlib import Path
import argparse,collections,gzip,hashlib,json,random,struct
from test_c_recovery import ROOT,config
BASE=0x2740000;SIZE=0x1800;G=0x2319900;GS=0x1100
CURRENT=0x2319df8;READY=0x2319e18;TIMER=0x2319e10;SEMS=0x2319ec4
TASKS=[0x231a2c8+72*i for i in range(9)];SELF=TASKS[1];TARGET=TASKS[4];OUTPUT=BASE+0x100
def w(n):return struct.pack('<I',n&0xffffffff)
def h(n):return struct.pack('<H',n&0xffff)

def exercise(guests,lookup,out,only=None):
    counts=collections.Counter();records=[];rng=random.Random(9288157)
    b=config.SOURCE.read_bytes();assert struct.unpack_from('<I',b,64+0x2252410-0x2000000)[0]==SEMS
    def one(short,args,fix=(),label='',psr=None,expected=None):
        name='native_ros_'+short
        if only and name not in only:return
        arena=bytearray(rng.getrandbits(8)for _ in range(SIZE));glob=bytearray(rng.getrandbits(8)for _ in range(GS))
        def put(at,data):
            region,start=(arena,BASE)if BASE<=at<BASE+SIZE else(glob,G)
            assert start<=at<=start+len(region)-len(data),(hex(at),len(data))
            region[at-start:at-start+len(data)]=data
        def ring(head,nodes):
            chain=[head]+list(nodes)
            for i,n in enumerate(chain):put(n,w(chain[(i+1)%len(chain)])+w(chain[i-1]))
        for task in TASKS:
            ring(task,[]);ring(task+8,[]);put(task+16,w(BASE+0x1000+16*TASKS.index(task)))
            put(task+24,w(0x2005000));put(task+52,w(100));put(task+56,h(3));put(task+58,h(0))
            put(task+60,bytes([3,3,0,4]));put(task+64,h(1));put(task+68,w(0xdeadbeef))
        for priority in list(range(8))+[-128,-1,127]:ring(READY+8*priority,[])
        ring(TIMER,[]);ring(READY+24,[SELF]);put(SELF+63,b'\x01')
        for i in range(1,9):ring(SEMS+12*i,[])
        put(CURRENT,w(SELF));put(0x2319e00,b'\0\0')
        for at,data in fix:
            if isinstance(data,list):ring(at,data)
            else:put(at,data)
        results=[]
        for index,g in enumerate(guests):
            r=g.remote;r.write(BASE,arena);r.write(G,glob)
            def schedule(remote,regs):return 0xffffffd6,{'kind':'scheduler-return-fixture'}
            value,events=g.run(lookup[index][name],[a&0xffffffff for a in args],
                handlers={lookup[index]['native_ros_schedule']:schedule},psr=psr)
            if expected is not None:assert value==expected&0xffffffff,(name,label,index,value,expected)
            results.append({'return':value,'events':events,'arena':r.read(BASE,SIZE).hex(),'globals':r.read(G,GS).hex()})
        if any(r!=results[0]for r in results[1:]):
            (out/'ros-misc-first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,
                'fix':[(hex(a),b if isinstance(b,list)else b.hex())for a,b in fix],'results':results},indent=2)+'\n')
            raise AssertionError(name+' '+label+'; see ros-misc-first-difference.json')
        counts[name]+=1;records.append({'function':name,'label':label,
            'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
        if sum(counts.values())%200==0:print('ROS misc cases passed:',sum(counts.values()),flush=True)
    for state in range(256):
        for output in [OUTPUT,0x2319e00]:
            one('ref_sys',[output],[(0x2319e01,bytes([state]))],f'state-{state}-alias-{output:x}',expected=0)
    sem=SEMS+12*4
    for ident in [-2147483648,-1,0,1,4,8,9,0x7fffffff]:
        for count in [0,1,127,255]:
            for nodes in [[],[TARGET],[TARGET,TASKS[5]]]:
                one('ref_sem',[OUTPUT,ident],[(sem,nodes),(sem+9,bytes([count]))],
                    f'sem-{ident}-{count}-{len(nodes)}',psr=0x71f,expected=-35 if ident<=0 else -52 if ident>8 else 0)
    for node in [TASKS[1],TASKS[8],BASE+0x500,0xfffffffc]:
        one('ref_sem',[OUTPUT,4],[(sem,w(node))],f'reference-raw-pointer-{node:x}',psr=0x71f,expected=0)
    for output in [sem,sem+4,sem+8,sem+9]:
        one('ref_sem',[output,4],[(sem,[TARGET]),(sem+9,b'\xff')],f'alias-store-before-count-{output:x}',psr=0x71f,expected=0)
    for ident in [-2147483648,-1,0,1,4,8,9,0x7fffffff]:
        for exists,state,wakes,flags in [(0,4,0,1),(1,16,0,1),(1,4,1,1),(1,1,0,1),(1,4,0,2),(1,4,0,1)]:
            at=TASKS[ident]if 0<=ident<=8 else TARGET
            one('iwup_tsk',[ident],[(at+24,w(0x2005000*exists)),(at+63,bytes([state])),(at+58,h(wakes)),
                (at+64,h(flags)),(TIMER,[at+8])],f'wakeup-errors-{ident}-{exists}-{state}-{wakes}-{flags}',psr=0x71f)
    for priority in [-128,-1,0,3,7,127]:
        for context in [0,1,255]:
            for timed in [False,True]:
                one('iwup_tsk',[4],[(TARGET+60,bytes([priority&255,0,context,0xad])),(TARGET+64,h(0xffff)),
                    (TIMER,[TARGET+8]if timed else[])],f'wakeup-{priority}-{context}-{timed}',psr=0x71f,expected=0)
    for psr in [0,1,2,4,8,15,16,31,0x700,0x710,0x71f]:
        one('ref_sem',[OUTPUT,4],label=f'sem-PSR-{psr:x}',psr=psr,expected=0)
        one('iwup_tsk',[4],label=f'wakeup-PSR-{psr:x}',psr=psr,expected=0)
    return {'per_function':dict(counts),'cases':records,'scope':{'description':__doc__,
        'all_global_and_arena_bytes_exact':True,'TCB68_PSR_exact':True,'comparison_masks':False,
        'queue_and_timer_helpers_are_real':True,'scheduler_return_fixture':True,
        'public_service_PSR_and_callee_saved_registers_SP_exact':True,'physical_device':False,'NAND_opened':False,
        'actual_suspended_task_resumption_tested':False}}

def main():
    from link_c_module import build
    from test_system_c import OracleGuest
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=ROOT/'firmware-rebuild/build/agent-ros-misc/validation')
    p.add_argument('--profile',type=Path,default=ROOT/'firmware-rebuild/build/agent-ros-misc/private-profile.json')
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);spec=json.loads(a.profile.read_text())
    linked=build(out/'linked',0x2396000,a.profile,image_link=True);moved=build(out/'moved',0x2700000,a.profile)
    lookup=[{f['name']:int(f['start'],16)for f in spec['functions']},
        {n:int(v,16)for n,v in linked['symbols'].items()},{n:int(v,16)for n,v in moved['symbols'].items()}]
    guests=[]
    try:
        for i,name in enumerate(['factory','linked-C','moved-C']):
            g=OracleGuest(config.SOURCE,out,name);guests.append(g)
            if i:g.remote.write(int([linked,moved][i-1]['address'],16),(out/['linked','moved'][i-1]/'C-probe.bin').read_bytes())
        report=exercise(guests,lookup,out);records=report.pop('cases')
        report.update(result='PASS',cases=len(records),reference_sha256=hashlib.sha256(config.SOURCE.read_bytes()).hexdigest(),linked=linked,moved=moved)
        with gzip.open(out/'cases.json.gz','wt',encoding='utf-8')as f:json.dump(records,f)
        (out/'ros-misc-validation.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps({k:v for k,v in report.items()if k not in ('linked','moved')},indent=2))
    finally:
        for g in guests:g.close()
if __name__=='__main__':main()
