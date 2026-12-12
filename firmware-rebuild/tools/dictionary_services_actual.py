"""Additional actual state/FS/typed method cases, never ordinary result hooks.

This domain tests file existence and dispatch. Empty synthetic dictionary
files do not prove a valid dictionary archive or successful word lookup.
Raw physical transfer observations remain separate, without broad masking.
"""
import hashlib,json,struct
from test_dictionary_apps_actual import W,U,TEXT,STATE

PATHS=(0x2206bd8,0x22340a0,0x2206c8c,0x2206cec,0x2206ccc,0x21e8f68,0x2206b98,0x2206cac,0x2206bb8,0x22340c0)
TYPES=(0,0,0,0,1,1,0,1,1,1)
OUTPUT=TEXT+0x400

def exercise(g,n,watch,out,implementation,app):
    rows=[]
    def run(name,args):
        result,events=g.run(n[name],args);assert not events,(name,events)
        return result
    def cstr(at):return watch.read(at,520).split(b'\0',1)[0]
    paths=[cstr(a)for a in PATHS]
    watch.write(TEXT,b'dictionary service error-message probe\0');watch.write(STATE,bytes(32))
    previous=g.run(app['dictionary_app_test_install'],[])[0]
    result=run('native_dictionary_ErrorMessage',[TEXT])
    rows.append(dict(label='actual-error-message-and-normal-idle-close',result=result))
    watch.write(0x2293144,W(previous))
    # Freshly mounted FAT has no data directory or dictionary files. All ten
    # methods perform actual recovered C access/path/FAT/cache operations.
    for i in range(10):
        watch.write(OUTPUT,b'\xa5'*8);watch.write(0x2386d80,b'\x6b'*520)
        result=run('native_dictionary_OpenBuiltin'+str(i),[0x89abcdef,OUTPUT])
        assert result==255 and watch.read(OUTPUT,8)==b'\xa5'*8
        assert watch.read(0x2386d80,520)==b'\x6b'*520
        watch.write(0x238739b,b'\x5a');watch.write(0x2387494,b'\x39')
        dispatch=run('native_dictionary_OpenSource',[0x89abcdef,TEXT,i])
        assert dispatch==255 and watch.read(0x2387494,1)==b'\xff'and watch.read(0x238739b,1)==b'\x5a'
        rows.append(dict(label='real-FAT-missing-builtin',index=i,result=result,dispatch_result=dispatch))
    # Create paths through the real filesystem API. Hardware sectors alone
    # are supplied; mkdir/fopen/fclose/access implementations all execute.
    for sector in range(43,80):g.fs_model.model['disk'].setdefault(sector,bytes(512))
    directory=paths[0].rsplit(b'\\',1)[0]
    watch.write(TEXT,directory+b'\0');assert run('native_fs_mkdir',[TEXT])==0
    watch.write(OUTPUT,b'wb\0')
    for i,path in enumerate(paths):
        watch.write(TEXT,path+b'\0')
        handle=run('native_fs_fopen',[TEXT,OUTPUT]);assert handle not in(0,0xffffffff)
        assert run('native_fs_fclose',[handle])==0
        assert run('native_fs_access',[TEXT,0])==0
        rows.append(dict(label='real-FAT-created-empty-file',index=i,access=0))
    for i,path in enumerate(paths):
        watch.write(OUTPUT,b'\xa5'*8);watch.write(0x2386d80,b'\x6b'*520)
        result=run('native_dictionary_OpenBuiltin'+str(i),[0x89abcdef,OUTPUT])
        assert result==8 and watch.read(OUTPUT,8)==bytes([TYPES[i]])+b'\xa5'*7
        assert cstr(0x2386d80)==path
        watch.write(0x238739b,b'\x5a');watch.write(0x2387494,b'\x39')
        dispatch=run('native_dictionary_OpenSource',[0x89abcdef,TEXT,i])
        assert dispatch==TYPES[i]and watch.read(0x2387494,1)==b'\x08'and watch.read(0x238739b,1)==bytes([TYPES[i]])
        rows.append(dict(label='real-FAT-existing-builtin',index=i,result=result,type=TYPES[i],path_hex=path.hex(),dispatch_result=dispatch))
    # State-only services, exercising real heap owners and idempotent cleanup.
    fields=(0x22e4394,0x22e37d4,0x2386b64,0x22e4420,0x22e441c)
    for at in fields:watch.write(at,W(0xa5a5a5a5))
    watch.write(0x2386b68,b'\xa5');run('native_dictionary_ResetViewState',[])
    assert all(U(watch,at)==0 for at in fields)and watch.read(0x2386b68,1)==b'\0'
    rows.append(dict(label='reset-view-state'))
    before=watch.read(0x231a790,20)
    pointer=run('native_runtime_malloc',[32]);assert pointer
    watch.write(0x22e4394,W(pointer));run('native_dictionary_ReleaseViewBuffer',[]);run('native_dictionary_ReleaseViewBuffer',[])
    assert U(watch,0x22e4394)==0 and watch.read(0x231a790,20)==before
    rows.append(dict(label='release-owned-view-buffer-twice'))
    for name,ptrs,file_at,path_at,size,clears in(
        ('native_dictionary_ReleaseBuffers',(0x2386944,0x2386948),0x2386b54,0x238694c,520,((0x22e30cc,128),(0x22e314c,128))),
        ('native_dictionary_ReleaseView',(0x22e4394,),0x2386b64,0x2386b6c,520,())):
        before=watch.read(0x231a790,20)
        watch.write(TEXT,paths[0]+b'\0');watch.write(OUTPUT,b'rb\0')
        handle=run('native_fs_fopen',[TEXT,OUTPUT]);assert handle not in(0,0xffffffff)
        watch.write(file_at,W(handle));watch.write(path_at,b'\xa5'*size)
        for at in ptrs:
            pointer=run('native_runtime_malloc',[32]);assert pointer;watch.write(at,W(pointer))
        for at,length in clears:watch.write(at,b'\xa5'*length)
        result=run(name,[])
        if name.endswith('ReleaseBuffers'):assert result==1
        assert U(watch,file_at)==0 and all(U(watch,at)==0 for at in ptrs)
        assert watch.read(path_at,size)==bytes(size)
        assert all(watch.read(at,length)==bytes(length)for at,length in clears)
        assert watch.read(0x231a790,20)==before
        rows.append(dict(label='real-stream-close-and-owned-release',function=name))
    # Three independent short-circuit states are safe without dictionary row
    # data. Success/lookup and the unrecovered row builder remain separate.
    for a,b,c in((0,0,0),(1,1,0),(1,0,0x12345678)):
        for at,value in((0x2387b34,a),(0x23874a4,b),(0x22e951c,c)):watch.write(at,W(value))
        assert run('native_dictionary_SearchInitialize',[])==1
        rows.append(dict(label='search-initialize-short-circuit',state=[a,b,c],result=1))
    watch.write(0x22e951c,W(0));watch.write(0x23874a4,W(0))
    # Keep all physical output pointers as originally observed. They are not
    # silently discarded or declared equal across different caller frames.
    (out/f'services-physical-events-{implementation}.json').write_text(json.dumps(g.physical_events,indent=2)+'\n',encoding='utf-8')
    (out/f'services-method-cases-{implementation}.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')
    return rows
