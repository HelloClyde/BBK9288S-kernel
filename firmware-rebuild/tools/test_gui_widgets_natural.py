"""Actual stock GUI -> Toolbar/Tree controls. No messages or results modeled."""
from pathlib import Path
from contextlib import ExitStack
import collections,gzip,hashlib,json,struct,os
from run_progressbar_actual import (owned_scope,frame_contracts,BitmapGuest,
    stop_observer,initialize,snapshot,active_gui,INPUT,HEAP,U,W,STOP)

SUBJECTS=('native_gui_toolbar_proc','native_gui_treeview_proc')

def exercise(guests,lookup,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    spec=guests[0].gui_lifecycle_inputs['profile'];records=[];raw=[];observers=[]
    own_sources={'gui_toolbar_items.c','gui_toolbar_paint.c','gui_toolbar_proc.c',
        'gui_treeview_items.c','gui_treeview_ordinals.c','gui_treeview_paint.c','gui_treeview_proc.c',
        'gui_control_text_helpers.c','gui_focus_rect.c','gui_icon_draw.c','gui_bitmap_part.c',
        'gui_bitmap_memory.c','gui_gal_properties.c'}
    names=tuple(f['name']for f in spec['functions']if f['source']in own_sources)
    for i,g in enumerate(guests):g.fillbox_inputs={'profile':spec,'module':g.gui_lifecycle_inputs['module']}
    frames=frame_contracts(guests,lookup)
    try:
      with owned_scope(guests,lookup,out)as(owners,_,contexts),ExitStack()as cleanup:
        for i,g in enumerate(owners):
            a=BitmapGuest(g,lookup[i],frames[i],{STOP});a.lifecycle_known_classes={};a.initialized_data_module=contexts[i]['module'];observers.append(a);cleanup.callback(stop_observer,a)
            for name in names+('native_gui_CreateMainWindow','native_gui_CreateWindowEx','native_gui_DestroyControl','native_gui_DestroyMainWindow','native_gui_MainWindowCleanup','native_runtime_malloc','native_runtime_free','native_gui_SendNotifyMessage','native_gui_SendMessage'):
                a.remote.positive[lookup[i][name]]=name;a.remote.add(lookup[i][name])
            # Observe actual unresolved component boundaries without adding
            # them to the provider namespace or supplying any result.
            for name,value in spec['imports'].items():
                at=int(value,16)
                if at not in a.remote.positive:
                    a.remote.positive[at]='UNRECOVERED_IMPORT:'+name;a.remote.add(at)
            if os.environ.get('WIDGET_LONG_EVIDENCE'):
                selected=('native_gui_gal_GetBox','native_gui_fb2_GetBox','native_gui_packed2_GetBox','native_gui_gal_PutBox','native_gui_fb2_PutBox','native_gui_packed2_PutBox')
                for provider in selected:
                    a.remote.positive[lookup[i][provider]]=provider;a.remote.add(lookup[i][provider])
                prior_entry=a.remote.entry;observer=a.remote;entry_log=[]
                def capture_entry(name,regs,prior=prior_entry,remote=observer,log=entry_log,index=i):
                    if name in selected or name=='native_gui_FocusRect':
                        row=dict(function=name,PC=hex(regs[16]),SP=hex(regs[18]),register_args=regs[6:10],stack_args=remote.read(regs[18]+4,16).hex())
                        physical=U(remote,0x22925c0);row['GC']=dict(address=hex(physical),raw168=remote.read(physical,168).hex(),width=U(remote,physical),height=U(remote,physical+4),clip_words=[U(remote,physical+off)for off in range(40,60,4)])
                        if name=='native_gui_FocusRect':
                            dc=regs[6]or 0x2292a08;row['DC']=dict(address=hex(dc),raw212=remote.read(dc,212).hex(),window=U(remote,dc+12),gc=U(remote,dc+16),effective_bound=[U(remote,dc+off)for off in range(176,192,4)])
                        log.append(row)
                        if name=='native_gui_packed2_PutBox':
                            stride=U(remote,regs[18]+12)
                            if stride>288:
                                evidence=dict(result='ORIGINAL_LEGAL_TREE_INPUT_REACHES_UNSAFE_PACKING_PRE_EXECUTION',guest=index,entry=row,source_stride=stride,visible_width=regs[9],height=U(remote,regs[18]+4),source=hex(U(remote,regs[18]+8)),packed_bytes=(stride+3)//4,automatic_capacity=72,frame_contract=frames[index][name],recent_actual_calls=log[-20:],ReadPackedRow64_in_chain=False,ordinary_equivalence_record=False,overflow_not_reexecuted=True)
                                (out/'long-label-PutBox72-input.json').write_text(json.dumps(evidence,indent=2)+'\n')
                                raise RuntimeError('Observed original stride exceeding packed72 before body execution; diagnostic only')
                    return prior(name,regs)
                a.remote.entry=capture_entry
            if i:a.remote.guards({lookup[0][f['name']]for f in spec['functions']})

        def run_case(subject,label,kind,style):
            values=[]
            for i,a in enumerate(observers):
                n=lookup[i];initialize(a,n,spec,i);a.lifecycle_known_classes={}
                start=len(a.remote.real_entries);active_gui(a,n,i,spec,out,label)
                a.remote.write(INPUT,b'Widget parent\0');a.remote.write(INPUT+64,kind.encode()+b'\0');a.remote.write(INPUT+96,b'\0')
                descriptor=INPUT+256;a.remote.write(descriptor,W(0x08000000,0,INPUT,0,0,0,n['native_gui_DefaultMainWinProc'],0,0,159,239,0,0))
                parent,events=a.run(n['native_gui_CreateMainWindow'],[descriptor]);assert not events and parent not in(0,0xffffffff)
                root_input=INPUT+512;a.remote.write(INPUT+400,b'Root\0');a.remote.write(root_input,W(INPUT+400,1,0,0,0))
                extra=root_input if kind=='treeview'else(24|(14<<16))if style&2 else 0
                window,events=a.run(n['native_gui_CreateWindowEx'],[INPUT+64,INPUT+96,0x08000000|style,0,17,2,4,150,60 if kind=='treeview'else 30,parent,extra]);assert not events and window not in(0,0xffffffff)
                assert U(a.remote,window+116)==n[subject]
                data=U(a.remote,window+112);assert data
                states=[]
                def graph():
                    if kind=='toolbar':
                        result={'state':a.remote.read(data,48).hex(),'items':[]};node=U(a.remote,data+16)
                        while node:
                            result['items'].append({'address':node,'bytes':a.remote.read(node,116).hex()});node=U(a.remote,node+112)
                        return result
                    result={'state':a.remote.read(data,44).hex(),'nodes':[]};todo=[U(a.remote,data+40)];seen=set()
                    while todo:
                        node=todo.pop();assert node not in seen;seen.add(node)
                        b=a.remote.read(node,28);text=U(a.remote,node);result['nodes'].append({'address':node,'bytes':b.hex(),'text':a.remote.read(text,96).split(b'\0')[0].hex()})
                        for child in(U(a.remote,node+20),U(a.remote,node+24)):
                            if child:todo.append(child)
                    return result
                def capture(message,value):
                    states.append({'message':message,'return':value,'software':graph(),'front':a.remote.read(0x3c2580,9600).hex(),'shadow':a.remote.read(0x3c0000,9600).hex(),'result_words':a.remote.read(INPUT+1536,32).hex()})
                def send(message,wp=0,lp=0):
                    pending=dict(guest=i,kind=kind,step=len(states),message=hex(message),wp=hex(wp),lp=hex(lp),software=graph(),last_entries=a.remote.real_entries[-40:])
                    (out/f'pending-{kind}-{i}.json').write_text(json.dumps(pending,indent=2)+'\n')
                    try:value,events=a.run(n['native_gui_SendMessage'],[window,message,wp&0xffffffff,lp&0xffffffff])
                    except TimeoutError:
                        base=a.remote
                        while 'remote'in vars(base):base=vars(base)['remote']
                        try:
                            base.sock.sendall(b'\x03')
                            while base.recv_exact(1)!=b'$':pass
                            payload=bytearray()
                            while True:
                                part=base.recv_exact(1)
                                if part==b'#':break
                                payload.extend(part)
                            checksum=base.recv_exact(2);assert int(checksum,16)==sum(payload)&255;base.sock.sendall(b'+')
                            registers=base.regs();pending.update(interrupt_reply=payload.decode(),registers=registers,stopped_stack=base.read(registers[18],256).hex(),post_entries=a.remote.real_entries[-80:])
                        except BaseException as diagnosis:pending['diagnosis_error']=repr(diagnosis)
                        (out/'timeout-CPU.json').write_text(json.dumps(pending,indent=2)+'\n')
                        with gzip.open(out/'timeout-completed-states.json.gz','wt')as stream:json.dump(states,stream)
                        raise
                    assert not events;capture(hex(message),value);print('WIDGET_STEP',i,kind,len(states),hex(message),hex(wp),flush=True);return value
                a.remote.write(0x3c0000,b'\x55'*9600);a.remote.write(0x3c2580,b'\x55'*9600);capture('created',0)
                if kind=='toolbar':
                    bitmap=INPUT+640;bits=INPUT+720
                    a.remote.write(bitmap,W(0,8,8,8)+b'\x01\x08\0\0'+W(bits,0xffffffff));a.remote.write(bits,bytes(j&3 for j in range(64)))
                    for j,typ in enumerate((3,1,2,3)):
                        text=INPUT+832+j*32;a.remote.write(text,(b'Text'if j==0 else b'').ljust(16,b'\0'))
                        item=INPUT+1024;a.remote.write(item,W(j,100+j,typ,bitmap,0,text,0));send(0xfe00,0,item)
                    send(0xb1);assert a.remote.read(0x3c2580,9600)!=b'\x55'*9600
                    first=U(a.remote,data+16)
                    value,events=a.run(n['native_gui_toolbar_DrawUp'],[window,first]);assert value is None and not events;capture('direct DrawUp',None)
                    send(1,0,12|(6<<16));send(2,0,149|(59<<16))
                    send(0xfe01,0,100);send(0xb1);send(0xfe02,0,100);send(0xb1)
                    send(1,0,12|(6<<16));send(8);send(2,0,12|(6<<16));send(0x31)
                    send(0x10,102);send(0x12,102)
                else:
                    root=send(0xf112);assert root==U(a.remote,data+40)
                    for j in range(10):
                        text=INPUT+1800+j*64;label_text=('Child'+str(j))if j!=2 else('Long child label for horizontal scrolling'if os.environ.get('WIDGET_LONG')else'Wide child label')
                        a.remote.write(text,label_text.encode()+b'\0');a.remote.write(root_input,W(text,10+j,0,0,0));send(0xf110 if j&1 else 0xf111,root,root_input)
                    first=U(a.remote,root+24)
                    for j in range(2):
                        text=INPUT+2560+j*32;a.remote.write(text,('Grand'+str(j)).encode()+b'\0');a.remote.write(root_input,W(text,40+j,0,0,0));send(0xf110,first,root_input)
                    send(0xf115,INPUT+1536);assert U(a.remote,INPUT+1536)==root
                    assert send(0xf114,INPUT+1540,0)==0xffffffff
                    assert send(0xf114,INPUT+1540,INPUT+1800+64)==0
                    assert send(0xf117,INPUT+1544,12)==1
                    assert send(0xf117,INPUT+1544,999)==0xffffffff
                    send(0x30);send(0xb1);assert a.remote.read(0x3c2580,9600)!=b'\x55'*9600
                    for key in (102,106,108,109,103,104,107,105,106,108):send(0x10,key);send(0xb1)
                    for message,codes in((0x43,(1,2,5,6,10,11)),(0x42,(3,4,7,8,10))):
                        for code in codes:send(message,code,1)
                    send(1,0,50|(24<<16));send(3,0,20|(8<<16));send(3,0,20|(8<<16));send(0xb1)
                    a.remote.write(INPUT+1600,b'Changed selection\0');assert send(0xf116,0,INPUT+1600)==0
                    send(0xf113);send(0x31);send(0xb1)
                    for message in(0x132,0x133,0x134):assert send(message)==0xffffffff
                final_software=graph()
                assert a.run(n['native_gui_DestroyControl'],[window])[0]==1
                assert a.run(n['native_gui_DestroyMainWindow'],[parent])[0]==1
                a.run(n['native_gui_MainWindowCleanup'],[parent]);a.run(n['native_gui_TerminateGUI'],[])
                entries=a.remote.real_entries[start:];freed=[row['register_args'][0]for row in entries if row['function']=='native_runtime_free'];assert all(p in freed for p in(data,window,parent))
                memory=snapshot(a,n,spec);heap=bytearray.fromhex(memory['private_heap']);ids=[]
                for address,provider in((parent,'native_gui_DefaultMainWinProc'),(window,subject)):
                    actual=U(a.remote,address+116)
                    if actual==n[provider]:heap[address+116-HEAP:address+120-HEAP]=W(lookup[0][provider]);ids.append({'field':hex(address+116),'actual':hex(actual),'provider':provider})
                memory['private_heap']=heap.hex();memory['GUI_globals']=a.remote.normalize(0x2292500,bytes.fromhex(memory['GUI_globals'])).hex()
                notify=[row['register_args']for row in entries if row['function']=='native_gui_SendNotifyMessage']
                value={'states':states,'final_software_before_destroy':final_software,'notifications':notify,'data_child_parent_released':True,'memory':memory}
                raw.append({'label':label,'guest':i,'callback_identity_fields':ids,'value':value});values.append(value)
                with gzip.open(out/(label+'-partial-raw.json.gz'),'wt')as stream:json.dump(raw,stream)
            if values[1:]!=[values[0],values[0]]:
                with gzip.open(out/'first-difference.json.gz','wt')as stream:json.dump({'function':subject,'label':label,'values':values},stream)
                raise AssertionError(label+' differs')
            records.append({'function':subject,'label':label,'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()});print('WIDGET_NATURAL_PASS',len(records),label,flush=True)
        if os.environ.get('WIDGET_CASE','both')in('both','toolbar'):run_case(SUBJECTS[0],'stock-toolbar-text-bitmap-touch-destroy','toolbar',0)
        if os.environ.get('WIDGET_CASE','both')in('both','tree'):run_case(SUBJECTS[1],'stock-tree-icon-font-key-touch-scroll-select-destroy-bounded160','treeview',2|0x400000)
        visits=[dict(collections.Counter(e['function']for e in a.remote.real_entries if e['function']in names))for a in observers]
        boundaries=[dict(collections.Counter(e['function']for e in a.remote.real_entries if e['function'].startswith('UNRECOVERED_IMPORT:')))for a in observers]
        (out/'actual-provider-entries.json').write_text(json.dumps([a.remote.real_entries for a in observers]))
        (out/'actual-DMA-lifetimes.json').write_text(json.dumps([dict(retired=a.remote.retired,DMA=a.remote.dmas,identities=a.remote.raw_normalizations)for a in observers]))
        return dict(result='PASS_SCOPED_WIDGET_CONSUMERS',case_count=len(records),function_calls=len(records),cases=records,actual_subject_visits=visits,unrecovered_boundaries=boundaries,handlers=False,stock_Font_GC=True,whole_system_C_complete=False,physical_device=False)
    finally:
        for g in guests:del g.fillbox_inputs
