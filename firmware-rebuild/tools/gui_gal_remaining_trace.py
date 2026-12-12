"""Actual body/DMA observer for the remaining packed two-bit transfers."""
import struct
from test_c_recovery import STACK,STOP
from audit_c_stack import own_frame
READ='native_gui_packed2_ReadPackedRow'
HW='native_gui_hw_CopyBytes'
W=lambda n:struct.pack('<I',n&0xffffffff)
U=lambda r,a:int.from_bytes(r.read(a,4),'little')

class TraceRemote:
    def __init__(self,remote,lookup,original,frame,prior,roles):
        self.remote=remote;self.lookup=lookup;self.frame=frame;self.prior=set(prior)
        self.positive={lookup[n]:n for n in roles};self.guards=set(original)-set(self.positive)
        if self.prior.intersection(set(self.positive)|self.guards)-{STOP}:
            raise ValueError('caller breakpoint collides with required transfer observer')
        self.owned=set();self.watch={};self.active=[];self.retired=[];self.dmas=[];self.entries=[];self.normalizations=[]
        try:
            for a in set(self.positive)|self.guards:self.add(a)
        except BaseException:self.close();raise
    def __getattr__(self,n):return getattr(self.remote,n)
    def add(self,a):
        if a not in self.prior and a not in self.owned:
            assert self.remote.command(f'Z0,{a:x},2')=='OK';self.owned.add(a)
    def drop(self,a):
        if a in self.owned:
            assert self.remote.command(f'z0,{a:x},2')=='OK';self.owned.remove(a)
    def watching(self,pc,kind,row):
        if pc in self.prior and pc!=STOP:raise ValueError('return observer collides with caller breakpoint')
        self.watch.setdefault(pc,[]).append((kind,row));self.add(pc)
    def command(self,c):
        if c!='c':return self.remote.command(c)
        for _ in range(20000):
            response=self.remote.command('c');assert response.startswith(('T05','S05')),response
            v=self.remote.regs();pc=v[16]
            if pc in self.guards:raise AssertionError(('old recovered body executed',hex(pc)))
            was_return=pc in self.watch
            for kind,row in self.watch.pop(pc,[]):
                if kind=='DMA':
                    assert U(self.remote,0x4823c)&1==0,'actual synchronous DMA has not completed'
                    actual=self.remote.read(row['destination'],row['count'])
                    assert actual.hex()==row['input'],'actual DMA bytes differ'
                    row['completed']=True
                    if row['owner']is not None:row['owner']['pending']-=1
                else:
                    assert self.active and self.active[-1]is row and row['pending']==0
                    assert v[18]==row['entry_SP']+4,'packed row did not restore caller SP'
                    assert len(row['DMA'])==2 and all(x['completed']for x in row['DMA'])
                    row['retired']=True;self.active.pop();self.retired.append(row)
            if was_return and pc not in self.positive:
                self.drop(pc)
                if pc!=STOP:continue
            if pc not in self.positive:return response
            name=self.positive[pc]
            self.entries.append({'function':name,'PC':hex(pc),'return_PC':hex(U(self.remote,v[18])),'registers':v,'stack_args':self.remote.read(v[18]+4,24).hex(),'first8':self.remote.read(pc,8).hex()})
            if name==READ:
                f=self.frame;first=v[18]-f['machine_own_frame_max_bytes'];last=v[18]-f['saved_register_bytes']
                owner={'id':len(self.retired),'entry_SP':v[18],'frame_first':first,'frame_end':last,'temporary_bytes':64,'temporary':None,'DMA':[],'pending':0,'retired':False}
                self.active.append(owner);self.watching(U(self.remote,v[18]),'row',owner)
            if name==HW:
                source,destination,count,flags=v[6:10];owner=self.active[-1]if self.active else None
                row={'source':source,'destination':destination,'count':count,'flags':flags,'input':self.remote.read(source,count).hex(),'completed':False,'owner':owner,'source_identity':hex(source),'destination_identity':hex(destination)}
                if owner is not None:
                    if not owner['DMA']:
                        assert owner['frame_first']<=destination and destination+64<=owner['frame_end'],'DMA destination is outside actual64B automatic object frame'
                        owner['temporary']=destination;row['destination_identity']='ReadPackedRow.temporary'
                    else:
                        assert len(owner['DMA'])==1 and owner['DMA'][0]['completed']
                        assert source==owner['temporary'] and count<=64,'output DMA must use the same live64B object'
                        row['source_identity']='ReadPackedRow.temporary'
                    owner['DMA'].append(row);owner['pending']+=1
                self.dmas.append(row);self.watching(U(self.remote,v[18]),'DMA',row)
            self.drop(pc);assert self.remote.command('s').startswith(('T05','S05'))
            assert self.remote.regs()[16]!=pc,'actual body entry instruction was not executed';self.add(pc)
        raise AssertionError('unchanged20000 observer-stop budget exhausted')
    def dma_events(self,start):
        out=[]
        for d in self.dmas[start:]:
            assert d['completed']
            if d['owner']is not None:assert d['owner']['retired']
            out.append({k:d[k]for k in ('source_identity','destination_identity','count','flags','input')})
        return out
    def normalize(self,at,raw):
        result=bytearray(raw)
        if self.dmas and at<=0x48234<=at+len(result)-4:
            d=self.dmas[-1];o=d['owner']
            if o is not None and d['source']==o['temporary']:
                assert o['retired']and not o['pending']and d['completed']
                off=0x48234-at;actual=int.from_bytes(result[off:off+4],'little')
                assert actual&0x0fffffff==d['source']+d['count'],'last DMA source is not its actual retired automatic object'
                token=(actual&0xf0000000)|0x0e004000|d['count'];result[off:off+4]=W(token)
                self.normalizations.append({'address':'0x48234','raw':hex(actual),'token':hex(token),'frame_first':hex(o['frame_first']),'frame_end':hex(o['frame_end']),'source':hex(d['source']),'count':d['count'],'object_bytes':64,'retired_after_actual_DMA_completion':True})
        return result
    def serializable(self):
        return {'entries':self.entries,'retired':[dict(o,DMA=[{k:v for k,v in d.items()if k!='owner'}for d in o['DMA']])for o in self.retired],'DMA':[{k:v for k,v in d.items()if k!='owner'}for d in self.dmas],'exact_pointer_identities':self.normalizations}
    def close(self):
        for a in tuple(self.owned):self.drop(a)

