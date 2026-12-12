"""Additional valid-object direct entries and native allocation/filter edges."""
import struct
import file_dialog_oracle as O


def add_many_files(adapter):
    disk=adapter.fs_model.model['disk'];fat=bytearray(disk[20]);entries=[]
    for number in range(20):
        cluster=8+number;at=cluster*3//2;word=int.from_bytes(fat[at:at+2],'little')
        word=(word&15)|(0xfff<<4)if cluster&1 else(word&0xf000)|0xfff
        fat[at:at+2]=word.to_bytes(2,'little')
        entries.append(O.FS.short(('DIR%05d'%number).encode()+b'   ',16,cluster,0))
        disk[40+cluster]=O.FS.short(b'.          ',16,cluster,0)+O.FS.short(b'..         ',16,0,0)+bytes(448)
    for number in range(11):
        entries.append(O.FS.short(('FILE%04d'%number).encode()+b'TXT',32,5,12))
    assert len(entries)==31 and all(len(x)==32 for x in entries)
    raw=b''.join(entries)+bytes(32);disk[20]=bytes(fat);disk[40]=raw[:512];disk[41]=raw[512:]


def add_cases(case):
    def main_direct(a,window,which,v,call,send,child):
        assert which=='native_filedlg_MainProc'
        assert call(which,[window,0x829,0,0],v)==0
        call(which,[window,0x82a,0,0],v)
        assert call('native_filedlg_PrepareFilter',[O.FILTER],v)==0
        assert call('native_filedlg_ScanDirectory',[window,0x22f8048,2],v)==0
        # Native access("A:\\",0) rejects the root itself. A real file is
        # the success case; preserve the root result as its own native quirk.
        assert call('native_filedlg_AccessPath',[O.DIRECTORY],v)==0xffffffff
        a.remote.write(O.NAME,b'A:\\README.TXT\0')
        assert call('native_filedlg_AccessPath',[O.NAME],v)==0
        a.remote.write(O.NAME,b'A:\\MISSING.TXT\0')
        assert call('native_filedlg_AccessPath',[O.NAME],v)==0xffffffff
        packed=190<<16|10
        assert call('native_filedlg_HandlePointer',[window,1,0,packed],v)==0
        assert call('native_filedlg_HandlePointer',[window,2,0,packed],v)==0
    case('six-internal-direct-main-subjects',filter=b'*.txt|*.bda||',action=main_direct)

    def name_direct(a,window,which,v,call,send,child):
        assert which=='native_filedlg_NameProc'
        call(which,[window,0x7fd,0,0],v)
        call(which,[window,0x11,ord('A'),0],v)
    case('internal-direct-name-procedure',kind='name',action=name_direct)

    def exhausted(subject,leave):
        def action(a,window,which,v,call,send,child):
            box=child(0x67);edit=child(0x65);model=a.lists[box]
            first=O.F.u32(a.remote,0x22f8078);model['selection']=[first,first+1];model['current']=first
            a.edits[edit]=b'README.TXT'
            start,high,end,low,count=struct.unpack('<5I',a.remote.read(0x231a790,20))
            size=(low-end-8-leave)&~3;assert size>4096
            reserve=call('native_runtime_malloc',[size],v);assert reserve
            now=struct.unpack('<5I',a.remote.read(0x231a790,20));assert now[3]-now[2]==leave
            try:
                if subject=='sync':result=call('native_filedlg_SyncSelectedNames',[box,edit],v)
                elif subject=='scan':result=call('native_filedlg_ScanDirectory',[window,0x22f8048,0],v)
                else:result=call('native_filedlg_CommitSelection',[window,0x22f8048],v)
                assert result==0xfffffffe,(subject,leave,hex(result))
            finally:
                # Actual free on the reservation only; never reset live GUI heap.
                saved=set(a.void_entries);a.void_entries.add(a.lookup['native_runtime_free'])
                try:call('native_runtime_free',[reserve],v)
                finally:a.void_entries=saved
        return action
    case('sync-first-allocation-failure-real-exhaustion',action=exhausted('sync',0))
    case('sync-second-allocation-failure-real-exhaustion',action=exhausted('sync',32))
    case('scan-allocation-failure-real-exhaustion',action=exhausted('scan',0))
    case('commit-input-allocation-failure-real-exhaustion',action=exhausted('commit',0))
    case('real-FAT-20-directories-11-files-progress-animation',prepare=add_many_files)
    case('filter-table-50-segments-native-adjacent-alias',filter=b'*.txt|'*50+b'|')
    case('invalid-default-directory-mutates-info',directory=b'A:\\MISSING\\')
    case('null-filter-native-default',filter=None)
    for host in (0,0x12345678):case('host-ignored-'+hex(host),host=host)

    def parent_checked(a,window,which,v,call,send,child):
        send(1,0,190<<16|10);send(2,0,190<<16|10)
        rectangle=struct.unpack('<4I',a.remote.read(0x238ef98,16));x,y=rectangle[:2];packed=y<<16|x
        send(1,0,packed);send(2,0,packed)
    case('checked-mode-subdirectory-parent-navigation',directory=b'A:\\'+bytes.fromhex('cfb5cdb3')+b'\\',action=parent_checked)

    def nested_name(a,window,which,v,call,send,child):
        if which=='native_filedlg_NameProc':
            a.edits[child(0x66)]=b'nested';send(0x10,28);return True
        a.edits[child(0x65)]=b'nested';send(0x120,1<<16|0x65)
    case('main-edit-notification-nested-name-dialog',action=nested_name)
