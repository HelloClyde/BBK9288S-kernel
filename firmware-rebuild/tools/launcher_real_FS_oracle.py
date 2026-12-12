from launcher_flow_oracle_common import *
import fs_stream_oracle_common as fs
from test_runtime_fs_traversal import CacheGuestAdapter,BLOCK_READ,BLOCK_WRITE
from launcher_program_oracle import header,APP
from launcher_flow_policy_oracle import address,args_at

def setup_volume(g,lookup):
 r=g.remote;zero_inputs(g)
 r.write(fs.BASE,bytes(fs.SIZE));r.write(fs.HEAP,bytes([0x75])*fs.HEAP_SIZE)
 glob=bytearray(fs.GLOBALS_SIZE)
 def fix(at,data):glob[at-fs.GLOBALS:at-fs.GLOBALS+len(data)]=data
 fix(0x23088e4,bytes(400));fix(0x2308a74,bytes([2]));fix(0x2308a8c,w(200));fix(0x2308a9a,struct.pack('<H',2))
 fix(fs.SC,b''.join(fs.sector_record(0,0,p)for p in fs.SB));fix(fs.CC,b''.join(fs.cluster_record(0,0,p)for p in fs.CB));fix(fs.FC,b''.join(fs.sector_record(0,0,p)for p in fs.FB))
 for at,val in [(0x2308a76,1),(0x2308a78,10),(0x2308a7c,512),(0x2308a98,64),(0x2308aac,0xff8)]:fix(at,struct.pack('<H',val))
 for at,val in [(0x2308a84,20),(0x2308a88,30),(0x2308a90,100)]:fix(at,w(val))
 fix(0x2308a9c,bytes([1]));fix(fs.FAT_ERROR,w(0x12345678));r.write(fs.GLOBALS,glob)
 r.write(0x2308840,w(0));r.write(0x2391878,words(*fs.CWD))
 for at in fs.CWD:r.write(at,b'\\\0'+bytes(520))
 r.write(0x2268278,w(0));r.write(0x2319a00,bytes(0xb00));r.write(0x2319df8,w(fs.BASE+0xf100));r.write(fs.BASE+0xf100,bytes(0x100))
 for sem in [0x2319ed0,0x2319ef4]:r.write(sem,words(sem,sem)+bytes([1,1,0xa5,0x5a]))
 r.write(fs.READY,w(1));r.write(fs.THRESHOLDS,struct.pack('<3H',0xfff8,0xff8,0xfff8));r.write(0x238084c,w(0x2700000));r.write(0x22e2f00,b'U'*256);r.write(0x2700000,bytes(256));r.write(0x22e2ed8,bytes(40))
 value,events=g.run(lookup['native_heap_init'],[fs.HEAP+0x100,fs.HEAP+fs.HEAP_SIZE-0x100]);assert value==0 and events==[]
 payload=header(offset=256)+APP;directory=bytearray(512);directory[:11]=b'DEMO    EXE';directory[11]=32;struct.pack_into('<HHHI',directory,22,0x4a21,0x5822,4,len(payload))
 fat=bytearray(512);fat[:3]=bytes.fromhex('f0ffff');fat[6]=0xff;fat[7]=0x0f
 model={'disk':{20:bytes(fat),30:bytes(fat),200:bytes(directory),201:bytes(512),102:payload+bytes(512-len(payload))},'status':{},'partial':{},'counters':collections.Counter()}
 return model

class BlockModel:
 def __init__(self,g,model):self.remote=g.remote;self.model=model;self.events=[]
 def handler(self,r,v):
  n=len(self.events);value=CacheGuestAdapter.block(self,v);assert len(self.events)==n+1
  return value,self.events[-1]