class TaskGuest:
    """Same normal GUI task ABI/PSR contract as the frozen Time GUI caller."""
    def __init__(self,raw,remote,void):self.raw=raw;self.process=raw.process;self.remote=remote;self.void_entries=void
    def run(self,address,args):
        r=self.remote;before=[0x13579bdf^i*0x01010101 for i in range(21)]
        before[6:10]=list(args[:4])+[0]*(4-len(args[:4]));before[15]=0;before[16]=address;before[17]=0x10;before[18]=STACK
        r.write(STACK,W(STOP)+b''.join(W(n)for n in args[4:]));r.setregs(before)
        response=r.command('c');assert response.startswith(('T05','S05')),response;after=r.regs()
        assert after[16]==STOP and after[:4]==before[:4]and after[15]==0 and after[18]==STACK+4,'callee-saved registers/SP'
        assert after[17]&~79==before[17]&~79,'normal task PSR changed'
        return None if address in self.void_entries else after[4],[]

def read_frame(memory,entry):
    flow=memory.trace(entry);end=max(i.end for i in flow['instructions'].values());f=own_frame(memory,entry,end)
    first=memory.decode(entry);saved=4*(1+(first.word&15))if first.word&0xfff0==0x0200 and not first.ext else 0
    assert f['machine_own_frame_max_bytes']>=64+saved
    return dict(f,entry=hex(entry),end=hex(end),saved_register_bytes=saved)
