# SPDX-License-Identifier: Apache-2.0
"""Conditional synchronous stack cost of installed NAND operation callbacks.

Requires a correctly installed live physical operation table for the selected
family. Only valid calls are considered. The optional copy-back operation
must be installed if reached. As elsewhere the C ABI, stack-local spills
outside the callee's writable parameters and the integrity of the selected
operation table are preconditions. Dynamic progress callbacks stay open.
"""
from collections import Counter, deque
from pathlib import Path
import argparse
import gzip
import json
import re
import struct
from elftools.elf.elffile import ELFFile

import linked_stack as stack
from native_flow import Image, signed
import typed_fs_physical

require = stack.require
MASK = 0xffffffff
PROCEDURES = ('native_fs_ClearSpareByte2', 'native_fs_FindFreePhysicalBlock',
              'native_fs_device_format', 'native_fs_ReadPhysicalSector',
              'native_fs_MarkRejectedPhysicalBlock', 'native_fs_WritePhysicalRange',
              'native_fs_ScanPhysicalMap', 'native_fs_format')


def immediate(op):
    value = (op.word >> 4) & 63
    for i, e in enumerate(reversed(op.ext)):
        value |= e << (6+13*i)
    return value & MASK


def prefix(op):
    value = 0
    for e in op.ext:
        value = (value << 13) | e
    return value


def transfer(op, env, slots):
    """Keep only constants and values read from known table offsets."""
    w = op.word
    src, dst = (w >> 4) & 15, w & 15
    key = w & 0xfc00
    high = w & 0xff00
    def put(k,v):
        if v is None:
            env.pop(k,None)
        else:
            env[k] = v
    if op.relative or op.base in ('ret','cmp','nop','call'):
        return
    if op.base in ('pushn','popn') or op.text.startswith(('add %sp,','sub %sp,')):
        env.clear()
        return
    if key == 0x6c00:
        put(dst, signed(immediate(op),min(32,6+13*len(op.ext))) & MASK)
    elif high == 0x2e00 and not op.ext:
        put(dst,env.get(src))
    elif high in (0x2200,0x2600) and op.ext:
        a = env.get(src)
        b = prefix(op)
        put(dst, ((a+b if high==0x2200 else a-b) & MASK) if isinstance(a,int) else None)
    elif key in (0x6000,0x6400,0x7000,0x7400):
        a = env.get(dst)
        b = immediate(op)
        if op.ext:
            b = signed(b,min(32,6+13*len(op.ext))) & MASK
        if isinstance(a,int):
            put(dst,{0x6000:a+b, 0x6400:a-b, 0x7000:a&b, 0x7400:a|b}[key] & MASK)
        else:
            put(dst,None)
    elif key in (0x5000,0x5c00,0x5400):
        # Only paired, aligned word spills preserve a constant or pointer.
        # Keep the encoded word offset in bytes and distinguish it from R0..15.
        offset = (prefix(op)<<6) | ((w>>4)&63)
        if key != 0x5400 and not op.ext:
            offset *= 4
        slot = ('sp',offset & ~3)
        if key == 0x5400:
            put(slot,None)
        else:
            require(offset%4==0,'unaligned word spill')
            if key == 0x5c00:
                put(slot,env.get(dst))
            else:
                put(dst,env.get(slot))
    elif high == 0x3000:
        addr = env.get(src)
        if isinstance(addr,int):
            addr = (addr + prefix(op)) & MASK
        put(dst,('slot',addr) if addr in slots else None)
    elif op.text.startswith(('ld.b [','ld.h [','ld.w [')):
        if ']+' in op.text:
            put(src,None)
    elif op.base in ('ld.b','ld.h','ld.w','ld.ub','ld.uh','add','sub','or','and','srl','sll','mlt.w'):
        put(dst,None)
        if ']+' in op.text:
            put(src,None)
    else:
        raise ValueError(('unhandled FS opcode',hex(op.address),op.text))


