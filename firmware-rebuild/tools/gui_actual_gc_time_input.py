"""Independent Time component with genuine GAL/GC allocation and retirement.

Only typed input fields are written. Entry/return observation never replaces a
body, return value, register or program counter. Ordinary component suites keep
their original custom allocator boundary and are not changed by this module.
"""
from contextlib import contextmanager
from pathlib import Path
import collections, hashlib, json, struct

W=lambda x:struct.pack('<I',x&0xffffffff)
U=lambda r,a:int.from_bytes(r.read(a,4),'little')
ALLOC='native_gui_gal_AllocateGC';CLONE='native_gui_gc_AllocateMemGC'
MAP='native_gui_gc_MapMemGC';FREE='native_gui_gal_FreeGC'
FREEGC='native_gui_gc_FreeMemGC';HEAPFREE='native_runtime_free'
FIELDS=((48,'native_gui_gal_AllocateGC'),(52,'native_gui_gal_FreeGC'))
METHODS=((88,CLONE),(92,MAP),(96,FREEGC))
COUNTS={ALLOC:5,CLONE:1,MAP:8,FREE:1,FREEGC:1,HEAPFREE:1}
TRACE=('native_gui_MoveWindow','native_gui_BitBlt','native_gui_gal_CopyBox',
       'native_gui_gal_CrossBlit','native_gui_fb2_Blit','native_gui_fb2_CopyBox')