def exercise(gs,lookup,out):
 records=[];diagnostic=[]
 for argument in [0,1,0x80000000,0x76543210,0xffffffff]:
  values=[];raw_tcb=[]
  for i,g in enumerate(gs):
   block=BlockModel(g,setup_volume(g,lookup[i]));handlers={BLOCK_READ:block.handler,BLOCK_WRITE:block.handler}
   value,events=g.run(lookup[i]['native_launcher_run_file'],[PATH,argument],handlers)
   r=g.remote;app_log=list(struct.unpack('<4I',r.read(APP_LOG,16)));assert value==argument^0x5a827137,(i,hex(value),hex(argument));assert app_log==[argument,0x12345678,256,1]
   assert r.read(0x2700000,len(APP))==APP and r.read(0x22e2f00,256)==bytes(256)
   values.append({'return':value,'events':events,'app_log':app_log,'loader_arena':r.read(BASE,SIZE).hex(),'header':r.read(0x22e2f00,256).hex(),'FS_arena':r.read(fs.BASE,fs.SIZE).hex(),'FS_heap':r.read(fs.HEAP,fs.HEAP_SIZE).hex(),'FS_heap_globals':r.read(fs.HEAP_GLOBALS,20).hex(),'FS_globals':r.read(fs.GLOBALS,fs.GLOBALS_SIZE).hex(),'current_TCB256_strict':r.read(fs.BASE+0xf100,0x100).hex(),'sem1':r.read(0x2319ed0,12).hex(),'sem4':r.read(0x2319ef4,12).hex(),'cwd':{hex(at):r.read(at,522).hex()for at in fs.CWD},'disk':{str(k):sha(v)for k,v in sorted(block.model['disk'].items())}})
   raw_tcb.append(r.read(fs.BASE+0xf100,0x100).hex())
  records.append({'function':'native_launcher_run_file','label':'real-FAT-cache-heap-ROS-C-app-'+hex(argument),'digest':same(values,out,'real-FS-'+hex(argument))})
  diffs=[[j for j,(a,b)in enumerate(zip(bytes.fromhex(raw_tcb[0]),bytes.fromhex(raw_tcb[n])))if a!=b]for n in [1,2]]
  diagnostic.append({'argument':hex(argument),'raw_TCB256_by_guest':raw_tcb,'TCB_differences':diffs,'not_part_of_equal_FILE_heap_cache_sem_disk_return_objects':True})
 return {'result':'PASS','cases':records,'case_count':len(records),'per_function':{'native_launcher_run_file':len(records)},'raw_TCB_diagnostic':diagnostic,'scope':'Five actual FAT12 file-open/read/seek/close, real C heap/cache/path/ROS bodies, loader and real56B C app; only physical block IO fixture. Small312B file, no file writes/RTC paths.'}

