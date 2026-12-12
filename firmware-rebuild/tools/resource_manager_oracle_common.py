"""Actual C GUI/FS receiver; only named unrecovered interfaces have fixtures."""
from pathlib import Path
import collections,hashlib,json,re,struct,sys
from test_c_recovery import ROOT,config
from test_runtime_fs_traversal import ReservedRemote,CacheGuestAdapter,BLOCK_READ,BLOCK_WRITE
import resource_manager_gui_fixture as F
import resource_manager_gui_runtime as GUI
HEAP=0x2730000;HEAP_SIZE=0x24000

class ResourceGuest:
    def __init__(self,guest,lookup,original,spec,index):
        self.raw=guest;self.remote=ReservedRemote(guest.remote);self.lookup=lookup;self.index=index
        self.void_entries=set(getattr(guest,'void_entries',()))|{lookup[f['name']]for f in spec['functions']if f['return']=='void'}
        self.old_guard_entries={a for n,a in original.items()if index and lookup[n]!=a};self.persistent_guards=True
        for pc in self.old_guard_entries:assert self.remote.command(f'Z0,{pc:x},2')=='OK'
        self.widgets={};self.events=[];self.model=None;self.format_records=[];self.callback_history=[]
        self.handlers,self.observers=GUI.make_handlers(self,lookup)
        self.handlers.update({BLOCK_READ:self.block_handler,BLOCK_WRITE:self.block_handler,0x20962b4:self.format_handler,
            GUI.EXTERNAL_LIST:self.list_handler,GUI.EXTERNAL_EDIT:self.edit_handler})
        for pc,label,arity in [(0x20369e4,'PushScreen',0),(0x2036a6a,'PopScreen',0),(0x203e1f0,'IME-SetMask',1),
            (0x203e1f8,'IME-Enable',1),(0x203e4b2,'IME-Attach',1),(0x203e5da,'IME-Detach',0)]:
            self.handlers[pc]=self.constant(label,arity)
        from format_provider_scope import actual_format_contract,remove_old_format_fixture
        self.formatter_contract=actual_format_contract(lookup,index);self.formatter_entries=[]
        if remove_old_format_fixture(self.handlers,self.formatter_contract):
            assert lookup['resource_backend_format']==self.formatter_contract['primary']
            self.observers[self.formatter_contract['primary']]=self.observe_real_formatter
        assert not set(self.handlers)&set(lookup.values()),'interface fixture would replace a recovered C provider'
    def observe_real_formatter(self,r,v):
        from format_provider_scope import entry_observation
        self.formatter_entries.append(entry_observation(r,v))
        self.last_format_ABI={'registers':list(v),'stack':r.read(v[18],48).hex()}
        # Read-only diagnostic follows the existing diagnostic-only ledger;
        # the runner steps the original/C entry and its complete real body.
        return {'observe':'diagnose-actual-formatter','role':'char-pointer-primary','result_or_PC_stub':False}
    def constant(self,label,arity):
        def invoke(r,v):return 0,{'backend':label,'arguments':v[6:6+arity]}
        return invoke
    def cstring(self,address,limit=4096):
        data=bytearray()
        while len(data)<limit:
            chunk=self.remote.read(address+len(data),min(64,limit-len(data)))
            if 0 in chunk:return bytes(data)+chunk[:chunk.index(0)]
            data.extend(chunk)
        raise AssertionError(('unterminated interface string',hex(address),limit))
    def block_handler(self,r,v):
        self.events=[];reply=CacheGuestAdapter.block(self,v);assert len(self.events)==1
        return reply,self.events[0]
    def format_handler(self,r,v):
        self.last_format_ABI={'registers':v,'stack':r.read(v[18],48).hex()}
        cursor=v[18]+4;fmtptr=struct.unpack('<I',r.read(cursor,4))[0];cursor+=4;fmt=self.cstring(fmtptr)
        out=bytearray();arguments=[];last=0
        for match in re.finditer(rb'%(?:\.\d+)?[sdiuf%]',fmt):
            out.extend(fmt[last:match.start()]);token=match.group();kind=token[-1:]
            if kind==b'%':out.extend(b'%')
            elif kind==b'f':
                raw=r.read(cursor,8);cursor+=8;value=struct.unpack('<d',raw)[0]
                arguments.append({'double_bits':raw.hex()});precision=int(token[2:-1])if token.startswith(b'%.')else 6
                out.extend(format(value,'.'+str(precision)+'f').encode('ascii'))
            else:
                value=struct.unpack('<I',r.read(cursor,4))[0];cursor+=4
                if kind==b's':
                    raw=self.cstring(value);arguments.append({'string':raw.hex()});out.extend(raw)
                else:
                    arguments.append({'word':value});number=value if kind==b'u'or value<0x80000000 else value-0x100000000
                    out.extend(str(number).encode('ascii'))
            last=match.end()
        out.extend(fmt[last:]);assert b'%'not in re.sub(rb'%(?:\.\d+)?[sdiuf%]',b'',fmt),'unmodelled format specifier'
        r.write(v[6],bytes(out)+b'\0')
        event={'backend':'unrecovered-format','format':fmt.hex(),'arguments':arguments,'output':bytes(out).hex(),
            'actual_C33_varargs_read_from_entry_SP_plus4':True}
        self.format_records.append(event);return len(out),event
    def _widget(self,window,kind):
        return self.widgets.setdefault(window,{'kind':kind,'items':[],'selected':0,'text':b''})
    def control_event(self,v,kind):
        a=list(v[6:10]);event={'backend':'external-'+kind,'arguments':a}
        if a[1]in [0x25,0x26]:
            if a[2]:event['arguments'][2]=self.remote.read(a[2],16).hex()
            if a[3]and a[1]==0x26:event['arguments'][3]=self.remote.read(a[3],16).hex()
        if a[1]in [0xb0,0xb2]and a[3]:event['arguments'][3]=self.remote.read(a[3],16).hex()
        return a,event
    def list_handler(self,r,v):
        a,event=self.control_event(v,'listbox');window,message,wp,lp=v[6:10];w=self._widget(window,'listbox')
        if message==0xf180:
            text=self.cstring(lp);at=min(wp,len(w['items']));w['items'].insert(at,text)
            event['arguments'][3]={'text':text.hex()};return at,event
        if message==0xf184:w['items'].clear();w['selected']=0
        if message==0xf186:w['selected']=wp
        if message==0xf188:return w['selected'],event
        if message==0xf189:
            if wp>=len(w['items']):return 0xffffffff,event
            text=w['items'][wp];r.write(lp,text+b'\0');event['arguments'][3]={'text':text.hex()};return len(text),event
        if message==0xf18b:return len(w['items']),event
        return 0,event
    def edit_handler(self,r,v):
        a,event=self.control_event(v,'edit');window,message,wp,lp=v[6:10];w=self._widget(window,'edit')
        if message==0x60:r.write(window+108,F.w(F.BASE+0x6b00))
        if message==0x134:
            w['text']=self.cstring(lp);event['arguments'][3]={'text':w['text'].hex()}
        if message==0x133:
            text=w['text'][:wp];r.write(lp,text+b'\0');event['arguments'][3]={'text':text.hex()};return len(text),event
        return 0,event
    def run(self,address,args):return GUI.run_actual(self,address,args,self.handlers,self.observers)
    def message_input(self,messages,edit_text=None):
        """Observe GetMessage, post genuine C queue inputs on a private stack."""
        pending=list(messages)
        self.resource_window=0
        for name in ['native_resource_window_proc','native_resource_RenameWindowProc','native_resource_PropertiesWindowProc']:
            def enter(r,v,name=name):
                window=v[6];assert F.u32(r,window+116)==self.lookup[name]
                self.resource_window=window;field=(window+116,name)
                if field not in self.callback_history:self.callback_history.append(field)
                return {'observe':'real-resource-entry','provider':name,'window':window,'message':v[7]}
            self.observers[self.lookup[name]]=enter
        def observe(r,v):
            window=v[7]or self.resource_window
            callback=F.u32(r,window+116)
            names=[n for n in ['native_resource_window_proc','native_resource_RenameWindowProc','native_resource_PropertiesWindowProc']if self.lookup[n]==callback]
            assert len(names)==1,('unproved resource callback',hex(window),hex(callback))
            field=(window+116,names[0])
            if field not in self.callback_history:self.callback_history.append(field)
            events=[]
            if pending:
                if edit_text is not None:
                    control=F.u32(r,0x23072bc);self._widget(control,'edit')['text']=edit_text
                for message,wp,lp in pending.pop(0):
                    value,trace=GUI.run_actual(self,self.lookup['native_gui_PostMessage'],[window,message,wp,lp],self.handlers,{},stack=0x27ee000,stop=0x27ff060)
                    assert value==0,('real PostMessage rejected',value)
                    events.append({'message':message,'wp':wp,'lp':lp,'return':value,'events':trace})
                r.setregs(v)
            return {'observe':'GetMessage-real-input','window':window,'callback':names[0],'posted':events}
        self.observers[self.lookup['native_gui_GetMessage']]=observe
    def close(self):self.remote.close();assert not self.remote.active

