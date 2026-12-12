"""FileDialog fixtures: actual C GUI/FS/heap; external list/edit/IME/render only."""
from pathlib import Path
import collections,hashlib,json,struct
import settings_gui_runtime as R
import settings_gui_fixture as F
import settings_gui_fs_fixture as FS
from test_c_recovery import STACK,STOP
from test_system_c import RET
WORD=lambda value:struct.pack('<I',value&0xffffffff)
from file_dialog_layout import STATE_BASE,validate_layout
BASE=STATE_BASE;INFO=BASE;DIRECTORY=BASE+0x100;FILTER=BASE+0x500;NAME=BASE+0x900
LIST_CALLBACK=F.FAKE+0x200;EDIT_CALLBACK=F.FAKE+0x210
BACKENDS={0x2029fa4,0x202a60a,0x2038ff0,0x203e1f8,0x203e1f0,0x203e4b2,0x203e5da,0x2022c3c,0x2022e50}
VOID={'native_gui_FileDlgInit','native_gui_FDlg_MemFree'}

def text(remote,address,maximum=4096):
    if not address:return b''
    out=bytearray()
    while len(out)<maximum:
        value=remote.read(address+len(out),1)[0]
        if not value:return bytes(out)
        out.append(value)
    raise AssertionError(('unterminated external string',hex(address),maximum))

class DialogGuest:
    def __init__(self,guest,lookup,factory,index):
        self.remote=guest.remote;self.process=guest.process;self.lookup=lookup
        self.raw=guest;self.actual_font_fields=list(guest.actual_font_fields)
        self.void_entries={lookup[name]for name in VOID}
        self.old_guard_entries={a for name,a in factory.items()if index and name in lookup and lookup[name]!=a}
        self.persistent_guards=False;self.ignored_return_entries=set()
        self.boundary_handlers={};self.lists={};self.edits={};self.confirm=6;self.ime=0
        self.handlers={};self.observers={};self.callbacks=[]
    def run(self,address,args,handlers=None,**kwargs):
        h=dict(self.handlers);h.update(handlers or{})
        return R.run_actual(self,address,args,h,self.observers,**kwargs)
    def nested(self,remote,registers,name,args):
        saved=list(registers)
        try:return R.run_actual(self,self.lookup[name],args,self.handlers,self.observers,stack=registers[18]-0x3000,stop=STOP+0x20)
        finally:remote.setregs(saved)
    def args(self,registers,count):
        return list(registers[6:6+min(4,count)])+[int.from_bytes(self.remote.read(registers[18]+4+4*i,4),'little')for i in range(max(0,count-4))]
    def list_callback(self,remote,registers):
        window,message,wp,lp=self.args(registers,4)
        model=self.lists.setdefault(window,{'items':[],'selection':[],'current':-1,'top':0})
        event={'external':'listbox','window':window,'message':message,'wp':wp,'lp':lp};value=0
        if message==0xf180:
            item=text(remote,lp);model['items'].append(item);value=len(model['items'])-1;event['lp']=item.hex()
        elif message==0xf184:model.update(items=[],selection=[],current=-1,top=0)
        elif message==0xf186:
            value=model['current']&0xffffffff
            model['current']=wp if wp<len(model['items'])else -1
            model['selection']=[wp]if wp<len(model['items'])else[]
        elif message==0xf188:value=model['current']&0xffffffff
        elif message==0xf189:
            assert wp<len(model['items']),(event,model)
            item=model['items'][wp];remote.write(lp,item+b'\0');value=len(item);event['lp']=item.hex()
        elif message==0xf18a:value=len(model['items'][wp])
        elif message==0xf18b:value=len(model['items'])
        elif message==0xf18e:value=model['top']
        elif message==0xf190:value=len(model['selection'])
        elif message==0xf191:
            selected=model['selection'][:wp]
            remote.write(lp,b''.join(WORD(x)for x in selected));value=len(selected);event['lp']=list(selected)
        elif message==0xf197:model['top']=wp
        elif message in (0x25,0x26):
            if wp:event['wp']=remote.read(wp,16).hex()
            if message==0x26 and lp:event['lp']=remote.read(lp,16).hex()
        elif message in (0xb0,0xb2)and lp:event['lp']=remote.read(lp,16).hex()
        return value,event
    def edit_callback(self,remote,registers):
        window,message,wp,lp=self.args(registers,4)
        value=0;event={'external':'sledit','window':window,'message':message,'wp':wp,'lp':lp}
        if window not in self.edits:
            self.edits[window]=text(remote,F.u32(remote,window+120),1024)
        if message==0x134:
            self.edits[window]=text(remote,lp);event['lp']=self.edits[window].hex()
        elif message==0x133:
            data=self.edits[window][:wp];remote.write(lp,data+b'\0');value=len(data);event['lp']=data.hex()
        elif message==0xf18a:value=len(self.edits[window])
        elif message in (0x25,0x26):
            if wp:event['wp']=remote.read(wp,16).hex()
            if message==0x26 and lp:event['lp']=remote.read(lp,16).hex()
        elif message in (0xb0,0xb2)and lp:event['lp']=remote.read(lp,16).hex()
        return value,event
    def backend(self,remote,registers):
        pc=registers[16]
        if pc==0x2029fa4:
            window,control,message,wp,lp=self.args(registers,5)
            child,events=self.nested(remote,registers,'native_gui_GetDlgItem',[window,control])
            value,called=self.nested(remote,registers,'native_gui_SendMessage',[child,message,wp,lp])
            return value,{'boundary':'SendDlgItemMessage','window':window,'control':control,'message':message,'wp':wp,'nested':events+called}
        if pc==0x202a60a:
            a=self.args(registers,4)
            return self.confirm,{'boundary':'MessageBox','window':a[0],'text':text(remote,a[1]).hex(),'caption':text(remote,a[2]).hex(),'style':a[3],'reply':self.confirm}
        if pc==0x2038ff0:
            a=self.args(registers,2);return 0,{'boundary':'Help','window':a[0],'text':text(remote,a[1]).hex()}
        if pc in (0x203e1f8,0x203e1f0):
            self.ime=registers[6];return 0,{'boundary':hex(pc),'argument':registers[6]}
        if pc==0x203e4b2:return 1,{'boundary':'OpenImeWindow','window':registers[6]}
        if pc==0x203e5da:return 0,{'boundary':'CloseIMEWindow'}
        raise AssertionError(hex(pc))

