from pathlib import Path
import collections,gzip,hashlib,json,random,struct
from test_c_recovery import ROOT,config,STACK,STOP
ROWS=[('packed2_read_pixel', 33576156, 33576220, 'void'), ('fb2_DrawPixel', 33583472, 33583666, 'void'), ('fb2_ReadPixel', 33583666, 33583686, 'unsigned'), ('gal_SetClipping', 33657356, 33657426, 'int'), ('gal_DisableClipping', 33657426, 33657434, 'void'), ('gal_EnableClipping', 33657434, 33657462, 'void'), ('gal_GetClipping', 33657462, 33657496, 'int'), ('gc_ClipPoint', 33662744, 33662828, 'int'), ('gal_DrawPixel', 33661062, 33661102, 'int'), ('gal_GetPixel', 33661102, 33661148, 'int')]
BASE=0x2740000
SIZE=0x5000
GC=BASE+0x100
OUT=BASE+0x300
FB=BASE+0x1000
SHADOW=BASE+0x3000
FLAG=0x22932ec
SHADOW_PTR=0x226809c
READ_WIDTH=0x23806d4
ORIGINAL={'native_gui_'+name:first for name,first,last,returns in ROWS}
VOID={name for name,first,last,returns in ROWS if returns=='void'}

def word(v):return struct.pack('<I',v&0xffffffff)

def sx16(v):return (v&32767)-(v&32768)

def u32(v):return v&0xffffffff

def trace_real(g,address,args,lookup):
    """Observe real entry PUSH/SUB/loads, then execute every actual body."""
    remote=g.remote;initial=[0x13579bdf^i*0x01010101 for i in range(21)]
    initial[6:10]=list(args[:4])+[0]*(4-len(args[:4]));initial[15]=0
    initial[16]=address;initial[17]=0;initial[18]=STACK
    extra=list(args[4:]);remote.write(STACK,word(STOP)+b''.join(word(v)for v in extra))
    remote.setregs(initial);reverse={v:k for k,v in lookup.items()};observed=[]
    for pc in reverse:assert remote.command(f'Z0,{pc:x},2')=='OK'
    try:
        for step in range(100):
            response=remote.command('c');assert response.startswith(('T05','S05')),response
            after=remote.regs();pc=after[16]
            if pc==STOP:break
            assert pc in reverse,('unexpected PC / original-entry guard',hex(pc))
            observed.append(reverse[pc]);assert remote.command(f'z0,{pc:x},2')=='OK'
            response=remote.command('s');assert response.startswith(('T05','S05')),response
            assert remote.regs()[16]!=pc,('entry instruction did not execute',hex(pc))
            assert remote.command(f'Z0,{pc:x},2')=='OK'
        else:raise AssertionError('real-body trace did not return')
        assert after[:4]==initial[:4]and after[15]==0 and after[18]==STACK+4,'C33 callee-save/SP mismatch'
        return None if address in g.void_entries else after[4],observed
    finally:
        for pc in reverse:assert remote.command(f'z0,{pc:x},2')=='OK'

