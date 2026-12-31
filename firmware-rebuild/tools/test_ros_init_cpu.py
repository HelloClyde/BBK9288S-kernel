"""Private three-way oracle for ROS sys_ini and normal-RET CPU lock APIs.

All original/C guests start from the pinned factory image. C is loaded at
image-link RAM 02396000 and relocated RAM 02700000. Poisoned global memory
detects over-clearing/padding writes. Unlock microcases trap the scheduler to
observe call-time IE and status; separate deferred cases run the real original
scheduler. No NAND/device/USB/GUI or whole-system boot acceptance is implied.
Normal-RET lock APIs expose IE, not arithmetic CCR scratch bits: PSR bits 4..31
are compared exactly and all raw PSRs are retained in the case evidence.
"""
import source_tree
from pathlib import Path
import argparse,collections,gzip,hashlib,json,random,struct
from test_c_recovery import config,ROOT,STACK,STOP
from test_system_c import OracleGuest,RET
from link_c_module import build
from c33_assembly import sha

G=0x2319900;GS=0x1000
DEPTH=0x2319e00;STATUS=DEPTH+1;PENDING=DEPTH+2
ORIGINAL={'native_ros_loc_cpu':0x20927de,'native_ros_unl_cpu':0x2092808,'native_ros_sys_ini':0x2092cde,
          'native_ros_schedule':0x2094ea6}

def invoke(guest,address,psr,handler=None):
    """OracleGuest's native ABI with a deliberately changed public PSR.IE."""
    r=guest.remote;v=[0x13579bdf^i*0x01010101 for i in range(21)]
    v[6:10]=[0]*4;v[15]=0;v[16]=address;v[17]=psr;v[18]=STACK
    r.write(STACK,struct.pack('<I',STOP));r.write(RET,bytes.fromhex('4006'));r.setregs(v)
    if handler:assert r.command(f'Z0,{handler:x},2')=='OK'
    events=[]
    try:
        for _ in range(8):
            assert r.command('c').startswith(('T05','S05'));after=r.regs()
            if after[16]==STOP:break
            assert handler and after[16]==handler,list(map(hex,after))
            events.append({'status':r.read(STATUS,1)[0],'pending':r.read(PENDING,1)[0],
                           'PSR_except_CCR':after[17]&~15})
            after[4]=0xdeadbeef;after[16]=RET;r.setregs(after)
        else:raise AssertionError('call budget exceeded')
    finally:
        if handler:assert r.command(f'z0,{handler:x},2')=='OK'
    assert after[:4]==v[:4]and after[15]==0 and after[18]==STACK+4,'callee-save/SP violation'
    return after[4],after[17],events

def expected_init(raw):
    """Independent sparse-store contract transcribed by native instruction offsets."""
    result=bytearray(raw)
    def put(at,data):result[at-G:at-G+len(data)]=data
    def word(at,value=0):put(at,struct.pack('<I',value))
    def ring(at):word(at,at);word(at+4,at)
    word(0x2319e0c);put(0x2319e04,bytes(2));word(0x2319e08)
    put(DEPTH,b'\0\x03\0');ring(0x2319e10)
    for i in range(8):ring(0x2319e18+8*i)
    word(0x2319e58,0xffffffff);ring(0x2319e60);ring(0x2319e68)
    for i in range(8):
        at=0x2319ed0+12*i;ring(at);put(at+8,b'\1\1')
        at=0x2319f30+20*i;ring(at);put(at+8,bytes(9))
        at=0x2319e70+12*i;ring(at);word(at+8)
        at=0x2319fd0+40*i;ring(at);ring(at+8);put(at+16,bytes(20));put(at+36,b'\1')
        for base in [0x231a110,0x231a210]:
            at=base+32*i;ring(at);put(at+8,bytes(24))
        for base in [0x231a550,0x231a670]:
            at=base+36*i;ring(at);put(at+8,bytes(18));word(at+28);put(at+32,bytes(3))
        at=0x231a310+72*i;ring(at);ring(at+8);put(at+16,bytes(12));put(at+52,bytes(14))
    return bytes(result)