def initialize(guests,lookup):
    from initialized_data_state import run_initialized_data
    for i,g in enumerate(guests):
        context=g.text_rendering_inputs
        run_initialized_data(g,lookup[i],context['profile'],context['module'],i)
    validate_layout()
    R.initialize(guests,lookup)
    result=[]
    for index,g in enumerate(guests):
        a=DialogGuest(g,lookup[index],lookup[0],index);r=a.remote
        first,last=struct.unpack('<2I',r.read(0x231a790,8))
        validate_layout(live_heap=(first,last),module=g.text_rendering_inputs['module'])
        handlers,observers=R.make_handlers(a,lookup[index]);a.handlers=handlers;a.observers=observers
        a.handlers.update({pc:a.backend for pc in BACKENDS if pc not in (0x2022c3c,0x2022e50)})
        a.handlers[LIST_CALLBACK]=a.list_callback;a.handlers[EDIT_CALLBACK]=a.edit_callback
        for pc in a.handlers:assert pc not in set(lookup[index].values()),('fixture replaces C provider',hex(pc))
        for name in ('native_gui_caption_pool_init','native_gui_static_register'):
            r.write(STACK-4096,bytes(4096));a.run(lookup[index][name],[])
        for name,callback in ((0x220fd28,LIST_CALLBACK),(0x220fd30,EDIT_CALLBACK)):
            record=F.CLASS+64;r.write(record,struct.pack('<6I',name,0,0,0,callback,0))
            value,_=a.run(lookup[index]['native_gui_RegisterWindowClass'],[record]);assert value==1
        a.handlers.update(FS.mount(a,r.read(0x221099c,28)))
        r.write(BASE,bytes(0x2000));r.write(DIRECTORY,b'A:\\\0');r.write(FILTER,b'*.*||\0');r.write(NAME,b'')
        r.write(INFO,struct.pack('<3IB3x4I',0,1,2,0x37,DIRECTORY,FILTER,0,0))
        result.append(a)
    return result