def exercise(guests,lookup,out):
    rng=random.Random(0x92882);counts=collections.Counter();records=[];chain_records=[]
    def check(short,args,fix=(),label='',trace=False,reset=True):
        name='native_gui_'+short
        arena=bytearray(rng.getrandbits(8)for _ in range(SIZE))
        defaults=[160,48,160,48,1,2,40,1920,3,0,0,0,0,160,48,4,5,FB]
        for i,value in enumerate(defaults):struct.pack_into('<I',arena,GC-BASE+4*i,value)
        initial=[(BASE,arena),(FLAG,word(0)),(SHADOW_PTR,word(SHADOW)),(READ_WIDTH,word(160)),*fix]
        results=[]
        for index,g in enumerate(guests):
            r=g.remote
            if reset:
                for at,raw in initial:r.write(at,raw)
                r.write(GC+108,word(lookup[index]['native_gui_fb2_DrawPixel']))
                r.write(GC+112,word(lookup[index]['native_gui_fb2_ReadPixel']))
            if trace:value,events=trace_real(g,lookup[index][name],[u32(a)for a in args],lookup[index])
            else:value,events=g.run(lookup[index][name],[u32(a)for a in args])
            raw=bytearray(r.read(BASE,SIZE))
            bindings={}
            for offset,symbol in [(108,'native_gui_fb2_DrawPixel'),(112,'native_gui_fb2_ReadPixel')]:
                actual=struct.unpack_from('<I',raw,GC-BASE+offset)[0]
                assert actual==lookup[index][symbol],('callback binding unexpectedly changed',symbol,hex(actual),label)
                bindings[symbol]=hex(actual);struct.pack_into('<I',raw,GC-BASE+offset,ORIGINAL[symbol])
            globals=[r.read(a,4).hex()for a in [FLAG,SHADOW_PTR,READ_WIDTH]]
            results.append({'return':value,'events':events,'arena':raw.hex(),'globals':globals})
        if any(v!=results[0]for v in results[1:]):
            (out/'first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,
                'fix':[(hex(a),bytes(b).hex())for a,b in fix],'results':results},indent=2)+'\n')
            raise AssertionError(name+' '+label+'; see first-difference.json')
        counts[name]+=1;records.append({'function':name,'label':label,'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
        if trace:chain_records.append({'function':name,'label':label,'real_entry_order':results[0]['events']})
        if len(records)%200==0:print('Packed2/GAL strict three-way PASS',len(records),flush=True)
        return results[0]
    edge=[-2147483648,-1,0,1,2,47,48,159,160,2147483647]
    for dimensions in [(160,48),(0,0),(1,1),(-1,-1),(-2147483648,-2147483648),(2147483647,2147483647)]:
        fix=[(GC,word(dimensions[0])+word(dimensions[1]))]
        for rect in [(0,0,159,47),(0,0,-1,-1),(1,1,0,0),(-1,0,0,0),(0,-1,0,0),(0,0,160,48),(-2147483648,0,2147483647,0),(0,0,-2147483648,-2147483648)]:
            check('gal_SetClipping',[GC,*rect],fix,label=f'clip-{dimensions}-{rect}')
        check('gal_EnableClipping',[GC],fix,label=f'enable-{dimensions}',trace=True)
        check('gal_DisableClipping',[GC],fix,label=f'disable-{dimensions}')
    for i in range(100):
        rect=[rng.choice(edge)if i<50 else rng.randrange(-4,165)for _ in range(4)]
        check('gal_SetClipping',[GC,*rect],label=f'clip-random-{i}')
    # Exact output alias cases exercise sequential volatile loads/stores.
    outputs=[OUT,GC+44,GC+48,GC+52,GC+56,GC,GC+24]
    for i in range(32):
        args=[GC,*([outputs[i%len(outputs)]]*4 if i<7 else [rng.choice(outputs)for _ in range(4)])]
        check('gal_GetClipping',args,label=f'clip-output-alias-{i}')
    for clip,bounds in [(0,(0,0,160,48)),(1,(0,0,160,48)),(0x80000000,(-2,-3,2,3)),(1,(5,8,3,2))]:
        fix=[(GC+40,word(clip)+b''.join(word(v)for v in bounds))]
        for x in edge:
            for y in [-1,0,1,47,48,2147483647]:
                check('gc_ClipPoint',[GC,x,y],fix,label=f'point-{clip:x}-{x}-{y}')
    for shadow in [0,1,0xffffffff]:
        for x in [0,1,2,3,4,157,158,159,-1,-2,-3,-4,-5,-6,-7]:
            for color in [0,1,2,3,4,255,0xffffffff]:
                check('fb2_DrawPixel',[GC,x,1,color],[(FLAG,word(shadow))],label=f'raw-write-{shadow:x}-{x}-{color:x}')
    for i in range(150):
        pitch=rng.choice([1,7,40,41,-1]);x=rng.randrange(0,160);y=rng.randrange(0,16)
        check('fb2_DrawPixel',[GC,x,y,rng.getrandbits(32)],[(GC+24,word(pitch)),(FLAG,word(i&1))],label=f'raw-write-random-{i}')
    # A raw driver's secondary write must re-read pitch/buffer after shadow.
    # The low byte of pitch changes from40 to41, then y*41 addresses the FB.
    check('fb2_DrawPixel',[GC,3,0,1],[(FLAG,word(1)),(SHADOW_PTR,word(GC+24))],label='shadow-alias-pitch')
    for x in [0,1,2,3,4,157,159]:
        check('fb2_DrawPixel',[GC,x,1,2],[(FLAG,word(1)),(SHADOW_PTR,word(FB))],label=f'shadow-equals-FB-{x}')
    for i in range(220):
        x=rng.getrandbits(32);y=rng.getrandbits(32);width=rng.choice([0,1,7,160,0xffffffff,0x80000000])
        position=u32(sx16(y)*width+sx16(x));pixels=u32(FB-(position>>2))
        out_at=rng.choice([OUT,FB,FB+1,GC+24,READ_WIDTH])
        check('packed2_read_pixel',[pixels,x,y,out_at],[(READ_WIDTH,word(width))],label=f'raw-read-wrap-alias-{i}')
        if i<80:check('fb2_ReadPixel',[GC,x,y],[(READ_WIDTH,word(width)),(GC+68,word(pixels))],label=f'fb-read-sx16-{i}')
    for clip in [0,1]:
        for x in [-1,0,1,2,3,159,160]:
            for y in [-1,0,1,47,48]:
                fix=[(GC+40,word(clip)+b''.join(word(v)for v in (1,1,159,47)))]
                check('gal_DrawPixel',[GC,x,y,0xfffffffe],fix,label=f'gal-draw-{clip}-{x}-{y}',trace=(x,y)==(2,1))
                check('gal_GetPixel',[GC,x,y,OUT],fix,label=f'gal-read-{clip}-{x}-{y}',trace=(x,y)==(2,1))
    for destination in [OUT,GC,GC+4,GC+24,GC+40,GC+68,FB,SHADOW]:
        check('gal_GetPixel',[GC,2,1,destination],label=f'gal-output-alias-{destination:x}',trace=True)
    # Real state sequence: set inclusive clip, four writes, read independent
    # from DoClip, disable clip and verify a previously excluded point.
    check('gal_SetClipping',[GC,2,1,3,2],label='sequence-set')
    for x,color in [(1,0),(2,1),(3,2),(4,3)]:
        check('gal_DrawPixel',[GC,x,1,color],label=f'sequence-write-{x}',trace=True,reset=False)
    check('gal_GetPixel',[GC,3,1,OUT],label='sequence-read',trace=True,reset=False)
    check('gal_DisableClipping',[GC],label='sequence-disable',reset=False)
    check('gal_DrawPixel',[GC,1,1,3],label='sequence-outside-old-clip',trace=True,reset=False)
    return {'counts':dict(counts),'cases':records,'real_body_chains':chain_records}

