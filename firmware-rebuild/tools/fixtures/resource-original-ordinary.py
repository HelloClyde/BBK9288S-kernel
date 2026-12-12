"""Original/actual-C/moved-C complete resource service oracle, no NAND."""
from pathlib import Path
from contextlib import ExitStack
import argparse,collections,gzip,hashlib,json,struct,sys,traceback
from resource_oracle_common import H,ROOT,config,ResourceGuest,initialize,F,HEAP,HEAP_SIZE
from test_system_c import OracleGuest
from fs_stream_oracle_common import actual_RTC_bridges,REQUIRED_GUEST_QEMU_ARGS
from resource_native_bridges import actual_native_GDI_C_calls
import resource_fs_fixture as FS
FILTER=None

def differences(values,regions):
    rows=[]
    for i in [1,2]:
        for field,value in values[0].items():
            if values[i][field]==value:continue
            row={'guest':i,'field':field}
            if field=='memory':
                row['bytes']=[]
                for (at,size),a,b in zip(regions,value,values[i][field]):
                    x,y=bytes.fromhex(a),bytes.fromhex(b)
                    row['bytes'] +=[{'address':hex(at+j),'original':x[j],'C':y[j]}for j in range(size)if x[j]!=y[j]][:24]
            else:row.update(original=value,C=values[i][field])
            rows.append(row)
    return rows