def callback_fields(adapter,window=0):
    """Typed class registration and live window-procedure producers only."""
    r=adapter.remote;lookup=adapter.lookup;fields=[]
    for bucket in range(26):
        at=F.u32(r,0x2292520+bucket*4);seen=set()
        while at:
            assert at not in seen and len(seen)<64;seen.add(at)
            if text(r,at,16).upper()==b'STATIC':
                assert F.u32(r,at+24)==lookup['native_gui_static_proc']
                fields.append((at+24,'native_gui_static_proc','actual-static-registration'))
            at=F.u32(r,at+36)
    if window:
        todo=[window];seen=set()
        while todo:
            at=todo.pop();assert at not in seen and len(seen)<64;seen.add(at)
            callback=F.u32(r,at+116)
            names=[n for n in ('native_filedlg_MainProc','native_filedlg_NameProc','native_gui_static_proc')if lookup[n]==callback]
            if names:fields.append((at+116,names[0],'actual-dialog/control-construction'))
            else:assert callback in (LIST_CALLBACK,EDIT_CALLBACK),(hex(at),hex(callback))
            child=F.u32(r,at+192)
            while child:
                todo.append(child);child=F.u32(r,child+208)
    return fields

def snapshot(adapter,factory,history=(),stack_slots=()):
    r=adapter.remote;fields=callback_fields(adapter)+list(history)
    regions=[(F.BASE,F.SIZE),(F.G,F.GS),(F.K,F.KS),(0x22f7630,0xee0),(INFO,0x2000),
             (0x238eedc,0x230),(0x231a790,20),(0x2319ec4+12,12),(0x2319ec4+48,12)]
    memory=[]
    for at,size in regions:
        from gui_actual_font_input import normalize as normalize_actual_font
        data=normalize_actual_font(adapter,adapter.lookup,factory,at,r.read(at,size))
        for field,name,producer in fields:
            if at<=field<at+size and F.u32(r,field)==adapter.lookup[name]:
                data[field-at:field-at+4]=WORD(factory[name])
        for field,pointer,producer in stack_slots:
            if at<=field<at+size and F.u32(r,field)==pointer:
                data[field-at:field-at+4]=WORD(0)
        memory.append({'address':hex(at),'bytes':data.hex()})
    from gui_actual_font_input import state as actual_font_state
    return {'RAM':memory,'actual_font_and_pixel_input':actual_font_state(adapter,adapter.lookup,factory),'listboxes':{str(k):{**v,'items':[x.hex()for x in v['items']]}for k,v in sorted(adapter.lists.items())},
            'edits':{str(k):v.hex()for k,v in sorted(adapter.edits.items())},'FS':FS.snapshot(adapter)}

def add_medium_files(adapter):
    disk=adapter.fs_model.model['disk'];fat=bytearray(disk[20])
    for cluster in (5,6,7):
        at=cluster*3//2;word=int.from_bytes(fat[at:at+2],'little')
        word=(word&15)|(0xfff<<4)if cluster&1 else(word&0xf000)|0xfff
        fat[at:at+2]=word.to_bytes(2,'little')
    disk[20]=bytes(fat)
    entries=[FS.short(b'README  TXT',32,5,12),FS.short(b'DATA    BDA',32,6,3),FS.short(b'PLAIN      ',32,7,1)]
    disk[40]=disk[40][:32]+b''.join(entries)+bytes(512-128)
    disk[45]=b'hello world!'+bytes(500);disk[46]=b'GB!'+bytes(509);disk[47]=b'X'+bytes(511)
