"""Private connection actions, real ROS producer and GUI/FS consumers."""
from pathlib import Path
import collections,gzip,hashlib,json,struct
from gui_lifecycle_cases import initialize,snapshot,HEAP,INPUT,OUTPUT,U,W
from gui_lifecycle_natural import active_gui
from gui_event_cases import prepare_flag,mailbox_address,flag_address
import alarm_service_fs_fixture as FS
FAMILY=('native_gui_connection_ProcessPacket','native_gui_connection_EnableInputInterrupts','native_gui_connection_DisableInputInterrupts','native_gui_connection_MaskTouchTransition','native_gui_connection_EnableTimerSource','native_gui_connection_DisableTimerSource')
ACCESS=('native_launcher_RefreshBuiltinAccess','native_launcher_ClearAllResourceCaches')+tuple('native_launcher_ClearResourceCache'+str(i)for i in range(10))
CACHE_BASES=(0x23808fc,0x2387ef4,0x2390880,0x2388eec,0x2389ee4,0x238f888,0x238aee4,0x238bedc,0x238ced4,0x238decc)
MMIO=(0x40164,0x40270,0x40275,0x40277,0x40280,0x40283,0x40285,0x40287,0x48196)
PACKET=INPUT+0x800;CREATE=INPUT+0x400;MSG=OUTPUT

def connection_disk():
    # Valid A:\\system\\program directory and one ordinary .exe resource.
    # Names are the exact GBK short names consumed by the immutable pattern.
    disk=FS.disk_image(file=False);disk[20]=FS.fat12({2:0xfff,3:0xfff,7:0xfff,8:9,9:10,10:11,11:0xfff})
    system=FS.short(b'.          ',16,2,0)+FS.short(b'..         ',16,0,0)+FS.short(b'\xc5\xe4\xd6\xc3       ',16,3,0)+FS.short(b'\xb3\xcc\xd0\xf2       ',16,7,0)
    disk[42]=system+bytes(512-len(system))
    program=FS.short(b'.          ',16,7,0)+FS.short(b'..         ',16,2,0)+FS.short(b'DEMO    EXE',32,8,784)
    disk[47]=program+bytes(512-len(program));resource=bytearray(2048);resource[12:16]=bytes.fromhex('ccfdcbb5');resource[176:181]=b'Conn\0';struct.pack_into('<II',resource,136,256,528);resource[256:784]=bytes((j*13+7)&255 for j in range(528))
    for j in range(4):disk[48+j]=bytes(resource[j*512:j*512+512])
    return disk

def resource_disk(g,mode,game):
    disk=connection_disk();fat={2:0xfff,3:0xfff,7:0xfff,8:9,9:10,10:11,11:0xfff,20:0xfff}
    system=FS.short(b'.          ',16,2,0)+FS.short(b'..         ',16,0,0)+FS.short(b'\xc5\xe4\xd6\xc3       ',16,3,0)+FS.short(b'\xb3\xcc\xd0\xf2       ',16,7,0)+FS.short(b'\xca\xfd\xbe\xdd       ',16,20,0)
    disk[42]=system+bytes(512-len(system));directory=FS.short(b'.          ',16,20,0)+FS.short(b'..         ',16,2,0)
    paths=[];headers=[]
    for index in range(10):
        p=U(g.remote,0x2387b70+index*4);h=U(g.remote,0x2387be8+index*4)
        path=g.remote.read(p,100).split(b'\0')[0];header=g.remote.read(h,32).split(b'\0')[0];paths.append(path.hex());headers.append(header.hex())
        assert path.startswith(bytes.fromhex('413a5ccfb5cdb35ccafdbedd5c'))and len(header)<=8
        if mode=='none'or isinstance(mode,int)and mode!=index:continue
        stem,ext=path.rsplit(b'\\',1)[1].rsplit(b'.',1);assert len(stem)<=8 and len(ext)<=3
        cluster=21+index;fat[cluster]=0xfff;directory+=FS.short(stem.upper().ljust(8,b' ')+ext.upper().ljust(3,b' '),32,cluster,128)
        content=bytearray(512);value=b'wrong'if mode=='mismatch'else header;content[28:28+len(value)+1]=value+b'\0';disk[42+cluster-2]=bytes(content)
    if game:
        directory+=FS.short(b'HZK_LIB BIN',32,31,1);fat[31]=0xfff;disk[71]=bytes(512)
    assert len(directory)<=512;disk[60]=directory+bytes(512-len(directory));disk[20]=FS.fat12(fat)
    return disk,{'paths_from_exact_Data1':paths,'header_names_from_exact_Data1':headers,'ordinary_mode':mode,'game_file_present':game}

