"""Conservative C33 procedure/block recovery, with explicit unresolved edges.

Only straight-line constant loads resolve indirect calls. State is discarded
at control-flow joins. Switch recovery requires the complete bounded idiom.
"""
from dataclasses import dataclass
import struct,re

def signed(value,bits):return (value^(1<<(bits-1)))-(1<<(bits-1))

def displacement(word,ext):
    if len(ext)==2:return signed(((ext[0]>>3)<<22)|(ext[1]<<9)|((word&255)<<1),32)
    if ext:return signed((ext[0]<<9)|((word&255)<<1),22)
    return signed(word&255,8)*2

def encoded_branch(word,ext,pc,target):
    delta=target-pc
    if delta&1:raise ValueError('odd branch target')
    n=len(ext);bounds={0:(-256,254),1:(-(1<<21),(1<<21)-2),2:(-(1<<31),(1<<31)-2)}
    if not bounds[n][0]<=delta<=bounds[n][1]:raise ValueError('native branch width overflow')
    prefix=[]
    if n==2:prefix=[0xc000|((((delta&0xffffffff)>>22)<<3)&8191)|(ext[0]&7)]
    if n:prefix+=[0xc000|((delta>>9)&8191)]
    return prefix+[(word&0xff00)|((delta>>1)&255)]

@dataclass(frozen=True)
class Instruction:
    address:int
    pc:int
    end:int
    word:int
    ext:tuple
    text:str

    @property
    def mnemonic(self):return self.text.split()[0]
    @property
    def delayed(self):return self.mnemonic.endswith('.d')
    @property
    def base(self):return self.mnemonic.removesuffix('.d')
    @property
    def relative(self):return 0x0800<=self.word<=0x1fff
    @property
    def target(self):return self.pc+displacement(self.word,self.ext)

