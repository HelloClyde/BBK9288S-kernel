"""Prove displaced callers and their C replacements, independently for each link."""
import hashlib
from storage_map import ENTRIES, REGIONS, SEGMENTS, INCOMING, OPCODE_PAIRS, CACHE_CALLS

def require(test, message):
    if not test:raise ValueError('storage placement: '+message)

def validate(spec, original, base, rom, destinations, patches, groups, indices, immediate):
    expected=tuple((int(r['start'],16),r['name'])for r in spec['functions']
                   if any(lo<=int(r['start'],16)<hi for lo,hi,*_ in REGIONS))
    require(len(expected)==33 and expected==ENTRIES,'factory entry coverage')
    require(len(indices)==len(REGIONS)==4,'missing region')
    active=tuple(sorted((int(q['site'],16),int(q['old'],16))for i in indices for q in groups[i]))
    require(len(active)==33 and active==tuple((pc,old)for pc,old,kind,width in INCOMING),'incoming edges')
    incoming={int(p['address'],16):(p['kind'],p['bytes'],int(p['new_target'],16))for p in patches}
    for pc,target,kind,width in INCOMING:
        i=original.decode(pc)
        observed=i.target if i.relative else immediate(i)
        require(observed==target and i.end-pc==width==6,'factory instruction '+hex(pc))
        require(i.relative==(kind=='relative_transfer') and target in dict(ENTRIES),'incoming kind or target')
        require(incoming.get(pc)==(kind,width,destinations[target]),'incorrect replacement '+hex(pc))
    require(not any(lo<=int(q['original_target'],16)<hi for lo,hi,*_ in REGIONS for q in rom),'unexpected ROM slot')
    require(len(CACHE_CALLS)==2,'previous cache edge count')
    for pc,old,name,callee in CACHE_CALLS:
        row,=[f for f in spec['functions']if int(f['start'],16)<=pc<int(f['end'],16)]
        require(row['name']==name and dict(ENTRIES)[old]==callee,'cache source owner')
        i=original.decode(pc)
        require(i.base=='call' and i.relative and i.target==old and i.end-pc==6,'retired cache call')
    for pc,word in OPCODE_PAIRS:
        a=original.decode(pc);b=original.decode(pc+2)
        require((a.word,b.word,a.end,b.end)==(0x2ef4,0x0208,pc+2,pc+4),'overlapping instruction pair')
        require(a.base=='ld.w' and b.base=='pushn' and a.word|(b.word<<16)==word,'opcode pair decode')
    return dict(former_sections=sum(z-a for a,z in SEGMENTS),old_bytes=sum(z-a for a,z,*_ in REGIONS),
                displaced_entries=len(ENTRIES),closures=[hex(pc)for pc,word in OPCODE_PAIRS])

