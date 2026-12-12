"""Oracle for default routing, signed coordinates, ctype and key translation.

Only message handler/callback bodies and the keyboard override result are
fixtures. The translated character tables, ctype, message LP updates and
PostMessage queue effects execute; real native GUI backends are separate.
"""
import collections,hashlib,json,random,struct
BASE=0x2780000;WINDOW=BASE;OTHER=BASE+0x100;MESSAGE=BASE+0x300;RING=BASE+0x500
CALLBACK=0x278fe00;DTQ=0x2293138
HANDLERS={0x202d5c8:5,0x202e5dc:5,0x202e80e:4,0x202f0de:4,0x202e912:4,
    0x202f9aa:4,0x202fb7c:4,0x202fa02:4,0x202fb80:4}

# Trap addresses follow each implementation; event identities remain the
# factory HANDLERS keys passed to routed(), so argument/event comparison stays exact.
HANDLER_NAMES={
    0x202d5c8: 'native_gui_input_transition',
    0x202e5dc: 'native_gui_default_08_0f',
    0x202e80e: 'native_gui_default_10_1f',
    0x202f0de: 'native_gui_default_20_5f',
    0x202e912: 'native_gui_default_60_9f',
    0x202f9aa: 'native_gui_default_a0_cf',
    0x202fb7c: 'native_gui_default_d0_ef',
    0x202fa02: 'native_gui_default_120_13f',
    0x202fb80: 'native_gui_default_140_16f',
}

def word(v):return struct.pack('<I',v&0xffffffff)

def exercise(guests,lookup,out,only=None):
    rng=random.Random(928866);counts=collections.Counter();cases=[]
    def check(name,args,fix=(),label='',override=0,reply=0x12345678):
        if only and name not in only:return
        raw=bytearray(rng.getrandbits(8)for _ in range(0x800))
        for window in [WINDOW,OTHER]:
            struct.pack_into('<I',raw,window-BASE,0x110001)
            struct.pack_into('<I',raw,window-BASE+116,CALLBACK)
        struct.pack_into('<4I',raw,MESSAGE-BASE,WINDOW,0x10,30,0)
        q=struct.pack('<5I3i',0,0,0,0,RING,4,0,0)+b'\0'*128+word(0xffff)
        initial=[(BASE,raw),(DTQ,q)]+list(fix);results=[]
        for index,g in enumerate(guests):
            r=g.remote
            for at,data in initial:r.write(at,data)
            def routed(pc,nargs):
                def invoke(remote,regs):
                    argv=list(regs[6:10])
                    if nargs==5:argv.append(struct.unpack('<I',remote.read(regs[18]+4,4))[0])
                    return reply,{'kind':'handler','address':hex(pc),'args':argv}
                return invoke
            def callback(remote,regs):
                argv=list(regs[6:10]);remote.write(BASE+0x700,word(argv[1]^argv[2]^argv[3]))
                return reply,{'kind':'callback','args':argv}
            def mode(remote,regs):return override,{'kind':'keyboard-override','result':override}
            hooks={CALLBACK:callback,lookup[index].get('native_gui_desktop_proc',0x2036518):callback}
            if name in ['native_gui_DefaultMainWinProc','native_gui_DefaultControlProc']:
                hooks.update({lookup[index].get(HANDLER_NAMES[pc],pc):routed(pc,nargs)for pc,nargs in HANDLERS.items()})
            if name in ['native_gui_internal_KeyToChar','native_gui_TranslateMessage']:
                hooks[lookup[index]['native_gui_internal_KeyboardOverride']]=mode
            value,events=g.run(lookup[index][name],args,handlers=hooks)
            results.append({'return':value,'events':events,'memory':[r.read(BASE,0x800).hex(),r.read(DTQ,164).hex()]})
        if any(v!=results[0]for v in results[1:]):
            (out/'default-key-first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,
                'writes':[(hex(a),bytes(b).hex())for a,b in initial],'results':results},indent=2)+'\n')
            raise AssertionError(name+' '+label+'; see default-key-first-difference.json')
        counts[name]+=1;cases.append({'function':name,'label':label,'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
        if len(cases)%250==0:print(f'Default/key differential cases passed: {len(cases)}',flush=True)
    messages=list(range(0x180))+[0x7fe,0x7ff,0x800,0x7fffffff,0x80000000,0xffffffff]
    coordinates=[0,0x7fff7fff,0x80008000,0xffff0001,0x0001ffff,0xffffffff]
    replies=[0,1,0x7fffffff,0x80000000,0xffffffff]
    for short in ['DefaultMainWinProc','DefaultControlProc']:
        for i,message in enumerate(messages):
            check('native_gui_'+short,[WINDOW,message,0x12345678,coordinates[i%len(coordinates)]],
                label=f'route-{message:x}',reply=replies[i%len(replies)])
        # Both sign halves, all pointer-message boundaries, and desktop HWND.
        for message in [1,7,8,15]:
            for lp in coordinates:
                check('native_gui_'+short,[0,message,0xabcdef01,lp],label=f'coordinates-{message:x}-{lp:x}',reply=0xffffffff)
    check('native_gui_internal_KeyboardOverride',[],label='factory override constant zero')
    for prefix in [0,0x100,0xffffff00]:
        for value in range(256):
            check('native_runtime_isalpha',[prefix|value],label=f'alpha-{prefix:x}-{value:x}')
    for key in range(99):
        for flags in [0,3,0x80,0x100,0x180,0x10,0x20]:
            for state in [0,1]:
                check('native_gui_internal_KeyToChar',[MESSAGE],[(MESSAGE+8,struct.pack('<2I',key,flags))],
                    label=f'key-{key}-{flags:x}-{state}',override=state)
    for key in [0,16,30,58,59,79,98,99,0xffffffff]:
        for flags in [0x80000183,0x7fff0000,0xffffffff]:
            check('native_gui_internal_KeyToChar',[MESSAGE],[(MESSAGE+8,struct.pack('<2I',key,flags))],
                label=f'key-high-{key:x}-{flags:x}',override=0xffffffff)
    for window in [0,WINDOW]:
        for message in [0,0x10,0x11,0x12,0x13,0x14,0xffffffff]:
            for i,key in enumerate([0,1,16,30,58,59,79,98,99,0xffffffff]):
                for state in [0,1]:
                    flags=[0,0x80,0x100,0x180,0x20][i%5]
                    check('native_gui_TranslateMessage',[MESSAGE],[(MESSAGE,struct.pack('<4I',window,message,key,flags))],
                        label=f'translate-{window:x}-{message:x}-{key:x}-{state}',override=state,reply=replies[i%len(replies)])
    return {'per_function':counts,'cases':cases}