def exercise_home(gs,lookup,out):
 records=[];traces=[]
 watched=('native_home_proc','native_launcher_run_file','native_launcher_validate_file','native_fs_fopen','native_fs_fread','native_fs_fseek','native_fs_fclose','native_runtime_malloc','native_runtime_free','native_ros_twai_sem','native_ros_sig_sem','native_settings_GetLanguage','native_launcher_show_daily_tip','native_launcher_daily_tip_proc','native_gui_GetMessage','native_gui_TranslateMessage','native_gui_DispatchMessage','native_gui_PostQuitMessage')
 for argument in [0x76543210,0x80000000]:
  values=[];per_guest=[]
  for i,g in enumerate(gs):
   block=BlockModel(g,setup_volume(g,lookup[i]));r=g.remote
   r.write(0x22a6c30,bytes(512));r.write(0x22a6c30,bytes([1]));r.write(0x22a6c38,b'A:'+bytes([92])+b'demo.exe'+bytes(1));r.write(0x2380748,w(1));r.write(0x22f856c,bytes([1]));r.write(0x2380860,w(1));r.write(0x2380668,w(WIN));r.write(0x238066c,w(WIN));r.write(0x22929c4,bytes(68))
   desktop_queue=int(SPEC['bindings']['native_gui_desktop_queue_bytes'],16);r.write(desktop_queue,bytes(164))
   handlers={BLOCK_READ:block.handler,BLOCK_WRITE:block.handler}
   def ret(kind,n,value=0):
    def f(r,v):return value,{'kind':kind,'args':args_at(r,v,n)}
    return f
   for n,kind,arity,value in [('native_gui_ShowWindow','show',2,1),('native_launcher_backend_device_mode','device_mode',1,0),('native_gui_DefaultMainWinProc','default',4,0xdecafbad),('native_gui_MainWindowCleanup','cleanup',1,0),('native_gui_desk_FirstVisible','first',0,WIN),('native_gui_SetActiveWindow','activate',1,0),('native_launcher_select_category','category',3,0),('native_gui_DestroyMainWindow','destroy_window',1,1),('native_settings_SetLanguage','set_daily_setting',2,1)]:handlers[address(lookup,i,n)]=ret(kind,arity,value)
   def create(r,v):
    descriptor=bytearray(r.read(v[6],52));callback=struct.unpack_from('<I',descriptor,24)[0];assert callback==lookup[i]['native_launcher_daily_tip_proc'];struct.pack_into('<I',descriptor,24,lookup[0]['native_launcher_daily_tip_proc'])
    queue=BASE+0x2400;ring=BASE+0x2500
    r.write(WIN,w(0x110001));r.write(WIN+116,w(callback));r.write(WIN+220,w(queue));r.write(queue,words(0x40000000,0,0,0,ring,4,0,1)+bytes(132));r.write(ring,words(WIN,102,0,0,0,0,0))
    return WIN,{'kind':'create_daily_window','descriptor':descriptor.hex(),'queue_posted_close':True}
   handlers[lookup[i]['native_gui_CreateMainWindow']]=create
   g.actual_watches={lookup[i][n]:n for n in watched};g.body_trace=[];heap_start=begin_actual_heap_queries(g,lookup[i])
   try:value,events=g.run(lookup[i]['native_home_proc'],[WIN,0x7f6,0,argument],handlers)
   finally:g.actual_watches={};g.actual_event_watches={}
   heap_semantic,heap_trace=finish_actual_heap_queries(g,heap_start)
   assert value==0xdecafbad and list(struct.unpack('<4I',r.read(APP_LOG,16)))==[argument,0x12345678,256,1]
   assert r.read(0x22e2f00,256)==bytes(256);assert r.read(fs.CWD[0],2)==bytes([92,0]);assert struct.unpack('<I',r.read(0x2268278,4))[0]==0
   byname=collections.Counter(t['name']for t in g.body_trace);assert all(byname[n]>0 for n in watched),byname
   messages=[t for t in g.body_trace if t['name']=='native_gui_GetMessage'];assert[len(messages),*[t['return_R4']for t in messages]]==[2,1,0]
   assert struct.unpack_from('<I',bytes.fromhex(messages[0]['message_after']),4)[0]==102
   assert struct.unpack_from('<I',bytes.fromhex(messages[1]['message_after']),4)[0]==0x140
   arena=bytearray(r.read(BASE,SIZE));assert struct.unpack_from('<I',arena,WIN-BASE+116)[0]==lookup[i]['native_launcher_daily_tip_proc'];struct.pack_into('<I',arena,WIN-BASE+116,lookup[0]['native_launcher_daily_tip_proc'])
   values.append({'return':value,'events':events,'actual_heap_queries':heap_semantic,'loader_arena':arena.hex(),'app_code':sha(r.read(0x2700000,len(APP))),'FS_arena':r.read(fs.BASE,fs.SIZE).hex(),'FS_heap':r.read(fs.HEAP,fs.HEAP_SIZE).hex(),'FS_globals':r.read(fs.GLOBALS,fs.GLOBALS_SIZE).hex(),'FS_heap_globals':r.read(fs.HEAP_GLOBALS,20).hex(),'TCB256':r.read(fs.BASE+0xf100,256).hex(),'sem1':r.read(0x2319ed0,12).hex(),'sem4':r.read(0x2319ef4,12).hex(),'K':r.read(K,KN).hex(),'GA':r.read(GA,GN).hex(),'cwd0':r.read(fs.CWD[0],522).hex()})
   per_guest.append({'guest':i,'actual_body_counts':dict(byname),'raw_actual_entry_step_and_return_trace':g.body_trace,'only_comparison_function_pointer_identity':{'field':hex(WIN+116),'actual':hex(lookup[i]['native_launcher_daily_tip_proc']),'canonical_factory':hex(lookup[0]['native_launcher_daily_tip_proc'])}})
  records.append({'function':'native_home_proc','label':'actual-FS-app-return-real-GUI-queue-modal-'+hex(argument),'digest':same(values,out,'realHomeFS-'+hex(argument))});traces.append(per_guest)
 return {'result':'PASS','cases':records,'case_count':len(records),'actual_caller_chains':traces,'scope':'Real Home14 -> loader15 -> C FAT/cache/heap/ROS -> actual56B C app -> real chdirC/getterC -> daily-tip15 modal -> real GetMessage/Translate/Dispatch -> actual new daily proc close -> real PostQuit/GetMessage exit. Only physical block IO and explicit window create/destroy/cleanup/show/system-setting-write receivers; no file/heap/ROS/GetMessage/Dispatch/app result stubs.'}