class GCRemote:
    def __init__(self,remote,lookup,original,F):
        self.remote=remote;self.lookup=lookup;self.original=original;self.F=F
        self.owned=set();self.external=set();self.watches={};self.calls=[]
        self.owners=[];self.identities=[];self.entries=[];self.input_fields=[]
        from gui_actual_frame_input import ENTRIES
        names=tuple(COUNTS)+TRACE+tuple(row[0]for row in ENTRIES.values())
        self.positive={lookup[n]:n for n in names}
        try:
            for at in self.positive:self.add(at)
        except BaseException:self.close(False);raise
    def __getattr__(self,name):return getattr(self.remote,name)
    def add(self,at):
        if at not in self.external and at not in self.owned:
            assert self.remote.command(f'Z0,{at:x},2')=='OK';self.owned.add(at)
    def unown(self,at):
        if at in self.owned:
            if at not in self.external:assert self.remote.command(f'z0,{at:x},2')=='OK'
            self.owned.remove(at)
    def input(self,g):
        assert not self.watches and all(o['complete']for o in self.owners)
        F=self.F;r=self.remote
        # The former custom allocator ignores flags and its component input
        # leaves flags=0. A stock physical GC_Open produces flags=5 for2bpp.
        # This explicit new input is required for AllocateMemGC ownership.
        assert U(r,F.GC+64)==0,'old custom-GAL input domain changed'
        r.write(F.GC+64,W(5));self.source_flags_input={'address':hex(F.GC+64),'before':0,'actual':5,'source':'native_gui_gc_Open standard2bpp flags'}
        fields=[(F.GAL+off,name)for off,name in FIELDS]+[(F.GC+off,name)for off,name in METHODS]
        for at,name in fields:
            assert name in self.lookup and name in self.original
            r.write(at,W(self.lookup[name]))
            assert U(r,at)==self.lookup[name]
        self.input_fields=fields
        g.actual_font_fields+=fields;g.pixel_fields+=fields
    def entry(self,name,v):
        r=self.remote;n=COUNTS.get(name,4)
        args=list(v[6:6+min(n,4)])+[U(r,v[18]+4+4*j)for j in range(max(n-4,0))]
        event={'function':name,'PC':hex(v[16]),'SP':hex(v[18]),'args':args,'return_PC':hex(U(r,v[18]))}
        self.entries.append(event)
        if name not in COUNTS:return
        call=dict(event,entry_SP=v[18],return_PC_value=U(r,v[18]));self.calls.append(call)
        if name==CLONE:
            assert args[0]==self.F.GC,'natural Time clone must originate in the declared physical GC input'
            call['source_bytes']=r.read(args[0],168).hex()
            call['source_methods']=[(at-self.F.GC,provider)for at,provider in self.g.actual_font_fields if self.F.GC<=at<self.F.GC+168]
            assert len({off for off,_ in call['source_methods']})==len(call['source_methods'])
            for off,provider in call['source_methods']:assert U(r,args[0]+off)==self.lookup[provider]
        elif name in (FREE,FREEGC):
            owner=next((o for o in reversed(self.owners)if o['GC']==args[0]and not o['complete']),None)
            assert owner is not None,('free is outside an observed clone',name,args)
            call['owner']=owner['id']
            for off,provider in owner['methods']:assert U(r,owner['GC']+off)==self.lookup[provider]
            if name==FREE:
                assert owner['allocated']and not owner['free_entered']
                assert U(r,owner['GC']+64)&32
                assert U(r,owner['GC']+68)==owner['pixels']
                owner['free_entered']=True
                owner['before_free_record']=r.read(owner['GC'],168).hex()
                owner['pixels_sha256_before_free']=hashlib.sha256(r.read(owner['pixels'],owner['size'])).hexdigest()
        elif name==HEAPFREE:
            matches=[o for o in self.owners if not o['complete']and args[0]in(o['GC'],o.get('pixels'))]
            if matches:
                assert len(matches)==1
                owner=matches[0];assert owner['free_entered'],'owned GC storage released before real FreeGC entry'
                call['owner']=owner['id'];call['storage']=args[0]
        self.watches.setdefault(call['return_PC_value'],[]).append(call);self.add(call['return_PC_value'])
    def returned(self,pc,v):
        rows=self.watches.get(pc,[]);matching=[c for c in rows if v[18]==c['entry_SP']+4]
        if not matching:return False
        assert len(matching)==1,('ambiguous actual return',hex(pc),v[18])
        call=matching[0];rows.remove(call)
        if not rows:self.watches.pop(pc)
        call['returned']=True;call['result']=None if call['function']in(FREE,FREEGC,HEAPFREE)else v[4]
        r=self.remote;name=call['function'];args=call['args']
        if name==CLONE:
            assert v[4], 'this confirmation-chain case requires an actual successful clone'
            expected=bytearray.fromhex(call['source_bytes'])
            struct.pack_into('<I',expected,64,(struct.unpack_from('<I',expected,64)[0]|2)&~1)
            struct.pack_into('<I',expected,68,0)
            assert r.read(v[4],168)==expected,'stock AllocateMemGC did not copy the exact record and ownership fields'
            owner={'id':len(self.owners),'GC':v[4],'methods':call['source_methods'],'clone_record':bytes(expected).hex(),
                   'allocated':False,'free_entered':False,'retired':False,'complete':False,'released_storage':[]}
            self.owners.append(owner)
        elif name==MAP:
            assert v[4]==1
            owner=next(o for o in self.owners if o['GC']==args[0]and not o['complete'])
            assert r.read(args[0],32)==struct.pack('<8I',args[1],args[2],args[1],args[2],args[3],args[4],args[5],args[6])
            assert U(r,args[0]+68)==args[7]
            owner['mapped_args']=args
        elif name==ALLOC:
            assert v[4]==0,'natural Time chain must allocate successfully'
            target=U(r,args[4]);owner=next(o for o in self.owners if o['GC']==target and not o['complete'])
            assert not owner['allocated'] and 'mapped_args'in owner
            size=U(r,target+28);pixels=U(r,target+68)
            assert U(r,target)==args[1]and U(r,target+4)==args[2]
            assert r.read(pixels,size)==b'\xff'*size,'stock AllocateGC did not initialize complete owned pixels'
            owner.update(allocated=True,pixels=pixels,size=size,pitch=U(r,target+24),output=args[4])
        elif name==HEAPFREE and 'owner'in call:
            owner=self.owners[call['owner']]
            assert call['storage']not in owner['released_storage'],'same owned storage freed twice'
            owner['released_storage'].append(call['storage'])
        elif name==FREEGC:
            owner=self.owners[call['owner']];assert owner['GC']in owner['released_storage'];owner['retired']=True
        elif name==FREE:
            owner=self.owners[call['owner']]
            assert owner['retired']and set(owner['released_storage'])=={owner['GC'],owner['pixels']}
            owner['complete']=True
        if pc not in self.positive:self.unown(pc)
        return True
    def normalize(self,at,raw):
        data=bytearray(self.remote.normalize(at,raw))
        for owner in self.owners:
            for off,name in owner['methods']:
                field=owner['GC']+off
                if not at<=field<=at+len(data)-4:continue
                value=U(self.remote,field)
                if owner['retired']:
                    # Freed storage is compared verbatim if re-used/overwritten.
                    # Only the unchanged word from this precise proven clone
                    # receives provider-identity normalization.
                    if value!=self.lookup[name]:continue
                else:assert value==self.lookup[name],('live cloned method changed',owner['id'],hex(field),name)
                data[field-at:field-at+4]=W(self.original[name])
                self.identities.append({'owner':owner['id'],'field':hex(field),'provider':name,'actual':hex(value),'retired':owner['retired']})
        return data
    def command(self,text):
        if text.startswith(('Z0,','z0,')):
            at=int(text.split(',')[1],16)
            if text.startswith('Z0,'):
                self.external.add(at);return self.remote.command(text)
            self.external.discard(at)
            if at in self.owned:return 'OK'
            return self.remote.command(text)
        reply=self.remote.command(text)
        if text!='c':return reply
        for _ in range(100000):
            assert reply.startswith(('T05','S05')),reply
            v=self.remote.regs();pc=v[16];was_return=self.returned(pc,v)if pc in self.watches else False
            if pc in self.positive:self.entry(self.positive[pc],v)
            if pc in self.external:return reply
            if pc not in self.positive:
                if was_return:reply=self.remote.command('c');continue
                return reply
            assert self.remote.command(f'z0,{pc:x},2')=='OK'
            assert self.remote.command('s').startswith(('T05','S05'))
            assert self.remote.command(f'Z0,{pc:x},2')=='OK'
            reply=self.remote.command('c')
        raise AssertionError('bounded GC observer budget exceeded')
    def close(self,success=True):
        if success:
            assert not self.watches
            assert self.owners and all(o['allocated']and o['complete']for o in self.owners),'stock chain did not retire complete owned GC storage'
            assert all(c.get('returned')for c in self.calls),'actual GC call did not return'
        for pc in tuple(self.owned):self.unown(pc)