def initialize(guests,lookup):
    F.make_fixture(guests,lookup,normal=(F.PARENT,),style=0x08000000)
    for i,g in enumerate(guests):
        r=g.remote;g.widgets.clear();g.format_records.clear();g.callback_history.clear();g.observers.pop(lookup[i]['native_gui_GetMessage'],None)
        for name in ['native_resource_window_proc','native_resource_RenameWindowProc','native_resource_PropertiesWindowProc']:g.observers.pop(lookup[i][name],None)
        r.write(HEAP,bytes([0x6a])*HEAP_SIZE)
        r.write(0x2307000,bytes(0x1000));r.write(0x2380000,bytes(16));r.write(0x22f8554,r.read(0x221099c,28))
        r.write(0x22f8b74,bytes(44));r.write(0x2319a00,bytes(0xb00));r.write(0x2319df8,F.w(F.BASE+0x7a00));r.write(0x2319e00,b'\0\0')
        for sem in [0x2319ed0,0x2319ef4]:r.write(sem,F.w(sem)+F.w(sem)+bytes([1,1,0,0]))
        value,_=g.run(lookup[i]['native_heap_init'],[HEAP+0x100,HEAP+HEAP_SIZE-0x100]);assert value==0
        from gui_actual_font_input import initialize as initialize_actual_font
        initialize_actual_font(g,lookup[i],F,GUI.run_actual)
        g.run(lookup[i]['native_gui_caption_pool_init'],[])
        for name,callback in [(0x2232210,GUI.EXTERNAL_LIST),(0x2232220,GUI.EXTERNAL_EDIT),(0x2231f18,GUI.EXTERNAL_EDIT)]:
            GUI.register_external(g,lookup[i],g.handlers,g.observers,name,callback)