def nand_psr_path(image, found, family, operation):
    name = 'native_fs_Nand%d%sData' % (family, operation)
    reading = operation == 'Read'
    saved = '%r13' if reading else '%r14'
    zero = ('%r3' if family == 0 else '%r0') if reading else '%r12'
    size = ((254, 288) if reading else (330, 342))[family]
    start = found[name]
    end = start + size
    ins = []
    pos = start
    while pos < end:
        op = image.decode(pos)
        ins.append(op)
        pos = op.end
    tail = ['ret', 'jp.d', 'ld.w'] if reading else ['add', 'popn', 'ret']
    require(pos == end and [o.mnemonic for o in ins[-3:]] == tail, 'NAND extent ' + name)
    sites = [i for i, op in enumerate(ins) if '%psr' in op.text]
    require(len(sites) == 4, 'NAND status access count')
    take, mask, first, last = sites
    require(take+1 == mask and all(not ins[i].ext for i in sites) and
            [ins[i].text for i in sites] == ['ld.w '+saved+', %psr', 'ld.w %psr, '+zero,
                                             'ld.w %psr, '+saved, 'ld.w %psr, '+saved],
            'NAND status transfer sequence')
    init = [i for i in range(take) if not ins[i].ext and ins[i].text == 'ld.w '+zero+', 0x0']
    require(len(init) == 1, 'NAND missing cleared status input')
    # Check the compiler's schedule for these four functions. This is
    # a narrow check of the current leaf and callee-save contract.
    # Verify straight-line register provenance even when a sector address
    # or a peripheral constant also has a zero low immediate.
    seed = init[0]
    for i, op in enumerate(ins[:take]):
        if op.relative:
            if op.base == 'call':
                require(reading and op.target == found['native_fs_Nand%dWaitReady' % family]
                        and zero in ('%r0', '%r3'), 'unknown NAND call before mask')
            else:
                require(not (ins[seed].address < op.target <= ins[mask].address),
                        'branch bypasses clear')
        elif op.base in ('call', 'jp'):
            raise ValueError('indirect transfer before NAND mask')
        if i > seed and op.text.split(' ', 1)[-1].split(',')[0] == zero:
            raise ValueError('cleared NAND register overwritten')
    # No calls or register definitions can interfere with the saved PSR
    # between masking and either exit of the DMA polling loop.
    require(ins[first+1].base == 'bclr' or not reading,
            'missing NAND read cleanup')
    for i in range(mask+1,first):
        op = ins[i]
        if op.relative:
            require(not op.delayed and (ins[mask].end <= op.target <= ins[first].address or
                    op.target == ins[last].address), 'unverified branch in NAND DMA')
        require(op.base not in ('call','ret','popn','jp') and
                op.text.split(' ', 1)[-1].split(',')[0] != saved,
                'NAND saved status overwritten')
    require(any(op.relative and op.target == ins[last].address for op in ins[mask+1:first]),
            'missing NAND timeout branch')
    for i, op in enumerate(ins):
        if op.relative and i not in range(mask+1,first):
            require(not ins[take].address < op.target <= ins[first].address and
                    op.target != ins[last].address, 'unexpected NAND DMA entry')
    return dict(symbol=name, bytes=size, zero_pc=hex(ins[seed].address),
                mask=hex(ins[mask].address), restore=[hex(ins[i].address) for i in (first,last)])


def check_link(elf,probe,base,image,found,immediate,report):
    report['nand_psr'] = [nand_psr_path(image, found, family, op)
                          for family in (0, 1) for op in ('Read', 'Program')]
    import low_provider
    data=image.body
    by_old=dict(ENTRIES)
    moved={name for *_,names in REGIONS for name in names}
    require(len(moved)==30,'provider set')
    records=[];total=0
    for lo,hi,count,edges,digest,names in REGIONS:
        cursor=lo
        for name in names:
            pc=found[name]
            require(cursor<=pc<hi and not any(data[cursor-base:pc-base]),'padding or overlap '+name)
            require(pc not in by_old,'new entry aliases a retired provider '+name)
            block=low_provider.code(elf,name,pc,hi)
            require(block==low_provider.code(probe,name,pc,hi)==data[pc-base:pc-base+len(block)],'C bytes '+name)
            cursor=pc+len(block);total+=len(block)
            records.append(dict(name=name,address=hex(pc),bytes=len(block),sha256=hashlib.sha256(block).hexdigest()))
        require(cursor<=hi and not any(data[cursor-base:hi-base]),'trailing bytes')
    for old,name in ENTRIES:
        require(found[name]!=old and (name in moved)==any(a<=found[name]<b for a,b,*_ in REGIONS),'provider '+name)
    for pc,old,kind,width in INCOMING:
        i=image.decode(pc)
        require(i.end==pc+width and i.relative==(kind=='relative_transfer'),'instruction change '+hex(pc))
        actual=i.target if i.relative else immediate(i)
        require(actual==found[by_old[old]],'new target '+hex(pc))
    cache=[]
    for pc,old,name,callee in CACHE_CALLS:
        calls=image.trace(found[name])['calls']
        require(old not in calls,'old cache call still live')
        edge,=calls[found[callee]]
        at=int(edge['address'],16)
        i=image.decode(at)
        require(edge['resolution']=='encoded_relative' and i.base=='call' and i.relative and i.target==found[callee],'replacement cache call')
        require(found[name]<=at<0x207defe,'cache caller location')
        cache.append(dict(old=hex(pc),new=hex(at),source=name,target=callee))
    report.update(cache_calls=cache,entries=records,executable_bytes=total,incoming_calls=23,retired_request_calls=4,constructed_addresses=10)
    require(sum(k=='relative_transfer' for p,t,k,w in INCOMING)==23 and
            sum(k=='code_address_constructor'for p,t,k,w in INCOMING)==10,'incoming totals')