@contextmanager
def stock_time_scope(guests,lookup,out):
    """Extra independent test only; exact existing Time confirmation inputs."""
    import time_settings_cases_gui as cases
    previous=cases.initialize;saved=[];error=None
    try:
        for i,g in enumerate(guests):
            r=GCRemote(g.remote,lookup[i],lookup[0],cases.F);r.g=g
            saved.append((g,g.remote,r));g.remote=r
            # The synthetic allocator cannot receive or fabricate a result.
            assert cases.F.FAKE+0x180 in g.handlers and cases.F.FAKE+0x190 in g.handlers
            r.removed={pc:g.handlers.pop(pc)for pc in(cases.F.FAKE+0x180,cases.F.FAKE+0x190)}
        def initialize(guests,lookup):
            previous(guests,lookup)
            for g in guests:g.remote.input(g)
        cases.initialize=initialize
        yield
        for _,_,r in saved:r.close()
    except BaseException as exc:error=repr(exc);raise
    finally:
        cases.initialize=previous;records=[]
        for g,original,r in reversed(saved):
            records.append({'entries':r.entries,'counts':dict(collections.Counter(e['function']for e in r.entries)),
                            'calls':r.calls,'owners':r.owners,'exact_method_identities':r.identities,'typed_input_fields':[(hex(a),n)for a,n in r.input_fields],
                            'source_flags_input':getattr(r,'source_flags_input',None)})
            if error:r.close(False)
            g.remote=original;g.handlers.update(r.removed)
        out=Path(out);out.mkdir(parents=True,exist_ok=True)
        (out/'stock-GC-actual-lifecycle.json').write_text(json.dumps({'result':'PASS'if error is None else'FAIL_PRESERVED','error':error,'implementations':list(reversed(records)),
            'scope':'Existing Time natural-change-confirm-yes business inputs; real AllocateGC,168-byte clone, MapMemGC, MoveWindow/BitBlt and FreeGC. Exact copied method-field identities only; all other existing outputs and complete pixels compared. Source GC is explicit valid typed component input; InitOutput/bootstrap, RTC/alarm/listbox/MessageBox component boundaries remain separate. Fresh guests disposed; hardware restoration not claimed.'},indent=2)+'\n',encoding='utf8')