def recover(mem, start, end, slots, expected):
    """Forward must analysis. Joins lose facts, never guess an address."""
    entry = {start:{}}
    pending = deque([start])
    delay, terminal = set(), {}
    def merge(pc, state):
        require(start<=pc<end and pc not in delay,('jump escapes FS procedure',hex(pc)))
        if pc not in entry:
            entry[pc] = dict(state)
        else:
            old = entry[pc]
            same = {k:v for k,v in old.items() if state.get(k)==v}
            if same==old:
                return
            entry[pc] = same
        pending.append(pc)
    while pending:
        pc = pending.popleft()
        env = dict(entry[pc])
        op = mem.decode(pc)
        if op.base=='call' and not op.relative:
            require(re.fullmatch(r'call(?:\.d)? %r[0-9]+',op.text),op.text)
            terminal[pc]=env.get(op.word&15)
        transfer(op,env,slots)
        after = op.end
        if op.delayed:
            require(after not in entry,'branch into delay slot')
            delay.add(after)
            d = mem.decode(after)
            require(not d.delayed and not d.relative and d.base not in ('ret','jp','call'),'nested branch')
            transfer(d,env,slots)
            after=d.end
        if op.base=='ret':
            continue
        if op.base=='call':
            for reg in range(4,15):
                env.pop(reg,None)
        elif op.relative:
            merge(op.target,env)
            if op.base=='jp':
                continue
        merge(after,env)
    require(set(terminal)==set(expected), 'indirect site disagreement')
    return {pc:t[1] if isinstance(t,tuple) and t[0]=='slot' else None for pc,t in terminal.items()}