def exercise(guests,lookup,out,only=None):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    rng=random.Random(9288148);counts=collections.Counter();records=[]
    def one(short,depth,status,pending,psr,seed,real_schedule=False):
        name='native_ros_'+short
        if only and name not in only:return
        rng.seed(seed);raw=bytearray(rng.getrandbits(8)for _ in range(GS))
        raw[DEPTH-G:DEPTH-G+3]=bytes([depth,status,pending]);results=[];raw_psrs=[]
        if short=='sys_ini':
            expected=expected_init(raw);expected_return=None;expected_psr=psr&~16&~15
        else:
            expected=bytearray(raw);expected_return=(-69&0xffffffff)if depth else 0
            expected_psr=(psr if depth else psr&~16 if short=='loc_cpu'else psr|16)&~15
            if not depth:
                expected[STATUS-G]=status|3 if short=='loc_cpu'else status&0xfc
                if real_schedule and short=='unl_cpu'and pending&1:expected[PENDING-G]|=1
            expected=bytes(expected)
        for index,g in enumerate(guests):
            g.remote.write(G,raw)
            target=None if real_schedule or short!='unl_cpu'else lookup[index]['native_ros_schedule']
            value,final_psr,events=invoke(g,lookup[index][name],psr,target)
            assert g.remote.read(G,GS)==expected,(short,index,'sparse initialization/state contract')
            if expected_return is not None:assert value==expected_return,(short,index,value,expected_return)
            assert final_psr&~15==expected_psr,(short,index,hex(final_psr),hex(expected_psr))
            if short=='unl_cpu'and not real_schedule:
                assert len(events)==int(not depth and bool(pending&1))
                if events:assert events[0]=={'status':status&0xfc,'pending':pending,'PSR_except_CCR':psr&~15}
            raw_psrs.append(hex(final_psr))
            results.append({'return':None if short=='sys_ini'else value,'PSR_except_CCR':final_psr&~15,
                            'events':events,'globals':g.remote.read(G,GS).hex()})
        if results[1:]!=[results[0]]*2:
            (out/'first-difference.json').write_text(json.dumps({'function':name,'input':[depth,status,pending,psr,seed],
                                                                'results':results},indent=2)+'\n')
            raise AssertionError('three-way oracle mismatch: '+short)
        counts[name]+=1
        records.append({'function':name,'input':[depth,status,pending,hex(psr),seed],
                        'scheduler_fixture':short=='unl_cpu'and not real_schedule,'raw_final_PSR':raw_psrs,
                        'result_sha256':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
    for seed in range(24):
        for psr in [0,16,0x700,0x710,0x71f]:one('sys_ini',seed,seed*7%256,255,psr,seed)
    for value in range(256):
        one('loc_cpu',0,value,255,0x71f,1000+value)
        one('unl_cpu',0,value,value,0x70f,2000+value)
        one('loc_cpu',value,0xa5,0xff,0x710,3000+value)
        one('unl_cpu',value,0xa5,0xff,0x710,4000+value)
    for short in ['loc_cpu','unl_cpu']:
        for depth in [0,1,255]:
            for psr in [0,1,2,4,8,15,16,0x700,0x710,0x71f]:
                one(short,depth,0x5a,1,psr,5000+depth+psr)
    for status in [4,5,6,7,0xff]:
        for psr in [0,16,0x710,0x71f]:one('unl_cpu',0,status,1,psr,6000+status+psr,True)
    with gzip.open(out/'cases.json.gz','wt',encoding='utf-8')as f:json.dump(records,f)
    return {'result':'PASS','cases':len(records),'per_function':dict(counts),'scope':__doc__,
            'sparse_initialized_bytes_and_untouched_padding_checked':True,
            'unl_cpu_scheduler_observed_before_IE_enabled':True,'real_native_deferred_scheduler_cases':20,
            'public_PSR_bits4_to31_exact':True,'CCR_low4_are_private_scratch':True,
            'physical_device':False,'NAND_opened':False,'records':'cases.json.gz'}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=ROOT/'firmware-rebuild/build/agent-init/validation')
    p.add_argument('--profile',type=Path,default=ROOT/'firmware-rebuild/build/agent-init/profile-fragment.json')
    a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    assert sha(config.SOURCE)=='767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b'
    linked=build(out/'image-link',0x2396000,a.profile,True);moved=build(out/'relocated',0x2700000,a.profile)
    lookup=[ORIGINAL,*[{**ORIGINAL,**{n:int(at,16)for n,at in report['symbols'].items()}}for report in [linked,moved]]]
    guests=[]
    try:
        guests=[OracleGuest(config.SOURCE,out,name)for name in ['factory','image-link-C','relocated-C']]
        for i,(directory,report)in enumerate([('image-link',linked),('relocated',moved)],1):
            guests[i].remote.write(int(report['address'],16),(out/directory/'C-probe.bin').read_bytes())
        report=exercise(guests,lookup,out)
        report.update({'source_sha256':sha(config.SOURCE),'C_source_sha256':sha(source_tree.sources(ROOT/'firmware-rebuild/src').file('ros_init_cpu.c')),
                       'test_source_sha256':sha(Path(__file__)),'profile_sha256':sha(a.profile),'image_link':linked,'relocated':moved})
        (out/'ROS-init-cpu-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        print(json.dumps(report,indent=2))
    finally:
        for g in guests:g.close()
if __name__=='__main__':main()