class Image:
    def __init__(self,body,base,start,end,opcodes):
        self.body,self.base,self.start,self.end,self.opcodes=body,base,start,end,opcodes
        self.cache={};self.code_end=end
    def inside(self,address):return self.start<=address<self.code_end and not address&1
    def read32(self,address):
        if address&3 or not self.base<=address<=self.base+len(self.body)-4:return None
        return struct.unpack_from('<I',self.body,address-self.base)[0]
    def previous(self,end):
        candidates=[]
        for size in (6,4,2):
            try:ins=self.decode(end-size)
            except ValueError:continue
            if ins.end==end:candidates.append(ins)
        return candidates[0]if candidates else None
    def switch_table(self,jump):
        """Recognize the guarded GNU33 absolute-pointer switch idiom only."""
        at=jump.address;r=jump.word&15
        try:
            load=self.decode(at-2);add=self.decode(at-4);base=self.decode(at-10)
            shift=self.decode(at-12);guard=self.previous(shift.address)
            compare=self.previous(guard.address)if guard else None
        except ValueError:return None
        if load.word!=0x3000+(r<<4)+r or load.ext:return None
        if len(base.ext)!=2 or base.word&0xfff0!=0x22f0 or base.end!=add.address:return None
        b=base.word&15
        if add.word!=0x2200+(b<<4)+r or add.ext:return None
        if shift.word!=0x8c20+r or shift.ext:return None
        if not guard or guard.base!='jrugt'or not guard.delayed:return None
        if not compare or compare.word&0xfc00!=0x6800 or compare.word&15!=r:return None
        maximum=(compare.word>>4)&63
        for i,e in enumerate(reversed(compare.ext)):maximum|=e<<(6+13*i)
        maximum=signed(maximum,min(32,6+13*len(compare.ext)))
        if not 0<=maximum<4096:return None
        address=(base.ext[0]<<13)|base.ext[1];targets=[]
        for index in range(maximum+1):
            target=self.read32(address+index*4)
            if target is None or not self.inside(target):return None
            targets.append(target)
        return {'jump':at,'address':address,'count':len(targets),'targets':targets,
                'guard':guard.address,'compare':compare.address,'proof':'bounded jrugt.d + index<<2 + absolute pointer table'}
    def decode(self,address):
        if address in self.cache:return self.cache[address]
        first=address;ext=[]
        while True:
            if not self.start<=address<self.end or address&1:raise ValueError('instruction outside candidate window')
            word=struct.unpack_from('<H',self.body,address-self.base)[0]
            if word&0xe000!=0xc000:break
            ext.append(word&8191);address+=2
            if len(ext)>2:raise ValueError('more than two EXT words; possible data')
        result=Instruction(first,address,address+2,word,tuple(ext),self.opcodes[word]['disassembly'])
        self.cache[first]=result;return result

    def constant_step(self,ins,registers):
        """Small, deliberately partial constant evaluator; returns memory refs."""
        w,ext=ins.word,ins.ext;dst=w&15;src=(w>>4)&15;refs=[]
        offset=0
        if ext:
            offset=ext[0]if len(ext)==1 else(ext[0]<<13)|ext[1]
            # The native 13-bit-form address constructor concatenates EXT
            # fields unsigned (verified by single-stepping the settings
            # callback load at 0205FAA4 -> R4=0205F73A). Branches are signed
            # separately; applying signed-26 here invents FE...... pointers.
        if ins.text.startswith('ld.w ['):
            if w&0xff00==0x3c00:
                address=registers.get(src)
                if address is not None:refs.append((address+offset)&0xffffffff)
            # Stores do not overwrite their source. Do not track an updated
            # post-increment base as if it still pointed to the old location.
            if ']+'in ins.text:registers[src]=None
        elif w&0xfc00==0x6c00:
            value=(w>>4)&63
            for i,e in enumerate(reversed(ext)):value|=e<<(6+13*i)
            registers[dst]=signed(value,min(32,6+13*len(ext)))&0xffffffff
        elif w&0xff00==0x2e00 and not ext:
            registers[dst]=registers.get(src)
        elif w&0xff00==0x3000:
            address=registers.get(src)
            if address is not None:
                address=(address+offset)&0xffffffff;refs.append(address)
                registers[dst]=self.read32(address)
            else:registers[dst]=None
        elif w&0xff00==0x2200 and ext and src==15 and registers.get(15)==0:
            registers[dst]=offset&0xffffffff
        elif ins.base in ('pushn','nop','cmp','btst')or ins.relative:
            pass
        elif ins.base=='popn':
            for i in range(dst+1):registers[i]=None
        elif w&0xff00 in (0x3400,0x3800,0x3c00):
            address=registers.get(src)
            if address is not None:refs.append((address+offset)&0xffffffff)
        else:
            # Losing information is preferable to inventing a static target.
            registers[dst]=None
        return refs

    def trace(self,entry,limit=20000):
        pending=[entry];seen={};calls={};branches=[];unresolved=[];memory=set();tails=[];tables=[];callbacks={}
        def note_callback(ins,registers):
            match=re.fullmatch(r'ld.w \[.+\]\+?, %r(\d+)',ins.text)
            value=registers.get(int(match[1]))if match else None
            if value is not None and self.inside(value):
                callbacks.setdefault(value,[]).append({'address':hex(ins.address),'evidence':'constant code address stored to memory/stack; candidate callback'})
        while pending:
            address=pending.pop();registers={15:0}
            while address not in seen:
                if not self.inside(address):
                    tails.append({'address':hex(address),'kind':'fallthrough_outside_code'});break
                if len(seen)>=limit:
                    unresolved.append({'address':hex(address),'kind':'procedure_budget'});pending=[];break
                try:ins=self.decode(address)
                except ValueError as e:
                    unresolved.append({'address':hex(address),'kind':'decode','reason':str(e)});break
                seen[address]=ins
                if ins.mnemonic.startswith('.'):
                    unresolved.append({'address':hex(address),'kind':'unknown_word'});break
                base=ins.base;target=None;kind=None
                if ins.relative:
                    target=ins.target;kind='call'if base=='call'else'jump'if base=='jp'else'condition'
                    branches.append({'address':ins.address,'pc':ins.pc,'target':target,'kind':kind,'delayed':ins.delayed,'width':ins.end-ins.address})
                elif base in ('call','jp'):
                    register=ins.word&15;target=registers.get(register)
                    kind='call'if base=='call'else'jump'
                    if target is None:
                        table=self.switch_table(ins)if kind=='jump'else None
                        if table:
                            tables.append(table);pending.extend(table['targets'])
                        else:unresolved.append({'address':hex(address),'kind':'indirect_'+kind,'register':register})
                    elif not self.inside(target):
                        unresolved.append({'address':hex(address),'kind':'indirect_external_'+kind,'target':hex(target)})
                note_callback(ins,registers);memory.update(self.constant_step(ins,registers));following=ins.end
                if ins.delayed:
                    try:slot=self.decode(following)
                    except ValueError as e:
                        unresolved.append({'address':hex(following),'kind':'delay_decode','reason':str(e)});break
                    seen[slot.address]=slot;note_callback(slot,registers);memory.update(self.constant_step(slot,registers));following=slot.end
                    if slot.relative or slot.base in ('jp','call','ret','reti'):
                        unresolved.append({'address':hex(slot.address),'kind':'control_transfer_in_delay_slot'});break
                if kind=='call':
                    if target is not None:
                        calls.setdefault(target,[]).append({'address':hex(ins.address),
                            'resolution':'encoded_relative'if ins.relative else'local_readonly_constant'})
                    registers={15:0};address=following;continue
                if kind in ('condition','jump'):
                    if target is not None:
                        if self.inside(target):pending.append(target)
                        else:tails.append({'address':hex(ins.address),'target':hex(target),'kind':kind})
                    if kind=='condition':pending.append(following)
                    break
                if base in ('ret','reti','rets'):break
                address=following
        return {'entry':entry,'instructions':seen,'calls':calls,'branches':branches,
                'unresolved':unresolved,'memory':sorted(memory),'external_transfers':tails,'switch_tables':tables,'callback_candidates':callbacks}

def recover(image,spec):
    roots={};names={};owners={}
    for module,description in spec['modules'].items():
        for name,text in description['roots'].items():
            address=int(text,16);names.setdefault(address,[]).append(name)
            owners.setdefault(address,set()).add(module);roots.setdefault(module,set()).add(address)
    procedures={};module_procedures={}
    for module,entries in roots.items():
        pending=sorted(entries,reverse=True);done=set()
        while pending:
            address=pending.pop()
            if address in done or not image.inside(address):continue
            done.add(address)
            if address not in procedures:procedures[address]=image.trace(address)
            data_ranges=[(t['address'],t['address']+t['count']*4)for p in procedures.values()for t in p['switch_tables']]
            for target in sorted(set(procedures[address]['calls'])|set(procedures[address]['callback_candidates']),reverse=True):
                if any(first<=target<last for first,last in data_ranges):continue
                # Exported entries of another subsystem are explicit dependencies.
                if target in owners and module not in owners[target]:continue
                if image.inside(target):pending.append(target)
        module_procedures[module]=done
    membership={}
    for module,entries in module_procedures.items():
        for entry in entries:
            for address in procedures[entry]['instructions']:
                membership.setdefault(address,set()).add(module)
    return {'procedures':procedures,'module_procedures':module_procedures,
            'membership':membership,'names':names,'root_owners':owners}
