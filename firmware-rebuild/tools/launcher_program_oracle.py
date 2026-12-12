from launcher_flow_oracle_common import *
from launcher_flow_policy_oracle import address,args_at

class NativeNullWrite(Exception):pass

def header(**kw):
 raw=bytearray(256);raw[12:16]=kw.get('type',b'exe\0');raw[20:24]=w(kw.get('version',0x104));raw[28]=kw.get('attr',1)&255;raw[32:64]=kw.get('error',b'Newer system required\0').ljust(32,b'\0')[:32];raw[80:84]=w(kw.get('magic',0x12345678));raw[152:156]=w(kw.get('offset',256));return bytes(raw)

def exercise(gs,lookup,out):
 records=[];counts=collections.Counter();observations=[];chains=[];heap_observations=[]
 def one(name,label,cfg=None,argument=0,home=False,safety=None):
  cfg=cfg or{};blob=cfg.get('header',header());results=[];native_stopped=False
  for i,g in enumerate(gs):
   zero_inputs(g);r=g.remote;r.write(0x22e2f00,b'U'*256);r.write(0x238084c,w(0x2700000));r.write(0x2700000,bytes(256));r.write(0x22929c4,bytes(68));r.write(0x22a6c30,bytes(512));r.write(0x22a6c30,b'\x01');r.write(0x22a6c38,b'A:\\demo.exe\0');r.write(0x2380748,w(int(home)))
   if cfg.get('stack_seed'):r.write(STACK-0x3000,bytes([cfg['stack_seed']])*0x3000)
   opens=0;closed=[];reads=0;messages=0;handlers={}
   def fopen(r,v):
    nonlocal opens
    opens+=1;mode=r.read(v[7],8).split(b'\0',1)[0];path=r.read(v[6],64).split(b'\0',1)[0]
    assert path==b'A:\\demo.exe';assert mode==(b'rb'if opens==1 else b'rbf')
    fail=cfg.get('open_fail',0)==opens
    return 0 if fail else BASE+0x600+opens*0x80,{'kind':'fopen','path':path.hex(),'mode':mode.hex(),'stage':opens,'failure':fail}
   def allocate(r,v):
    assert v[6]==256
    return (0 if cfg.get('oom')else HEAP),{'kind':'malloc','bytes':v[6],'oom':bool(cfg.get('oom'))}
   def free(r,v):return 0,{'kind':'free','address':v[6],'header':r.read(v[6],256).hex()}
   def read(r,v):
    nonlocal reads
    reads+=1;dest,size,count,stream=v[6:10];assert size==1
    if reads<=2:
     assert count==256;assert dest==(HEAP if reads==1 else 0x22e2f00)
     got=cfg.get('first_got',256)if reads==1 else cfg.get('second_got',256);r.write(dest,blob[:got]);stage='validation'if reads==1 else'loader-header'
    else:
     assert reads==3 and count==0x100000 and dest==0x2700000
     r.write(dest,APP);got=cfg.get('payload_got',len(APP));stage='real-C-app-payload'
    return got,{'kind':'fread','stage':stage,'destination':dest,'size':size,'count':count,'stream':stream,'return':got}
   def close(r,v):closed.append(v[6]);return cfg.get('close_status',0),{'kind':'fclose','stream':v[6]}
   def seek(r,v):return cfg.get('seek_status',0),{'kind':'fseek','args':list(v[6:9])}
   def first(r,v):
    assert v[18]<v[8] and v[8]+544<=STACK
    status=cfg.get('find_status',0)
    if not status:r.write(v[8],bytes(18)+b'DEMO.EXE\0'+bytes(544-27))
    return status,{'kind':'findfirst','path':r.read(v[6],64).split(b'\0',1)[0].hex(),'attributes':v[7],'return':status}
   def findclose(r,v):return 0,{'kind':'findclose','record_sha256':sha(r.read(v[6],544))}
   def box(r,v):
    raw=r.read(v[7],256).split(b'\0',1)[0]
    if v[7]!=HEAP+32:assert v[18]<=v[7]<STACK and len(raw)<=32
    return 0,{'kind':'MessageBox','window':v[6],'text_hex':raw.hex(),'caption':r.read(v[8],32).split(b'\0',1)[0].hex(),'flags':v[9]}
   for n,f in [('native_fs_fopen',fopen),('native_runtime_malloc',allocate),('native_runtime_free',free),('native_fs_fread',read),('native_fs_fclose',close),('native_fs_fseek',seek),('native_fs_findfirst',first),('native_fs_findclose',findclose),('native_launcher_backend_MessageBox',box)]:handlers[address(lookup,i,n)]=f
   if cfg.get('oom')and i==0:
    def nullwrite(r,v):
     assert list(v[6:9])==[0,0,256];raise NativeNullWrite('native reached memset(0,0,256); complete original return not claimed')
    handlers[lookup[i]['native_runtime_memset']]=nullwrite
   if home:
    def ret(kind,n,value=0):
     def f(r,v):return value,{'kind':kind,'args':args_at(r,v,n)}
     return f
    for n,kind,arity,value in [('native_gui_ThrowAwayMessages','throw',1,0),('native_gui_ShowWindow','show',2,1),('native_launcher_backend_device_mode','device_mode',1,0),('native_settings_GetLanguage','GetLanguage',0,1),('native_gui_DefaultMainWinProc','default',4,0xdecafbad),('native_gui_MainWindowCleanup','cleanup',1,0),('native_gui_desk_FirstVisible','first',0,WIN),('native_gui_SetActiveWindow','activate',1,0),('native_launcher_select_category','category',3,0)]:handlers[address(lookup,i,n)]=ret(kind,arity,value)
    def chdir(r,v):return 0,{'kind':'chdir','path':r.read(v[6],32).split(b'\0',1)[0].hex()}
    handlers[lookup[i]['native_fs_chdir']]=chdir
    def create(r,v):
     raw=bytearray(r.read(v[6],52));assert struct.unpack_from('<I',raw,24)[0]==lookup[i]['native_launcher_daily_tip_proc'];struct.pack_into('<I',raw,24,lookup[0]['native_launcher_daily_tip_proc']);return WIN,{'kind':'daily-create','descriptor':raw.hex()}
    handlers[lookup[i]['native_gui_CreateMainWindow']]=create
    def get(r,v):
     nonlocal messages
     messages+=1;r.write(v[6],words(WIN,177,0,0,0,0,0));return int(messages==1),{'kind':'modal_get','window':v[7],'index':messages}
    handlers[lookup[i]['native_gui_GetMessage']]=get
    def message(kind):
     def f(r,v):return 0,{'kind':kind,'message':r.read(v[6],28).hex()}
     return f
    handlers[lookup[i]['native_gui_TranslateMessage']]=message('translate');handlers[lookup[i]['native_gui_DispatchMessage']]=message('dispatch')
   if home:
    heap_setup=prepare_policy_actual_heap(g,lookup[i]);trace_start=begin_actual_heap_queries(g,lookup[i])
   try:value,events=g.run(lookup[i][name],[WIN,0x7f6,0,argument]if home else([PATH,argument]if name=='native_launcher_run_file'else[PATH]if name=='native_launcher_validate_file'else[]),handlers)
   except NativeNullWrite:
    assert i==0 and safety=='oom';native_stopped=True;results.append({'native_reached_null_memset':True,'complete_return_not_claimed':True});continue
   heap_semantic=[]
   if home:
    heap_semantic,heap_trace=finish_actual_heap_queries(g,trace_start);heap_observations.append({'case':label,'implementation':i,'setup':heap_setup,'actual_entry_and_return_trace':heap_trace})
   results.append({'return':value,'actual_heap_queries':heap_semantic,'events':events,'arena':r.read(BASE,SIZE).hex(),'header':r.read(0x22e2f00,256).hex(),'K':r.read(K,KN).hex(),'GA':r.read(GA,GN).hex(),'selected':r.read(0x22a6c30,512).hex(),'app_input_slot':r.read(0x238084c,4).hex(),'actual_app_code':sha(r.read(0x2700000,len(APP))),'app_log':list(struct.unpack('<4I',r.read(APP_LOG,16)))})
   if not home:results[-1].pop('actual_heap_queries')
   if reads==3:
    assert results[-1]['app_log']==[argument&0xffffffff,0x12345678,struct.unpack_from('<I',blob,152)[0],1]
    assert results[-1]['header']=='00'*256
    if not home:assert value==((argument&0xffffffff)^0x5a827137)
   if cfg.get('second_got',256)!=256 and reads==2:assert len(closed)==1,'original second-header short-read stream leak retained'
  if safety:
   assert results[1]==results[2]
   if safety=='oom':assert native_stopped and results[1]['return']==0
   if safety=='unterminated header message':
    boxes=[[e for e in v['events']if e['kind']=='MessageBox']for v in results]
    assert all(len(b)==1 for b in boxes),boxes
    assert [len(bytes.fromhex(b[0]['text_hex']))for b in boxes]==[224,32,32]
    assert results[0]!=results[1],'safe finite text must differ from the factory unbounded read'
    assert all(v['return']==0 for v in results)
   observations.append({'function':name,'label':label,'classification':safety+' explicit safe C candidate; NOT ordinary equality','native_equals_C':results[0]==results[1],'results':results})
  else:
   digest=same(results,out,label,{'function':name,'cfg':{k:(v.hex()if isinstance(v,bytes)else v)for k,v in cfg.items()},'argument':argument})
   row={'function':name,'label':label,'digest':digest}
   if home:chains.append(row)
   else:records.append(row);counts[name]+=1
 for _ in [0]:one('native_launcher_os_version','os-version')
 for fail in [1]:one('native_launcher_validate_file','validation-open-failure',{'open_fail':fail})
 for got in [0,1,80,128,255,256]:one('native_launcher_validate_file','first-read-'+str(got),{'first_got':got})
 for magic in [0,0x12345678,0xffffffff]:
  for version in [0,0x103,0x104,0x105,0xffffffff]:
   for attr in [0,1,2,3,0x80,0xff]:one('native_launcher_validate_file',f'validate-{magic:x}-{version:x}-{attr}',{'header':header(magic=magic,version=version,attr=attr)})
 for kind in [b'exe\0',b'BAD\0',b'\xff\xff\xff\xff',b'\0\0\0\0']:one('native_launcher_validate_file','type-rewrite-'+kind.hex(),{'header':header(type=kind)})
 for fail in [1,2]:one('native_launcher_run_file','loader-open-failure-'+str(fail),{'open_fail':fail})
 for got in [0,1,127,255]:one('native_launcher_run_file','loader-short-second-header-'+str(got),{'second_got':got})
 for arg in [0,1,0x7fffffff,0x80000000,0xffffffff,0x76543210]:
  for offset in [0,256,0x80000000,0xffffffff]:one('native_launcher_run_file',f'actual-app-{arg:x}-{offset:x}',{'header':header(offset=offset)},arg)
 for seek in [0,-1]:
  for got in [0,1,len(APP),0xffffffff]:one('native_launcher_run_file',f'ignored-IO-status-{seek}-{got}',{'seek_status':seek,'payload_got':got},0x13789abc)
 for arg in [0,1,0x76543210,0xffffffff]:one('native_home_proc','Home-to-real-app-to-daily-modal-'+hex(arg),argument=arg,home=True)
 one('native_launcher_validate_file','safe-OOM',{'oom':True},safety='oom')
 bad=bytearray(header(version=0x105));bad[32:256]=b'N'*224;bad[80:84]=w(0x12345678)
 one('native_launcher_validate_file','safe-unterminated-error-text',{'header':bytes(bad)},safety='unterminated header message')
 one('native_launcher_run_file','safe-failed-findfirst-FF-init',{'open_fail':2,'find_status':1,'stack_seed':0xa5},safety='failed-findfirst uninitialized descriptor')
 (out/'actual-heap-observations.json').write_text(json.dumps(heap_observations,indent=2)+'\n')
 return {'result':'PASS','cases':records,'case_count':len(records),'per_function':dict(counts),'safe_observations':observations,'actual_C_payload_Home_modal_chains':chains}