def fs_snapshot(g):
    value=FS.snapshot(g);value['block_events']=g.remote.qualified_physical_events();return value

def exercise(gs,lookup,out,spec,traces):
    out=Path(out);records=[];counts=collections.Counter();raw=[]
    def compare(subject,label,action):
        values=[]
        for i,g in enumerate(gs):
            n=lookup[i];initialize(g,n,spec,i);result,windows,extra=action(g,n,i)
            memory=snapshot(g,n,spec);heap=bytearray.fromhex(memory['private_heap']);identities=[]
            for window in windows:
                at=window+116;actual=U(g.remote,at);assert actual==n['native_gui_DefaultMainWinProc']
                struct.pack_into('<I',heap,at-HEAP,lookup[0]['native_gui_DefaultMainWinProc'])
                identities.append({'field':hex(at),'actual':hex(actual),'original':hex(lookup[0]['native_gui_DefaultMainWinProc']),'producer':'actual BuildWindow/CreateMainWindow callback116'})
            memory['private_heap']=heap.hex();memory['GUI_globals']=g.remote.normalize(0x2292500,bytes.fromhex(memory['GUI_globals'])).hex()
            value={'result':result,'memory':memory,'extra':extra,'MMIO':[g.remote.read(at,1).hex()for at in MMIO],'connection_state':g.remote.read(0x2268200,7).hex()+g.remote.read(0x238f168,5).hex(),'pixels':g.remote.read(0x3c0000,19200).hex()}
            values.append(value);raw.append({'label':label,'implementation':i,'value':value,'window_callback_identities':identities})
        with gzip.open(out/'raw-three-way.json.gz','wt',encoding='utf8')as stream:json.dump(raw,stream)
        if values[1:]!=values[:1]*2:
            (out/'first-difference.json').write_text(json.dumps({'subject':subject,'label':label,'values':values},indent=2)+'\n');raise AssertionError(label+' differs')
        records.append({'function':subject,'label':label,'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()});counts[subject]+=1
        print('GUI_CONNECTION_PASS',len(records),label,flush=True)
    for name in FAMILY[1:]:
        for pattern in(0,1,2,12,16,0x55,0xaa,0xff):
            def leaf(g,n,i,name=name,pattern=pattern):
                for at in MMIO:g.remote.write(at,bytes([pattern]))
                g.remote.write(0x22681f4,bytes([pattern,pattern^0x57,pattern^0xa9]))
                trace=traces[i];assert trace.leaf is None
                trace.leaf=(n[name],name);trace.leaf_transitions=[]
                try:result=g.run(n[name],[])
                finally:trace.leaf=None
                return result,[],{'ordered_changed_MMIO_bytes':trace.leaf_transitions,'keyboard_bytes':g.remote.read(0x22681f4,3).hex()}
            compare(name,'actual-MMIO-ordered-'+name.rsplit('_',1)[-1]+'-'+str(pattern),leaf)
    for major,minor in((0,3),(1,3),(2,3),(4,3),(255,3),(3,0),(3,1),(3,2),(3,5),(3,255)):
        def ignored(g,n,i,major=major,minor=minor):
            data=bytes((17*j+9)&255 for j in range(8))+bytes([major,minor,0x6b,0x97]);g.remote.write(PACKET,data)
            before=g.remote.read(0x2268200,7)+g.remote.read(0x238f168,5)
            result=g.run(n[FAMILY[0]],[PACKET]);assert g.remote.read(PACKET,12)==data
            assert g.remote.read(0x2268200,7)+g.remote.read(0x238f168,5)==before
            return result,[],{'packet_unchanged':data.hex()}
        compare(FAMILY[0],f'ignored-major{major}-minor{minor}',ignored)
    for index,subject in enumerate(ACCESS[2:]):
        def clear(g,n,i,index=index,subject=subject):
            base=CACHE_BASES[index];g.remote.write(base-1,bytes([0x71+index])+bytes([0xb3])*4080+bytes([0x91+index]))
            result=g.run(n[subject],[]);assert g.remote.read(base-1,4082)==bytes([0x71+index])+bytes(4080)+bytes([0x91+index])
            return result,[],{'cache_index':index,'bounded_destination':hex(base),'exact_bytes_zeroed':4080,'outside_bytes_preserved':True}
        compare(subject,'actual-six-memset-cache'+str(index),clear)
    def clear_all(g,n,i):
        for index,base in enumerate(CACHE_BASES):g.remote.write(base,bytes([0x51+index])*4080)
        result=g.run(n[ACCESS[1]],[])
        assert all(g.remote.read(base,4080)==bytes(4080)for base in CACHE_BASES)
        return result,[],{'all_ten_original_cache_bodies':True,'total_bytes':40800}
    compare(ACCESS[1],'actual-all-ten-cache-bodies',clear_all)
    for mode in('none',*range(10),'all','mismatch'):
        for game in(False,True):
            def refresh(g,n,i,mode=mode,game=game):
                heap=g.remote.read(0x231a790,20);g.last_block_events=[];g.remote.begin_medium_case();disk,inputs=resource_disk(g,mode,game);FS.mount(g,n,disk);g.remote.write(0x231a790,heap)
                for base in CACHE_BASES:g.remote.write(base,bytes([0xc7])*4080)
                result=g.run(n[ACCESS[0]],[]);expected=0xc00|(1<<mode if isinstance(mode,int)else 0x3ff if mode=='all'else 0)
                assert result[0]==expected and U(g.remote,0x2387bb8)==expected and g.remote.read(0x2387bbc,1)==bytes([0 if game else 1])
                assert all(g.remote.read(base,4080)==bytes(4080)for base in CACHE_BASES)
                return result,[],{'actual_FAT_input':inputs,'expected_mask':expected,'FS':fs_snapshot(g),'all_ten_cache_bodies_zeroed':True}
            compare(ACCESS[0],'actual-FAT-resource-'+str(mode)+'-game'+str(int(game)),refresh)
    def real_window(g,n,i,label):
        active_gui(g,n,i,spec,out,label)
        g.run(n['native_time_BuildWindow'],[CREATE,n['native_gui_DefaultMainWinProc'],0x2230fa0,0,0]);assert U(g.remote,CREATE+24)==n['native_gui_DefaultMainWinProc']
        g.remote.write(CREATE,W(0x10000000));window=g.run(n['native_gui_CreateMainWindow'],[CREATE])[0];assert window not in(0,0xffffffff)
        assert U(g.remote,window+116)==n['native_gui_DefaultMainWinProc']
        q=g.run(n['native_gui_internal_MessageQueue'],[window])[0];idle=U(g.remote,q+12)
        assert idle==n['native_gui_lifecycle_AcquireEvents']
        assert g.run(n['native_gui_internal_CleanupQueue'],[q])[0]==0 and g.run(n['native_gui_internal_InitQueue'],[q,16])[0]==1
        assert U(g.remote,q+12)==idle
        g.remote.write(0x23807a4,W(window));g.remote.write(0x238066c,W(window));return window,q
    for natural in(False,True):
        for minor in(3,4):
            label=('actual-USB-ROS-event-'if natural else'actual-GUI-FAT-direct-')+('connect'if minor==3 else'disconnect')
            def consume(g,n,i,natural=natural,minor=minor,label=label):
                window,q=real_window(g,n,i,label)
                heap=g.remote.read(0x231a790,20);g.last_block_events=[];g.remote.begin_medium_case();FS.mount(g,n,connection_disk());g.remote.write(0x231a790,heap)
                g.remote.write(0x2268200,b'\xa7\x95\x62\x31\x48\x59\x6a')
                g.remote.write(0x23807f8,W(1 if natural else 0))
                data=b'\x16\x27\x38\x49\x5a\x6b\x7c\x8d'+bytes([3,minor])
                if natural:
                    # An ABI-correct initially empty mailbox is the boot input;
                    # message linkage/flagging/receive are actual C providers.
                    mailbox=mailbox_address(g,spec);g.remote.write(mailbox,W(mailbox,mailbox,0));prepare_flag(g,n,spec,0)
                    g.remote.write(PACKET,W(0)+data+b'\xa5\x5a')
                    assert g.run(n['native_usb_system_notify'],[1,PACKET])[0]==0
                    assert U(g.remote,mailbox+8)==PACKET,('ROS mailbox message',hex(U(g.remote,mailbox+8)),hex(PACKET))
                    # native_ros_sync event ABI: link[2] then pattern at +8; +16 is mode.
                    assert U(g.remote,flag_address(g,spec)+8)&0x1000,('ROS flag pattern',g.remote.read(flag_address(g,spec),20).hex())
                    result=g.run(n['native_gui_ial_WaitEvent'],[1]);assert result[0]==1 and U(g.remote,mailbox+8)==0
                else:
                    g.remote.write(PACKET,data+b'\xa5\x5a');result=g.run(n[FAMILY[0]],[PACKET])
                assert g.remote.read(0x2268201,1)==b'\0'
                assert U(g.remote,0x238f168)==(1 if minor==3 else 0)
                if minor==3:assert g.remote.read(0x2268204,3)==b'\xa7\x01\x01'
                else:
                    assert U(g.remote,0x22e2ed8)==1 and g.remote.read(0x22a6de8,5)==b'Conn\0'
                    assert g.remote.read(0x22a6de8+292,528)==bytes((j*13+7)&255 for j in range(528))
                # Consume the actual PostMessage ring via the full C poller.
                messages=[]
                while U(g.remote,q+24)!=U(g.remote,q+28):
                    assert len(messages)<4
                    assert g.run(n['native_gui_internal_PollMessage'],[MSG,window])[0]==1
                    message=list(struct.unpack('<7I',g.remote.read(MSG,28)));messages.append(message)
                    g.run(n['native_gui_DispatchMessage'],[MSG])
                assert any(v[:4]==[window,0x831 if minor==3 else 0x832,0,0]for v in messages)
                assert g.remote.read(0x238f16c,1)==bytes([1 if minor==3 else 0])
                queue=bytearray(g.remote.read(q,164));assert struct.unpack_from('<I',queue,12)[0]==n['native_gui_lifecycle_AcquireEvents']
                struct.pack_into('<I',queue,12,lookup[0]['native_gui_lifecycle_AcquireEvents'])
                return result,[window],{'actual_GUI_messages':messages,'queue':queue.hex(),'queue_wait_proc_exact_identity':'InitGUI -> native_gui_lifecycle_AcquireEvents','FS':fs_snapshot(g),'downloaded_counts':g.remote.read(0x22e2ed8,40).hex(),'USB_message_via_actual_ROS':natural}
            compare('native_gui_ial_WaitEvent'if natural else FAMILY[0],label,consume)
    assert len(records)==91
    return records,counts