def exercise(guests,lookup,out,phase='pure'):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);records=[];counts=collections.Counter()
    def one(name,args,label,writes=(),regions=(),callback_fields=(),reset=True,setup=None,entry=None):
        if FILTER and FILTER not in label:return
        if reset:initialize(guests,lookup)
        if setup:setup()
        values=[]
        for i,g in enumerate(guests):
            (out/'active-case.json').write_text(json.dumps({'function':name,'label':label,'guest':i,'completed':len(records)},indent=2)+'\n')
            for at,data in writes:g.remote.write(at,data)
            result,events=g.run(lookup[i][name]if entry is None else entry,args)
            # Observer diagnostics include incidental unused registers and
            # compiler-local pointer addresses. Keep the raw ledger separate;
            # ordinary fixture events and every selected RAM byte stay strict.
            diagnostics=[e for e in events if e.get('observe','').startswith('diagnose-')]
            (out/f'last-real-provider-observers-guest{i}.json').write_text(json.dumps(diagnostics,indent=2)+'\n')
            events=[e for e in events if e not in diagnostics]
            memory=[]
            for at,size in regions:
                data=bytearray(g.remote.read(at,size))
                for field,provider in callback_fields:
                    if at<=field<at+size:
                        assert F.u32(g.remote,field)==lookup[i][provider]
                        data[field-at:field-at+4]=F.w(lookup[0][provider])
                for field,provider in g.callback_history:
                    if at<=field<at+size and F.u32(g.remote,field)==lookup[i][provider]:
                        data[field-at:field-at+4]=F.w(lookup[0][provider])
                memory.append(data.hex())
            value={'return':result,'events':events,'memory':memory}
            if g.model is not None:
                value['disk']={str(k):hashlib.sha256(v).hexdigest()for k,v in sorted(g.model['disk'].items())}
                value['widgets']={str(k):{'items':[x.hex()for x in v['items']],'selected':v['selected'],'text':v['text'].hex()}for k,v in g.widgets.items()}
            values.append(value)
        if values[1:]!=[values[0]]*2:
            report={'function':name,'label':label,'args':args,'differences':differences(values,regions),'values':values,
                    'last_format_ABI':[getattr(g,'last_format_ABI',None)for g in guests]}
            (out/'first-difference.json').write_text(json.dumps(report,indent=2)+'\n')
            raise AssertionError((name,label,report['differences'][:2]))
        counts[name]+=1;records.append({'function':name,'label':label,'args':args,'return':values[0]['return'],
            'events':values[0]['events'],'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
        (out/'progress.json').write_text(json.dumps(records,indent=2)+'\n')
        if len(records)%50==0:print(phase,'resource actual-C PASS',len(records),flush=True)
    if phase=='pure':
        for user,permission in [(0,0),(1,0),(0,1),(0xffffffff,0),(0,0x80000000),(2,3)]:
            raw=struct.pack('<11I',user,0x12345678,permission,*range(8))
            one('native_resource_HasPermission',[],f'permission-{user}-{permission}',[(0x22f8b74,raw)])
            for destination in [0,F.DATA,F.DATA+4]:
                one('native_user_CopyLoginInfo',[destination],f'copy44-{user}-{permission}-{destination}',
                    [(0x22f8b74,raw),(F.DATA,bytes([0xa5])*52)],[(F.DATA,52),(0x22f8b74,44)])
        for name,source in [('native_resource_ResetAutoPowerCountdown',0x22f8569),('native_resource_ResetBacklightCountdown',0x22f8554)]:
            for byte in [0,1,127,255]:
                one(name,[],f'byte-{byte}',[(source,bytes([byte])),(0x2380000,bytes([0xa5])*16)],[(0x2380000,16)])
        for value in [0,1,2,255,256,257,0xffffffff]:
            one('native_resource_SetStandbyEnabled',[value],f'rawword-{value}',[(0x22f856a,b'\x73'),(0x2380000,bytes([0xa5])*16)],[(0x2380000,16)])
        for suffix,provider in [('PropertiesWindow','native_resource_PropertiesWindowProc'),('MainWindow','native_resource_window_proc'),('RenameWindow','native_resource_RenameWindowProc')]:
            for width,height in [(160,240),(0,0),(1,1),(320,200)]:
                one('native_resource_Build'+suffix,[F.CREATE],f'constructor-{width}-{height}',
                    [(F.CREATE,bytes([0xa5])*64),(0x23806d4,F.w(width)+F.w(height))],[(F.CREATE,64)],[(F.CREATE+24,provider)])
        for x,y in [(0,179),(0,180),(30,197),(31,180),(32,180),(62,180),(63,180),(64,180),(94,180),(95,180),
                    (96,180),(126,180),(127,180),(128,180),(158,197),(159,180),(65535,197),(0,198),
                    (0x10000,0x100b4),(0xffffffff,0xffffffb4),(0x80000020,0xffff00b4)]:
            one('native_resource_HitToolbar',[x,y],f'hit-{x}-{y}')
    elif phase=='paint':
        regions=[(F.BASE,F.SIZE),(F.G,F.GS),(F.K,F.KS),(0x23806d0,12)]
        one('native_resource_PaintBackground',[F.WIN],'actual-DC-background',regions=regions)
        for item in [0,1,2,3,4,5,0xffffffff]:
            one('native_resource_PaintToolbar',[F.WIN,item],f'toolbar-{item}',regions=regions)
        for args in [[F.WIN,1,2,3,4],[F.WIN,0x10001,0x20002,0x30003,0x40004],[F.WIN,65535,65534,0,1]]:
            one('native_resource_InvalidateBox',args,'fiveargs-'+str(args),regions=regions)
        for args in [[F.WIN,F.BITMAP,1,2,3,4],[F.WIN,F.BITMAP,0x10001,0x20002,0x30003,0x40004]]:
            one('native_resource_PaintBitmap',args,'sixargs-'+str(args),regions=regions)
    elif phase=='lists':
        regions=[(0x2307000,0x1000),(0x2380000,16),(HEAP,HEAP_SIZE)]+FS.REGIONS
        def setup(disk=None,status=None):
            FS.initialize_fs(guests,disk,status)
            for g in guests:
                g.remote.write(F.CHILD+116,F.w(__import__('resource_gui_runtime').EXTERNAL_LIST))
                g.remote.write(F.SIB+116,F.w(__import__('resource_gui_runtime').EXTERNAL_EDIT))
                g.remote.write(0x2307790,F.w(F.CHILD));g.remote.write(0x2307fa4,F.w(F.SIB))
        for path in [b'A:\\',b'a:\\',b'A:\\DIR\\',b'A:\\MISSING\\']:
            for name in ['native_resource_CountEntries','native_resource_PopulateList']:
                one(name,[F.DATA],name+'-'+path.hex(),[(F.DATA,path+b'\0')],regions,setup=setup)
        for text in [b'FIRST.TXT',b'DIR',b'SECOND.BIN',b'MISSING.TXT']:
            one('native_resource_DestinationExists',[F.DATA,F.DATA+600],'exists-'+text.hex(),
                [(F.DATA,b'A:\\\0'),(F.DATA+600,text+b'\0')],regions,setup=setup)
        for selected in [b'FIRST.TXT',b'SECOND.BIN']:
            one('native_resource_PopulateAndSelect',[F.DATA,F.DATA+600],'select-'+selected.hex(),
                [(F.DATA,b'A:\\\0'),(F.DATA+600,selected+b'\0')],regions,setup=setup)
        for text in [b'FIRST.TXT',b'[DIR]',b'..',b'']:
            one('native_resource_StageClipboard',[F.WIN],'clipboard-'+text.hex(),
                [(0x23072dc,b'A:\\\0')],regions,setup=lambda text=text:(setup(),[g._widget(F.CHILD,'listbox')['items'].append(text)for g in guests]))
        entries=[FS.short(b'HIDDEN  TXT',2),FS.short(b'SYSTEM  TXT',4),FS.short(b'NORMAL  TXT'),FS.short(b'HIDE2   TXT',2),FS.short(b'SYS2    TXT',4),FS.short(b'SUB        ',16,2,0)]
        for fn in ['native_resource_CountEntries','native_resource_PopulateList']:
            one(fn,[F.DATA],'first-hidden-later-exclusion-'+fn,[(F.DATA,b'A:\\\0')],regions,setup=lambda:setup(FS.disk_image(entries)))
        for text in ['A'*91+'.TXT','中'*200+'.TXT','跨扇区目录项.TXT']:
            disk=FS.disk_image([bytes([0xe5])+bytes(31)]*14+FS.long_records(text))if len(text)<200 else FS.disk_image(FS.long_records(text))
            encoded=text.encode('gbk')
            one('native_resource_PopulateAndSelect',[F.DATA,F.DATA+600],'LFN-real-materialize-'+encoded.hex(),
                [(F.DATA,b'A:\\\0'),(F.DATA+600,encoded+b'\0')],regions,setup=lambda disk=disk:setup(disk))
        for fn in ['native_resource_CountEntries','native_resource_PopulateList']:
            one(fn,[F.DATA],'real-block-read-failure-'+fn,[(F.DATA,b'A:\\\0')],regions,setup=lambda:setup(status={('read',1):-1}))
    elif phase=='gui':
        regions=[(F.BASE,F.SIZE),(F.G,F.GS),(F.K,F.KS),(0x2307000,0x1000),(HEAP,HEAP_SIZE)]+FS.REGIONS
        def setup():FS.initialize_fs(guests)
        one('native_resource_CreateList',[F.WIN],'real-CreateWindowEx-list',regions=regions,setup=setup)
        for message,wp,lp in [(0xb1,0,0),(1,0,0),(0x50,0,(180<<16)|32),(2,0,(180<<16)|32),
            (0x120,130|(1<<16),0),(0x120,131|(1<<16),0),(0x10,7,0),(0x7fd,0,0),(0x9999,0x12345678,0x87654321)]:
            one('native_resource_window_proc',[F.WIN,message,wp,lp],'main-message-'+hex(message),regions=regions,setup=setup)
        for name in ['native_resource_RenameWindowProc','native_resource_PropertiesWindowProc']:
            for message,wp in [(0xb1,0),(0x120,130|(0x800<<16)),(0x7fd,0),(0x9999,0x12345678)]:
                one(name,[F.WIN,message,wp,0],name+'-message-'+hex(message),regions=regions,setup=setup)
    elif phase=='files':
        regions=[(F.BASE,F.SIZE),(F.G,F.GS),(F.K,F.KS),(0x2307000,0x1000),(0x2380000,16),(HEAP,HEAP_SIZE)]+FS.REGIONS
        def setup(disk=None,status=None):FS.initialize_fs(guests,disk,status,cluster_count=1000,first_data=1000)
        for size in [0,1,37,511,512,513,131071,131072,131073]:
            one('native_resource_CopyFile',[F.WIN,F.DATA,F.DATA+600,F.DATA+1200,F.DATA+1800],'copy-size-'+str(size),
                [(F.DATA,b'A:\\\0'),(F.DATA+600,b'COPY.TXT\0'),(F.DATA+1200,b'A:\\\0'),(F.DATA+1800,b'FIRST.TXT\0')],
                regions,setup=lambda size=size:setup(FS.copy_disk(size)))
        for status in [{('read',1):-1},{('read',2):-1},{('read',3):-1},{('write',1):-1},{('write',2):-1}]:
            one('native_resource_CopyFile',[F.WIN,F.DATA,F.DATA+600,F.DATA+1200,F.DATA+1800],'copy-block-failure-'+str(status),
                [(F.DATA,b'A:\\\0'),(F.DATA+600,b'COPY.TXT\0'),(F.DATA+1200,b'A:\\\0'),(F.DATA+1800,b'FIRST.TXT\0')],
                regions,setup=lambda status=status:setup(FS.copy_disk(513),status))
        def oom_setup():
            setup(FS.copy_disk(513))
            for i,g in enumerate(guests):assert g.run(lookup[i]['native_runtime_malloc'],[0x8000])[0]
        one('native_resource_CopyFile',[F.WIN,F.DATA,F.DATA+600,F.DATA+1200,F.DATA+1800],'real-large-buffer-OOM',
            [(F.DATA,b'A:\\\0'),(F.DATA+600,b'COPY.TXT\0'),(F.DATA+1200,b'A:\\\0'),(F.DATA+1800,b'FIRST.TXT\0')],regions,setup=oom_setup)
    elif phase=='walk':
        regions=[(F.BASE,F.SIZE),(F.G,F.GS),(F.K,F.KS),(0x2307000,0x1000),(HEAP,HEAP_SIZE)]+FS.REGIONS
        def setup(disk=None,status=None):FS.initialize_fs(guests,disk,status)
        for path in [b'A:\\',b'A:\\DIR',b'A:\\MISSING']:
            one('native_resource_ScanDirectoryCounts',[F.WIN,F.DATA,F.DATA+800,F.DATA+804],'count-tree-'+path.hex(),
                [(F.DATA,path+b'\0'),(F.DATA+800,F.w(0xabcdef01)+F.w(0x12345678))],regions,setup=setup)
        one('native_resource_ScanDirectoryCounts',[F.WIN,F.DATA,F.DATA+800,F.DATA+800],'count-tree-output-alias',
                [(F.DATA,b'A:\\\0'),(F.DATA+800,F.w(0xabcdef01))],regions,setup=setup)
        for path in [b'A:\\DIR',b'A:\\MISSING']:
            one('native_resource_DeleteDirectory',[F.WIN,F.DATA],'delete-tree-'+path.hex(),
                [(F.DATA,path+b'\0')],regions,setup=setup)
        for depth in [1,3,8]:
            for name,args in [('native_resource_ScanDirectoryCounts',[F.WIN,F.DATA,F.DATA+800,F.DATA+804]),('native_resource_DeleteDirectory',[F.WIN,F.DATA])]:
                one(name,args,'nested-'+str(depth)+'-'+name,[(F.DATA,b'A:\\DIR\0')],regions,setup=lambda depth=depth:setup(FS.nested_disk(depth)))
        for status in [{('read',1):-1},{('write',1):-1},{('write',2):-1}]:
            one('native_resource_DeleteDirectory',[F.WIN,F.DATA],'delete-partial-media-'+str(status),
                [(F.DATA,b'A:\\DIR\0')],regions,setup=lambda status=status:setup(status=status))
    elif phase=='selection':
        import resource_gui_runtime as GUI
        regions=[(F.BASE,F.SIZE),(F.G,F.GS),(F.K,F.KS),(0x2307000,0x1000),(0x2380000,16),(HEAP,HEAP_SIZE)]+FS.REGIONS
        def setup(text=b'FIRST.TXT',confirm=6):
            FS.initialize_fs(guests)
            for g in guests:
                g.remote.write(F.CHILD+116,F.w(GUI.EXTERNAL_LIST));g.remote.write(F.SIB+116,F.w(GUI.EXTERNAL_EDIT))
                g.remote.write(0x2307790,F.w(F.CHILD));g.remote.write(0x2307fa4,F.w(F.SIB))
                g._widget(F.CHILD,'listbox')['items'].append(text)
                g.handlers[0x202a60a]=lambda r,v,confirm=confirm:(confirm,{'backend':'MessageBox','arguments':list(v[6:10]),'reply':confirm})
        for name in [None,b'FIRST.TXT',b'[DIR]',b'..']:
            one('native_resource_Navigate',[F.WIN,0 if name is None else F.DATA],'navigate-'+str(name),
                [(F.DATA,(name or b'')+b'\0'),(0x23072dc,b'A:\\\0')],regions,setup=setup)
        one('native_resource_Navigate',[F.WIN,F.DATA],'navigate-parent-history',
                [(F.DATA,b'..\0'),(0x23072dc,b'A:\\DIR\\\0'),(0x2307d44,F.w(1)),(0x2307c54,F.w(2))],regions,setup=setup)
        for text in [b'..',b'[DIR]',b'FIRST.TXT',b'MISSING.TXT']:
            one('native_resource_DeleteSelection',[F.WIN],'delete-selection-'+text.hex(),[(0x23072dc,b'A:\\\0')],regions,setup=lambda text=text:setup(text))
        for text in [b'..',b'[DIR]',b'FIRST.TXT',b'MISSING.TXT']:
            one('native_resource_RenameSelection',[F.WIN],'rename-selection-cancel-'+text.hex(),[(0x23072dc,b'A:\\\0')],regions,setup=lambda text=text:setup(text,7))
        for text in [b'RENAMED.TXT',b'GBK\xd6\xd0.TXT']:
            def rename_setup(text=text):
                setup()
                for g in guests:g.message_input([[(0x10,28,0)]],edit_text=text)
            one('native_resource_RenameSelection',[F.WIN],'rename-natural-FAT-commit-'+text.hex(),[(0x23072dc,b'A:\\\0')],regions,setup=rename_setup)
        for src,name,dest in [(b'',b'',b'A:\\'),(b'A:\\',b'MISSING.TXT',b'A:\\'),(b'A:\\',b'FIRST.TXT',b'A:\\'),
                (b'A:\\DIR\\',b'INNER.TXT',b'A:\\'),(b'A:\\',b'FIRST.TXT',b'A:\\DIR\\')]:
            one('native_resource_PasteSelection',[F.WIN],'paste-'+str((src,name,dest)),
                [(0x23079ec,src+b'\0'),(0x2307794,name+b'\0'),(0x23072dc,dest+b'\0')],regions,setup=setup)
    elif phase=='loops':
        regions=[(F.BASE,F.SIZE),(F.G,F.GS),(F.K,F.KS),(0x2307000,0x1000),(0x2380000,16),(HEAP,HEAP_SIZE)]+FS.REGIONS
        def setup():
            FS.initialize_fs(guests)
            for g in guests:g.message_input([[(0x66,0,0)]])
        for name,args in [('native_resource_manager',[F.PARENT]),('native_resource_RunRenameWindow',[]),('native_resource_RunPropertiesWindow',[])]:
            one(name,args,'natural-create-dispatch-close-'+name,[(0x2307d48,b'FIRST.TXT\0'),(0x2307538,b'FIRST.TXT\0'),(0x23072dc,b'A:\\\0')],regions,setup=setup)
    elif phase=='dialogs':
        regions=[(F.BASE,F.SIZE),(F.G,F.GS),(F.K,F.KS),(0x2307000,0x1000),(0x2380000,16),(HEAP,HEAP_SIZE)]+FS.REGIONS
        def setup(disk=None,messages=None,text=None,confirm=6):
            FS.initialize_fs(guests,disk)
            for g in guests:
                g.message_input([messages or[(0x66,0,0)]],edit_text=text)
                g.handlers[0x202a60a]=lambda r,v,confirm=confirm:(confirm,{'backend':'MessageBox','arguments':list(v[6:10]),'reply':confirm})
        for name in [b'FIRST.TXT',b'A'*90,b'A'*91,b'A'*92,b'A'*100+b'.TXT',b'A'*89+b'\x81\x40'+b'.TX',b'\x81\x40'*60+b'.X']:
            one('native_resource_RunRenameWindow',[],'rename-trim-'+name.hex(),
                [(0x2307d48,name+b'\0'),(0x2307538,name+b'\0'),(0x23072dc,b'A:\\\0')],regions,setup=setup)
        for text,confirm in [(b'NEW.TXT',6),(b'NEW.TXT',7),(b'BAD/NAME',6),(b'BAD\\NAME',6),(b'BAD:NAME',6),(b'[BAD]',6),(b'GBK\x81\x40.TXT',6),(b'',6)]:
            one('native_resource_RunRenameWindow',[],'rename-user-input-'+text.hex()+'-'+str(confirm),
                [(0x2307d48,b'FIRST.TXT\0'),(0x2307538,b'FIRST.TXT\0'),(0x23072dc,b'A:\\\0')],regions,
                setup=lambda text=text,confirm=confirm:setup(messages=[(0x120,101|(0x300<<16),0),(0x10,28,0)],text=text,confirm=confirm))
        for size in [0,1,1023,1024,1048575,1048576,0x7fffffff,0x80000000,0xffffffff]:
            disk=FS.disk_image([FS.short(b'FIRST   TXT',32,4,size)])
            one('native_resource_RunPropertiesWindow',[],'properties-size-'+str(size),
                [(0x2307538,b'FIRST.TXT\0'),(0x23072dc,b'A:\\\0')],regions,setup=lambda disk=disk:setup(disk))
        one('native_resource_RunPropertiesWindow',[],'properties-directory',
                [(0x2307538,b'[DIR]\0'),(0x23072dc,b'A:\\\0')],regions,setup=setup)
    elif phase=='registry':
        meta=json.loads((H/'SDK-type-validation.json').read_text());O=Path(json.loads((H/'outputs.json').read_text())['output'])
        binary=(O/'SDK/probe.bin').read_bytes();assert hashlib.sha256(binary).hexdigest()==meta['binary_sha256']
        dispatch={n:int(a,16)for n,a in meta['symbols'].items()}
        slots=[(0x2000950,'native_user_CopyLoginInfo'),(0x20009dc,'native_resource_ResetAutoPowerCountdown'),
            (0x20009e4,'native_resource_ResetBacklightCountdown'),(0x2000a08,'native_resource_HasPermission'),
            (0x2000a20,'native_resource_SetStandbyEnabled'),(0x21e8a0c,'native_resource_manager')]
        edits=[]
        try:
            for i,g in enumerate(guests):
                g.remote.write(int(meta['address'],16),binary)
                for slot,name in slots:
                    old=g.remote.read(slot,4);assert old==F.w(lookup[0][name]),(hex(slot),name,old.hex())
                    if i:g.remote.write(slot,F.w(lookup[i][name]));edits.append((g,slot,old))
                g.void_entries|={dispatch[n]for n in ['resource_probe_timer','resource_probe_LED','resource_probe_standby']}
            for name,probe,args in [('native_resource_HasPermission','resource_probe_permission',[0x2000324]),
                ('native_resource_ResetAutoPowerCountdown','resource_probe_timer',[0x2000324]),
                ('native_resource_ResetBacklightCountdown','resource_probe_LED',[0x2000324]),
                ('native_resource_SetStandbyEnabled','resource_probe_standby',[0x2000324,0xffffffff])]:
                one(name,args,'actual-full-SDK-ROM-table-'+name,regions=[(0x2380000,16)],entry=dispatch[probe])
            def setup():
                FS.initialize_fs(guests)
                for g in guests:g.message_input([[(0x66,0,0)]])
            one('native_resource_manager',[0x21e8a0c,F.PARENT],'actual-SDK-PFUN-ROM-AppEntry15',regions=[(F.BASE,F.SIZE),(F.G,F.GS),(0x2307000,0x1000),(HEAP,HEAP_SIZE)]+FS.REGIONS,
                setup=setup,entry=dispatch['resource_probe_app'])
        finally:
            for g,slot,old in reversed(edits):g.remote.write(slot,old)
            for g in guests:g.void_entries-={dispatch[n]for n in ['resource_probe_timer','resource_probe_LED','resource_probe_standby']}
    else:raise ValueError(phase)
    with gzip.open(out/'cases.json.gz','wt',encoding='utf8')as f:json.dump(records,f)
    report={'result':'PASS','cases':len(records),'per_function':dict(counts),'records_sha256':hashlib.sha256((out/'cases.json.gz').read_bytes()).hexdigest(),
        'scope':'Actual original/linked/moved functions; saved R0..3/R15/SP, declared returns, exact named output RAM and boundary events; no NAND/device.'}
    (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n');return report

def main():
    global FILTER
    p=argparse.ArgumentParser();p.add_argument('--phase',default='pure');p.add_argument('--filter');p.add_argument('--diagnose',action='store_true');a=p.parse_args();FILTER=a.filter
    O=Path(json.loads((H/'outputs.json').read_text())['output']);out=O/('oracle-'+a.phase+('-focused'if FILTER else''));out.mkdir(exist_ok=True)
    spec=json.loads((H/'private-profile.json').read_text());original={f['name']:int(f['start'],16)for f in spec['functions']}
    guests=[];adapters=[];lookup=[original]
    try:
        guests.append(OracleGuest(config.SOURCE,out,'original',qemu_args=REQUIRED_GUEST_QEMU_ARGS))
        for label in ['linked','moved']:
            folder=O/label;m=json.loads((folder/'C-probe.json').read_text());g=OracleGuest(config.SOURCE,out,label,qemu_args=REQUIRED_GUEST_QEMU_ARGS)
            guests.append(g);g.remote.write(int(m['address'],16),(folder/'C-probe.bin').read_bytes());lookup.append({n:int(v,16)for n,v in m['symbols'].items()})
        for i,g in enumerate(guests):adapters.append(ResourceGuest(g,lookup[i],original,spec,i))
        if a.diagnose:
            for i,g in enumerate(adapters):
                for name in ['native_resource_ScanDirectoryCounts','native_runtime_malloc','native_runtime_free','native_fs_chdir','native_fs_findfirst','native_fs_findnext']:
                    def observe(r,v,name=name,g=g):
                        entry={'observe':'diagnose-'+name,'args':v[6:10]}
                        if name in ['native_fs_chdir','native_fs_findfirst']:entry['path']=g.cstring(v[6]).hex()
                        return entry
                    g.observers[lookup[i][name]]=observe
        with actual_RTC_bridges(adapters,lookup,out),actual_native_GDI_C_calls(adapters,lookup,out):
            if a.phase=='safety':
                from test_resource_safety import exercise as safety
                report=safety(adapters,lookup,out);print(report['result'],flush=True)
            else:print(json.dumps(exercise(adapters,lookup,out,a.phase)),flush=True)
    except Exception:
        (out/'failure.txt').write_text(traceback.format_exc())
        (out/'timeout-observations.json').write_text(json.dumps([getattr(g,'timeout_observation',None)for g in adapters],indent=2)+'\n');raise
    finally:
        for g in adapters:g.close()
        for g in guests:g.close()
if __name__=='__main__':main()