def table(elf, body, spec, functions):
    require(typed_fs_physical.physical_profile(spec), 'missing NAND profile')
    with elf.open('rb') as stream:
        image=ELFFile(stream)
        names=image.get_section_by_name('.symtab')
        records=names.get_symbol_by_name('native_fs_nand_operation_families')
        require(records and len(records)==1 and records[0]['st_size']==80,'NAND operation array')
        row=records[0]
        ptr=row['st_value']
        section=image.get_section(row['st_shndx'])
        offset=ptr-section['sh_addr']
        data=section.data()[offset:offset+80]
        require(ptr>=stack.BASE and data==body[ptr-stack.BASE:ptr-stack.BASE+80] and len(data)==80,
                'NAND operation table disagrees with image')
    providers={r['name']:int(a,16) for a,r in functions.items()}
    binding={}
    for i,(target,slot) in enumerate(zip(struct.unpack('<20I',data),spec['RAM_fs_physical_operation_slots'])):
        require(target==providers[slot['provider']] and slot['family']==i//10,'wrong provider order')
        addr=int(slot['address'],16)
        require(addr==0x2308b90+4*(i%10),'NAND slot layout')
        state=binding.setdefault(addr,dict(field=slot['field'],providers=[]))
        require(state['field']==slot['field'],'family mismatch')
        state['providers'].append(target)
    require(len(binding)==10 and all(len(v['providers'])==2 for v in binding.values()),'NAND families')
    return ptr,binding


def conditional(base, resolved, slots, choice):
    graph={}
    for a,row in base.items():
        addr=int(a,16)
        edges=[(int(v['at'],16),int(v['target'],16),v['live'],v['kind']) for v in row['calls']]
        left=[]
        for issue in row['blockers']:
            site=int(issue['at'],16)
            location=resolved.get(site)
            if location is None:
                left.append(issue)
                continue
            require(issue['reason']=='indirect call','non-callback resolved')
            for family in choice:
                edges.append((site,slots[location]['providers'][family],issue['live'],'physical operation'))
        graph[addr]=dict(local=row['own_or_ros'],calls=edges,stops=left)
    bounds=stack.solve(graph)
    for a,row in base.items():
        if row['peak'] is not None:
            require(bounds[int(a,16)][0]==row['peak'],'unrelated bound changed')
    names = [base[hex(addr)]['name'] for addr in bounds if base[hex(addr)]['peak'] is None]
    require(len(set(names)) == len(names),'ambiguous function name in additional bounds')
    return {base[hex(addr)]['name']:dict(peak=depth,via=[hex(a)for a in via] if via else None)
            for addr,(depth,via) in bounds.items() if base[hex(addr)]['peak'] is None}


def format_routes(elf, body, functions, consumers, ops):
    """Distinguish two statically bound format paths from external SDK callers.

    Counts live bytes down to callback entry only. Neither the callback's
    own frame nor its descendants are included. The file system does not
    constrain a third-party callback to either of these two functions.
    """
    fmt, device = 'native_fs_format', 'native_fs_device_format'
    callers = {'native_gui_task': 'native_gui_boot_FormatProgress',
               'native_format_WindowProc': 'native_format_Progress'}
    selected = {fmt, device, *callers, *callers.values()}
    index = {row['name']: (int(a, 16), row) for a, row in functions.items()
             if row['name'] in selected}
    require(index.keys() == selected, 'missing format routes')
    def addr(name):
        return index[name][0]
    def op(name, offset):
        start, row = index[name]
        return Image(body, stack.BASE, start, start+row['bytes'], ops).decode(start+offset)
    def direct(source, target):
        edge, = [e for e in index[source][1]['calls'] if int(e['target'],16) == addr(target)]
        pos = int(edge['at'],16)
        call = op(source, pos-addr(source))
        require(call.base == 'call' and call.relative and not call.delayed and
                call.target == addr(target) and call.end == pos+6, 'format direct call')
        return pos, edge['live']
    def check(name, offset, words):
        for expected in words:
            ins = op(name,offset)
            require((ins.word,ins.ext) == (expected if isinstance(expected,tuple) else (expected,())),
                    ('progress ABI instruction',name,offset))
            offset = ins.end-addr(name)
    # R7 is the second argument. The special word 1 discards it. Otherwise
    # keep it in R1, pass it in R6, then preserve R1 at [SP+4] on success.
    check(fmt,4,[0x2e62,0x6c01,0x6c1a,0x2aa2,0x1802,0x2e71,0x2e16])
    inner_at, inner_live = direct(fmt,device)
    require(inner_at == addr(fmt)+18, 'device dispatch position')
    check(fmt,34,[0x5c11])
    check(fmt,0x2c6,[0x5010,0x6800,0x1804,(0x6e46,(1,)),0x600])
    # The 544-byte device frame begins at SP+8. Store R6 in callback at
    # offset 528. Both extended argument fetches use byte offset 536.
    check(device,10,[0xa410,0x6080,0x6c01,(0x3c06,(528,))])
    check(device,0x136,[0x6016,(0x5e06,(8,)),(0x5180,(8,)),0x600])
    check(device,0x152,[(0x5181,(8,)),0x2e40,0x6801,0x1804,(0x6e36,(1,)),0x601])
    offsets = {fmt:[0x2d0],device:[0x140,0x160]}
    calls = {}
    for name, expected in offsets.items():
        actual = {int(pc,16) for pc,field in consumers[name].items() if field is None}
        require(actual == {addr(name)+i for i in expected}, 'format callback positions')
        for issue in index[name][1]['blockers']:
            site = int(issue['at'],16)
            if site in actual:
                require(issue['reason']=='indirect call', 'progress site')
                calls[issue['at']] = issue['live'] + (inner_live if name == device else 0)
    require(len(calls)==3, 'format callback frame count')
    # Verify both original register loads, direct callers and slot 23
    # against the final ELF, including every C33 split relocation.
    slot = 0x2000308
    require(struct.unpack_from('<I',body,slot-stack.BASE)[0] == addr(fmt), 'SDK FS slot 23')
    expected = [('.native_api_fs',slot,2,fmt,0)]
    def triple(origin,pc,kind,name):
        expected.extend(('.c_'+origin,pc+2*i,kind+i,name,0) for i in range(3))
    triple(fmt,inner_at,7,device)
    routes={}
    for caller,handler in callers.items():
        at,live = direct(caller,fmt)
        local = at-addr(caller)
        load = op(caller,local-12)
        label = op(caller,local-6)
        require(load.word & 0xfc0f == 0x6c07 and load.end==at-6 and
                immediate(load)==addr(handler) and label.word & 0xfc0f == 0x6c06 and
                label.end==at and immediate(label)>1, 'format argument registers')
        triple(caller,at-12,3,handler)
        triple(caller,at,7,fmt)
        routes[caller]=dict(call=hex(at),handler=handler,target=hex(addr(handler)),
                            label=hex(immediate(label)),live_to_callback={site:live+n for site,n in calls.items()})
    with elf.open('rb') as f:
        image=ELFFile(f)
        symbols=image.get_section_by_name('.symtab')
        required={fmt,device,*callers.values()}
        ids={}
        for name in required:
            records=symbols.get_symbol_by_name(name)
            require(records and len(records)==1 and records[0]['st_value']==addr(name),
                    'ambiguous format symbol')
        # Match indices instead of searching thousands of names per record.
        raw=symbols.data()
        values={addr(n) for n in required}
        for i,(_,value,_,_,_,_) in enumerate(struct.iter_unpack('<IIIBBH',raw)):
            if value in values:
                symbol=symbols.get_symbol(i)
                if symbol.name in required:
                    ids[i]=symbol.name
        actual=[]
        for section in image.iter_sections():
            if section['sh_type']!='SHT_RELA':
                continue
            for at,info,addend in struct.iter_unpack('<IIi',section.data()):
                if info>>8 in ids:
                    name=ids[info>>8]
                    actual.append((image.get_section(section['sh_info']).name,at,info&255,name,addend))
        require(sorted(actual)==sorted(expected),'format relocation set')
    return dict(routes=routes,device_call=hex(inner_at),external_slot=hex(slot),
                application_callback='int (*)(int)',external_targets_open=True,
                includes_callback_body=False,relocations=len(expected))


def analyze(elf,kernel,profile,opcodes):
    original=stack.analyze(elf,kernel,profile,opcodes)
    spec=json.loads(profile.read_bytes())
    body=kernel.read_bytes()[64:]
    ops=json.loads(gzip.decompress(opcodes.read_bytes()))['entries']
    functions=original['functions']
    table_at,slots=table(elf,body,spec,functions)
    resolved={}
    consumers={}
    for a,row in functions.items():
        name=row['name']
        if name not in PROCEDURES:
            continue
        start=int(a,16)
        end=start+row['bytes']
        memory=Image(body,stack.BASE,start,end,ops)
        require(row['code']==stack.ros.sha(body[start-stack.BASE:end-stack.BASE]),'FS code identity')
        calls={int(i['at'],16) for i in row['blockers'] if i['reason']=='indirect call'}
        sites=recover(memory,start,end,slots,calls)
        require(not set(resolved).intersection(sites),'overlapping callback sites')
        resolved.update(sites)
        consumers[name]={hex(pc):slots[at]['field'] if at is not None else None
                         for pc,at in sorted(sites.items())}
    require(set(consumers)==set(PROCEDURES),'incomplete FS consumer set')
    counts=Counter(slots[a]['field'] if a is not None else 'unknown' for a in resolved.values())
    expected=dict(read_spare=12,program_spare=26,read_data=8,program_data=8,copy_back=4,
                  erase_block=4,check_blank=4,check_bad=1,unknown=3)
    require(counts==expected,('NAND callback coverage changed',counts))
    require({name:tuple(fields.values()).count(None) for name,fields in consumers.items() if None in fields.values()}
            =={'native_fs_device_format':2,'native_fs_format':1},'unexpected unresolved sites')
    writes=Counter(consumers['native_fs_WritePhysicalRange'].values())
    require(writes==dict(program_spare=20,program_data=8,read_spare=7,read_data=6,
                         copy_back=4,erase_block=1,check_blank=1),'physical write dispatch changed')
    plans={mode:conditional(functions,resolved,slots,choice) for mode,choice in
           [('family0',[0]),('family1',[1]),('either',[0,1])]}
    for name in ('native_fs_format','native_fs_device_format'):
        require(all(name not in report for report in plans.values()),'progress callback must remain open')
    return dict(result='SCOPED_NAND_STACK',kernel=original['kernel'],ELF=original['ELF'],
                source_profile=original['source_profile'],instructions=original['instructions'],
                tools={**original['tools'],**{p.name:stack.ros.digest(p) for p in
                       (Path(__file__),Path(typed_fs_physical.__file__))}},
                operations=hex(table_at),call_sites=consumers,counts=dict(counts),additional_bounds=plans,
                format_dispatch=format_routes(elf,body,functions,consumers,ops),
                scope=__doc__,whole_system_stack_bound_proven=False,hardware=False)


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    for field in ('elf','kernel','opcodes','out'):
        args.add_argument('--'+field,type=Path,required=True)
    opt=args.parse_args()
    result=analyze(opt.elf,opt.kernel,Path(__file__).resolve().parents[1]/'profiles/system-c-recovery-9288s.json',opt.opcodes)
    with opt.out.open('x',encoding='utf8') as f:
        json.dump(result,f,indent=2,sort_keys=True)
    print(result['counts'],len(result['additional_bounds']['either']))
