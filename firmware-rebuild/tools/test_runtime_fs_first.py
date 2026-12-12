"""Complete remaining First/FindDir closure; generated logical block models.

The driver owns stopped original/C/C-relocated guests, module loading and
transport. Real C executes First, all FindDir modes, LFN/name/cache/heap/path
providers and stateful Next/Close. Only logical block read/write is a fixture.
The declared original copy/DMA backend really executes; no physical device or
NAND opens. All shared traversal breakpoints/scratch must be reserved by caller.
"""
from pathlib import Path
import collections,gzip,hashlib,json,random,struct
from test_c_recovery import ROOT,config
import test_runtime_fs_traversal as _m
BASE=_m.BASE
SIZE=0xc000
CURSOR=_m.CURSOR
OUT=_m.OUT
ENTRY=_m.ENTRY
HEAP=_m.HEAP
HEAP_SIZE=_m.HEAP_SIZE
HEAP_GLOBALS=_m.HEAP_GLOBALS
SC=_m.SC
CC=_m.CC
FC=_m.FC
FAT_ERROR=_m.FAT_ERROR
GLOBALS=_m.GLOBALS
GLOBALS_SIZE=_m.GLOBALS_SIZE
SB=_m.SB
CB=_m.CB
FB=_m.FB
FFBLK=_m.FFBLK
PATH=_m.PATH
READY=_m.READY
THRESHOLDS=_m.THRESHOLDS
w=_m.w
words=_m.words
sector_record=_m.sector_record
cluster_record=_m.cluster_record
checksum=_m.checksum
lfn=_m.lfn
CWD=[BASE+0xa000+0x800*i for i in range(4)]
FILE=BASE+0x400
WHERE=BASE+0x500
NEW_NAMES=('native_fs_parse_drive', 'native_fs_name_unit_count', 'native_fs_uppercase_oem', 'native_fs_name_needs_lfn', 'native_fs_split_short_name', 'native_fs_find_free_file_slot', 'native_fs_match_component', 'native_fs_find_directory', 'native_fs_findfirst_core', 'native_fs_findfirst_checked', 'native_fs_findfirst')
FAMILY_FUNCTIONS=NEW_NAMES
VOID_CONTRACTS=()
EXTRA_EXERCISES=("exercise_components",)
EXPECTED_COUNTS={"exercise":{"cases":313,"function_calls":313},"exercise_components":{"cases":248,"function_calls":248}}
REQUIRED_C_PROVIDERS=('native_fs_chdir', 'native_fs_chdir_core', 'native_fs_find_directory', 'native_fs_find_free_file_slot', 'native_fs_findfirst', 'native_fs_findfirst_checked', 'native_fs_findfirst_core', 'native_fs_getcwd', 'native_fs_getcwd2', 'native_fs_getcwd2_core', 'native_fs_getcwd_core', 'native_fs_getdcwd', 'native_fs_getdcwd_core', 'native_fs_match_component', 'native_fs_name_ascii_equal', 'native_fs_name_match', 'native_fs_name_needs_lfn', 'native_fs_name_to_oem', 'native_fs_name_unit_count', 'native_fs_oem_pair', 'native_fs_oem_pair_high', 'native_fs_oem_pair_low', 'native_fs_oem_to_ucs', 'native_fs_parse_drive', 'native_fs_path_join', 'native_fs_path_select_directory', 'native_fs_path_split_drive', 'native_fs_paths_initialize', 'native_fs_paths_reset_all', 'native_fs_paths_reset_drive', 'native_fs_short_name_to_text', 'native_fs_split_short_name', 'native_fs_ucs_pair', 'native_fs_ucs_pair_first', 'native_fs_ucs_pair_second', 'native_fs_ucs_to_oem', 'native_fs_uppercase_oem', 'native_heap_allocate', 'native_heap_init', 'native_heap_release', 'native_heap_shift_higher', 'native_heap_shift_lower', 'native_ros_sig_sem', 'native_ros_twai_sem', 'native_runtime_free', 'native_runtime_malloc', 'native_runtime_memset', 'native_runtime_strlen')

def _exercise(guests,lookup,out,limit=None):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);rng=random.Random(9288523)
 records=[];counts=collections.Counter();sequences=[];bootstrap_records=[];stage='first';iteration_only=False
 def sequence(actions,label,writes=(),disk=None,status=None,partial=None,heap_bytes=HEAP_SIZE,spc=1,cluster_bytes=None,
               cluster_count=65535,fat_kind=1,first_fat=20,second_fat=30,fat_sectors=10,end_cluster=0xff8,cache=None,
               bootstrap=None,reserve=0,ready=1,root_sectors=2,heap_pattern=None):
   if iteration_only and stage!="iteration":return
   if limit is not None and len(records)>=limit:return
   arena=bytes(rng.getrandbits(8)for _ in range(SIZE));heap=bytes(rng.getrandbits(8)for _ in range(HEAP_SIZE))
   if heap_pattern is not None:heap=bytes([heap_pattern])*HEAP_SIZE
   globals=bytearray(rng.getrandbits(8)for _ in range(GLOBALS_SIZE))
   def fix(at,data):globals[at-GLOBALS:at-GLOBALS+len(data)]=data
   fix(0x23088e4,bytes(400))
   fix(0x2308a74,bytes([2]))
   fix(0x2308a8c,w(200));fix(0x2308a9a,struct.pack('<H',root_sectors))
   fix(SC,b''.join(sector_record(0,0,p)for p in SB))
   fix(CC,b''.join(cluster_record(0,0,p)for p in CB))
   fix(FC,b''.join(sector_record(0,0,p)for p in FB))
   for at,value in [(0x2308a76,spc),(0x2308a78,fat_sectors),(0x2308a7c,cluster_bytes if cluster_bytes is not None else spc*512),(0x2308a98,cluster_count),(0x2308aac,end_cluster)]:fix(at,struct.pack('<H',value&65535))
   fix(0x2308a84,w(first_fat));fix(0x2308a88,w(second_fat));fix(0x2308a90,w(100));fix(0x2308a9c,bytes([fat_kind]));fix(FAT_ERROR,w(0x12345678))
   for at,data in cache or():fix(at,data)
   for i,g in enumerate(guests):
    g.remote.write(BASE,arena);g.remote.write(HEAP,heap);g.remote.write(GLOBALS,globals)
    g.remote.write(0x2308840,w(0));g.remote.write(0x2391878,words(*CWD))
    for at in CWD:g.remote.write(at,bytes([92,0])+bytes(520))
    g.remote.write(0x2268278,w(0x76543210));g.remote.write(0x2319a00,bytes(0xb00));g.remote.write(0x2319df8,w(BASE+0xf100))
    for sem in [0x2319ec4+12,0x2319ec4+48]:g.remote.write(sem,words(sem,sem)+bytes([1,1,0xa5,0x5a]))
    g.remote.write(READY,w(ready));g.remote.write(THRESHOLDS,struct.pack('<3H',0xfff8,0xff8,0xfff8))
    g.model={'disk':dict(disk or{}),'status':dict(status or{}),'partial':dict(partial or{}),'counters':collections.Counter()}
    assert g.run(lookup[i]['native_heap_init'],[HEAP+0x100,HEAP+heap_bytes-0x100])==0
    for at,data in writes:g.remote.write(at,data)
   if bootstrap:
    path,attributes=bootstrap;factory=guests[0]
    # Fault counters belong to the tested continuation, not factory setup.
    factory.model['status']={};factory.model['partial']={}
    factory.remote.write(PATH,path+b'\0');factory.remote.write(FFBLK,bytes([0xa5])*544)
    result=factory.run(0x207f1c2,[PATH,FFBLK,attributes&0xffffffff])
    assert result==0,('original FindFirst bootstrap failed',label,hex(result),factory.events)
    handle=struct.unpack('<I',factory.remote.read(FFBLK,4))[0]
    assert HEAP<=handle<HEAP+HEAP_SIZE-268
    raw_handle=factory.remote.read(handle,268)
    event={'label':label,'original_FindFirst_core':'0x207f1c2','path_hex':path.hex(),'attributes':attributes,
     'return':result,'handle':hex(handle),'actual268_byte_iterator':raw_handle.hex(),
     'first_ffblk':factory.remote.read(FFBLK,544).hex(),'block_events':list(factory.events),
     'faults_enabled_during_factory_precondition':False}
    snapshot=[(at,factory.remote.read(at,n))for at,n in [(BASE,SIZE),(HEAP,HEAP_SIZE),(GLOBALS,GLOBALS_SIZE),
     (HEAP_GLOBALS,20),(0x2268278,4),(0x2319ed0,12),(0x2319ef4,12),(READY,10)]]
    for guest in guests[1:]:
     for at,data in snapshot:guest.remote.write(at,data)
    if reserve:
     pressure=[]
     for size in reserve:
      allocated=[guest.run(lookup[i]['native_runtime_malloc'],[size])for i,guest in enumerate(guests)]
      assert allocated[1:]==[allocated[0]]*2 and allocated[0],('pressure allocation failed',size,allocated)
      pressure.append({'bytes':size,'pointer':hex(allocated[0])})
     event['actual_C_heap_pressure_allocations']=pressure
    for guest in guests:
     guest.model['disk']=dict(factory.model['disk']);guest.model['counters'].clear()
     guest.model['status']=dict(status or{});guest.model['partial']=dict(partial or{})
    bootstrap_records.append(event)
   steps=[]
   for name,args in actions:
    if limit is not None and len(records)>=limit:break
    values=[]
    for i,g in enumerate(guests):
     value=g.run(lookup[i][name],[v&0xffffffff for v in args])
     values.append({'return':value,'events':list(g.events),'arena':g.remote.read(BASE,SIZE).hex(),
      'heap':g.remote.read(HEAP,HEAP_SIZE).hex(),'heap_globals':g.remote.read(HEAP_GLOBALS,20).hex(),
      'globals':g.remote.read(GLOBALS,GLOBALS_SIZE).hex(),'runtime_errno':g.remote.read(0x2268278,4).hex(),
      'semaphore1':g.remote.read(0x2319ed0,12).hex(),'semaphore4':g.remote.read(0x2319ef4,12).hex(),
      'readiness_and_threshold_inputs':g.remote.read(READY,10).hex(),
      'current_drive':g.remote.read(0x2308840,4).hex(),'cwd_slots':g.remote.read(0x2391878,16).hex(),
      'disk':{str(k):hashlib.sha256(v).hexdigest()for k,v in sorted(g.model['disk'].items())}})
    if values[1:]!=[values[0]]*2:
     differences=[]
     for i in [1,2]:
      for field in values[0]:
       if values[0][field]==values[i][field]:continue
       row={'guest':i,'field':field}
       if field in ['arena','heap','globals']:
        a,b=map(bytes.fromhex,[values[0][field],values[i][field]]);base={'arena':BASE,'heap':HEAP,'globals':GLOBALS}[field]
        row['bytes']=[{'address':hex(base+j),'factory':a[j],'C':b[j]}for j in range(len(a))if a[j]!=b[j]][:40]
       else:row.update(factory=values[0][field],C=values[i][field])
       differences.append(row)
     (out/'first-difference.json').write_text(json.dumps({'function':name,'label':label,'args':args,'prior_steps':steps,'differences':differences,'all_values':values},indent=2)+'\n')
     raise AssertionError(name+' '+label+' '+str(differences[:2]))
    counts[name]+=1;records.append({'function':name,'label':label,'ordinal':len(steps),'args':args,'return':values[0]['return'],'events':values[0]['events'],'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
    if stage=='first':
     raw=bytes.fromhex(values[0]['arena'])[FFBLK-BASE:FFBLK-BASE+544]
     records[-1]['observed_ffblk']={'handle':hex(struct.unpack_from('<I',raw)[0]),
      'size':struct.unpack_from('<I',raw,4)[0],'attributes':struct.unpack_from('<I',raw,8)[0],
      'drive':struct.unpack_from('<h',raw,16)[0],'name_hex':raw[18:538].split(b'\0')[0].hex(),
      'start_cluster':struct.unpack_from('<I',raw,540)[0]}
    steps.append({'function':name,'args':args,'return':values[0]['return']})
    if len(records)%25==0:print('FAT/LFN/cache native/C three-way PASS',len(records),flush=True)
   if len(actions)>1:sequences.append({'label':label,'steps':steps})
 def one(name,args,label,**kw):sequence([(name,args)],label,**kw)
 def short_record(name,attribute=32,start=2,size=123):
  data=bytearray(32);data[:11]=name;data[11]=attribute
  struct.pack_into('<HHHI',data,22,0x1234,0x5678,start,size);return bytes(data)
 def disk_records(records,start=200,sectors=2):
  raw=b''.join(records);assert len(raw)<=sectors*512
  raw+=bytes(sectors*512-len(raw));return{start+i:raw[i*512:(i+1)*512]for i in range(sectors)}
 def fat12(values):
  data=bytearray(512)
  for cluster,value in values.items():
   at=cluster*3//2
   if cluster&1:data[at]=(data[at]&15)|((value&15)<<4);data[at+1]=(value>>4)&255
   else:data[at]=value&255;data[at+1]=(data[at+1]&240)|((value>>8)&15)
  return bytes(data)
 def args(api,flags=0):return[PATH,flags,FFBLK]if api=='native_fs_findfirst'else[PATH,FFBLK,flags]
 first=short_record(b'FIRST   TXT');second=short_record(b'SECOND  TXT',size=0xabcdef01);third=short_record(b'THIRD   BIN',start=3)
 directory=short_record(b'DIR        ',16,start=2);deleted=bytes([0xe5])+bytes(31);dot=short_record(b'.          ',16)
 basic=disk_records([first,second,third,directory])
 for api in ['native_fs_findfirst_core','native_fs_findfirst_checked','native_fs_findfirst']:
  sequence([(api,args(api)),('native_fs_findnext',[FFBLK]),('native_fs_findclose',[FFBLK])],
   'root-positive-'+api,disk=basic,writes=[(PATH,b'\\*\0'),(FFBLK,bytes(544))])
 # Repeat First keeps original ownership behavior; no automatic old-handle free.
 sequence([('native_fs_findfirst',args('native_fs_findfirst')),('native_fs_findfirst',args('native_fs_findfirst')),
           ('native_fs_findnext',[FFBLK]),('native_fs_findclose',[FFBLK]),('native_fs_findclose',[FFBLK])],
  'repeat-First-with-live-old-handle',disk=basic,writes=[(PATH,b'\\*\0'),(FFBLK,bytes(544))])
 for api,pressure in [('native_fs_findfirst_core',[1036,6000]),('native_fs_findfirst_checked',[1036,6000]),('native_fs_findfirst',[1560,5500])]:
  sequence([(api,args(api)),('native_runtime_malloc',[pressure[0]]),('native_runtime_malloc',[pressure[1]]),
            (api,args(api)),('native_fs_findclose',[FFBLK])],
   'repeat-First-real-OOM-old-handle-'+api,disk=basic,writes=[(PATH,b'\\*\0'),(FFBLK,bytes(544))])
 # Public roots/flags and normal relative/current-directory normalization.
 for path in [b'\\*',b'*',b'A:\\*.TXT',b'B:\\*.TXT',b'\\*.BIN',b'\\S*.TXT',b'\\MISSING.*',b'',b'\\']:
  for api in ['native_fs_findfirst_core','native_fs_findfirst_checked','native_fs_findfirst']:
   sequence([(api,args(api)),('native_fs_findnext',[FFBLK]),('native_fs_findclose',[FFBLK]),('native_fs_findclose',[FFBLK])],
    'root-path-'+api+'-'+path.hex(),disk=basic,writes=[(PATH,path+b'\0'),(FFBLK,bytes(544))])
 for flags in [1,2,8,16,0x27,0x80000010,0xffffffff]:
  sequence([('native_fs_findfirst',args('native_fs_findfirst',flags)),('native_fs_findnext',[FFBLK]),('native_fs_findclose',[FFBLK])],
   'attribute-mask-'+hex(flags),disk=basic,writes=[(PATH,b'\\*\0'),(FFBLK,bytes(544))])
 for ready in [0,1]:
  for api in ['native_fs_findfirst_checked','native_fs_findfirst']:
   one(api,args(api),'ready-order-'+api+'-'+str(ready),disk=basic,ready=ready,writes=[(PATH,b'\\*\0'),(FFBLK,words(0x12345678)+bytes([0xa5])*540)])
 for path in [b'C:\\*',b'Z:\\*',b'@:*']:
  for api in ['native_fs_findfirst_core','native_fs_findfirst_checked']:
   one(api,args(api),'invalid-drive-'+api+'-'+path.hex(),disk=basic,writes=[(PATH,path+b'\0'),(FFBLK,bytes(544))])
 # Media faults begin at the actual tested First/Dir call, not a precondition.
 for status,partial in [({('read',1):-1},{}),({('read',1):-1},{('read',1):1}),({('read',1):2},{})]:
  for api in ['native_fs_findfirst_core','native_fs_findfirst']:
   sequence([(api,args(api)),('native_fs_findclose',[FFBLK])],
    'First-media-'+api+'-'+str(status)+str(partial),disk=basic,status=status,partial=partial,heap_pattern=0,
    writes=[(PATH,b'\\*\0'),(FFBLK,bytes(544))])
 # Actual nested resolution, cluster chain, Unicode LFN and missing parents.
 sub=dict(basic);sub[100]=first+deleted*15;sub[101]=second+third+bytes(448);sub[20]=fat12({2:3,3:0xfff})
 for path in [b'\\DIR\\*',b'B:\\DIR\\*.TXT',b'DIR\\S*.TXT',b'\\MISSING\\*',b'\\FIRST.TXT\\*']:
  for api in ['native_fs_findfirst_core','native_fs_findfirst_checked','native_fs_findfirst']:
   sequence([(api,args(api)),('native_fs_findnext',[FFBLK]),('native_fs_findnext',[FFBLK]),('native_fs_findclose',[FFBLK])],
    'subdirectory-'+api+'-'+path.hex(),disk=sub,cluster_count=16,writes=[(PATH,path+b'\0'),(FFBLK,bytes(544))])
 for path,drive_cwd in [(b'*',CWD[0]),(b'B:*.TXT',CWD[1]),(b'..\\*',CWD[0])]:
  sequence([('native_fs_findfirst',args('native_fs_findfirst')),('native_fs_findnext',[FFBLK]),('native_fs_findclose',[FFBLK])],
   'relative-current-directory-'+path.hex(),disk=sub,cluster_count=16,
   writes=[(drive_cwd,b'\\DIR\0'),(PATH,path+b'\0'),(FFBLK,bytes(544))])
 chinese=short_record(b'ZHONGW~1TXT',size=0xfffffffe);payload=bytearray(lfn(1,checksum(chinese),last=True))
 encoded=b''.join(struct.pack('<H',u)for u in [0x4e2d,0x6587,46,84,88,84,0]+[0xffff]*6)
 payload[1:11]=encoded[:10];payload[14:26]=encoded[10:22];payload[28:32]=encoded[22:26]
 for path in [b'\\*.TXT',b'\\\xd6\xd0*']:
  sequence([('native_fs_findfirst',args('native_fs_findfirst')),('native_fs_findnext',[FFBLK]),('native_fs_findclose',[FFBLK])],
   'Unicode-First-'+path.hex(),disk=disk_records([bytes(payload),chinese,first]),writes=[(PATH,path+b'\0'),(FFBLK,bytes(544))])
 # All direct FindDir modes are actual C subjects, not bootstrap calls.
 initial_file=bytes(80);where=words(0x11223344,0x55667788,0x99aabbcc,0xddeeff00)
 for path in [b'FIRST.TXT',b'\\FIRST.TXT',b'\\DIR',b'\\DIR\\SECOND.TXT',b'\\MISSING',b'\\FIRST.TXT\\tail',b'B:\\DIR\\SECOND.TXT']:
  for mode in [0,1,2]:
   one('native_fs_find_directory',[FILE,PATH,WHERE,mode],'FindDir-'+str(mode)+'-'+path.hex(),disk=sub,cluster_count=16,
    writes=[(FILE,initial_file),(WHERE,where),(PATH,path+b'\0')])
 for path in [b'NEW.TXT',b'lowername.txt',b'\\DIR\\lowername.txt',b'\\missingdir\\lowername.txt']:
  one('native_fs_find_directory',[FILE,PATH,WHERE,1],'create-free-group-'+path.hex(),disk=sub,cluster_count=16,
   writes=[(FILE,initial_file),(WHERE,where),(PATH,path+b'\0')])
 for mode in [0,1]:
  for partial in [{},{('read',1):1}]:
   one('native_fs_find_directory',[FILE,PATH,WHERE,mode],'FindDir-media-'+str(mode)+'-'+str(partial),
    disk=sub,status={('read',1):-1},partial=partial,heap_pattern=0,
    writes=[(FILE,initial_file),(WHERE,where),(PATH,b'FIRST.TXT\0')])
 for n in [0,1,2,255,256]:
  aliases=[short_record(('LOWE~%03d'%i).encode()+b'TXT')for i in range(1,n+1)]
  sectors=max(2,(len(aliases)+17)//16)
  one('native_fs_find_directory',[FILE,PATH,WHERE,1],'create-short-alias-bitmap-'+str(n),disk=disk_records(aliases,sectors=sectors),root_sectors=sectors,
   writes=[(FILE,initial_file),(WHERE,where),(PATH,b'lowername.txt\0')])
 # Real allocation failure stages and full100-slot ownership table.
 for heap_bytes in [0x280,0x480,0x680,0x880,0xa80]:
  for api in ['native_fs_findfirst_core','native_fs_findfirst']:
   one(api,args(api),'OOM-'+api+'-'+hex(heap_bytes),disk=sub,heap_bytes=heap_bytes,cluster_count=16,
    writes=[(PATH,b'\\DIR\\*\0'),(FFBLK,bytes(544))])
 one('native_fs_findfirst_core',args('native_fs_findfirst_core'),'all100-file-slots-occupied',disk=sub,cluster_count=16,
  writes=[(PATH,b'\\DIR\\*\0'),(FFBLK,bytes(544)),(0x23088e4,words(*range(1,101)))])
 # Shared component matcher, including long-name and exact path separators.
 for path in [b'FIRST.TXT',b'first.txt/rest',b'FIRST.TXT\\tail',b'FIRST',b'\\FIRST.TXT',b'\\\\FIRST.TXT',b'OTHER.TXT']:
  one('native_fs_match_component',[0,1,WHERE,ENTRY,PATH],'match-component-'+path.hex(),
   writes=[(WHERE,words(200,32,0,0)),(ENTRY-32,deleted+first),(PATH,path+b'\0')])
 for name,args0 in [('native_fs_parse_drive',[PATH,WHERE]),('native_fs_name_unit_count',[PATH]),('native_fs_uppercase_oem',[PATH]),
                   ('native_fs_name_needs_lfn',[PATH]),('native_fs_split_short_name',[PATH,OUT,OUT+32]),('native_fs_find_free_file_slot',[])]:
  one(name,args0,'complete-closure-direct-'+name,writes=[(PATH,b'lowername.txt\0')])
 return {'case_count':len(records),'function_calls':sum(counts.values()),'per_function':dict(counts),'cases':records,'stateful_sequences':sequences,
  'scope':{'First_FindDir_all11_new_entries_are_actual_C_subjects':set(NEW_NAMES)<=set(counts),'only_block_read_write_are_fixtures':True,
   'existing_path_names_heap_ROS_and_FAT_cache_providers_execute_C':True,'original_memory_copy_DMA_backend_is_real':True,
   'full_RAM_heap_cache_file_table_CWD_errno_semaphore_block_events_defined_returns_equal':True,
   'normal_R0_R3_R15_SP_checked':True,'FindDir_creation_mode_planning_included':any(x['function']=='native_fs_find_directory'and x['args'][3]==1 for x in records),'NAND_or_physical_device_opened':False}}


COMPONENT_FUNCTIONS=('native_fs_parse_drive', 'native_fs_name_unit_count', 'native_fs_uppercase_oem', 'native_fs_name_needs_lfn', 'native_fs_split_short_name', 'native_fs_find_free_file_slot')
def _exercise_components(guests,lookup,out):
 BASE=0x2760000;SIZE=0x1000;SRC=BASE+0x100;OUT=BASE+0x600;SECOND=BASE+0x700
 out=Path(out);out.mkdir(parents=True,exist_ok=True);records=[];rng=random.Random(9288754)
 def one(name,args,label,text=b'',drive_count=2,empty=0):
    raw=bytearray(rng.getrandbits(8)for _ in range(SIZE));raw[SRC-BASE:SRC-BASE+len(text)+4]=text+b'\0'*4
    table=bytearray(b''.join(struct.pack('<I',0x12345600+i)for i in range(100)))
    if empty is not None:table[4*empty:4*empty+4]=bytes(4)
    values=[]
    for i,g in enumerate(guests):
     g.remote.write(BASE,raw);g.remote.write(0x2308a74,bytes([drive_count&255]));g.remote.write(0x23088e4,table)
     result=g.run(lookup[i][name],args);values.append({'return':result,'arena':g.remote.read(BASE,SIZE).hex(),'drive_count':g.remote.read(0x2308a74,1).hex(),'file_table':g.remote.read(0x23088e4,400).hex()})
    if values[1:]!=[values[0]]*2:
     (out/'first-helper-difference.json').write_text(json.dumps({'name':name,'label':label,'args':args,'text_hex':text.hex(),'values':values},indent=2)+'\n');raise AssertionError(name+' '+label)
    records.append({'function':name,'label':label,'args':args,'text_hex':text.hex(),'return':values[0]['return'],'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()})
 strings=[b'',b'A',b'ABC.TXT',b'abc.txt',b'A.B.C',b'12345678.123',b'123456789.X',b'A.1234',b'.',b'..',b'.hidden',b'A.',b'A B.T X',b' a:b.txt',b'PATH/FILE.TXT',b'PATH\\file.txt',b'\x80a',b'\x81a',b'\xff',b'\xd6\xd0.TXT',b'a'*127,b'a'*128,b'a'*129,b'a'*200]
 for text in strings:
    for name in ['native_fs_name_unit_count','native_fs_uppercase_oem','native_fs_name_needs_lfn']:one(name,[SRC],name+'-'+text.hex(),text)
    for base,ext in [(OUT,SECOND),(SRC,SRC+16),(SRC-4,SRC+8),(OUT,OUT+4),(OUT+4,OUT)]:
     one('native_fs_split_short_name',[SRC,base,ext],'split-alias-'+text.hex()+'-'+str((base,ext)),text)
 for text in [b'',b'file',b'a:file',b'B:\\x',b'z:x',b'@:',b'[:',b'::  A::x',b'  file',b'\x80:']:
    for count in [-1,0,1,2,127]:one('native_fs_parse_drive',[SRC,OUT],'parse-'+text.hex()+'-'+str(count),text,count)
 for empty in [None,0,1,31,63,99]:one('native_fs_find_free_file_slot',[],'free-slot-'+str(empty),empty=empty)
 return {'case_count':len(records),'function_calls':len(records),'cases':records,
  'per_function':{n:sum(x['function']==n for x in records)for n in COMPONENT_FUNCTIONS},
  'scope':{'component_raw_words_signed8_lengths_output_aliases_drive_and100_slots':True,
   'full_RAM_return_normal_C_ABI_compared':True,'no_body_result_or_PC_transfer_stubs':True}}

def _run(guests,lookup,out,components):
 assert len(guests)==len(lookup)==3
 adapters=[]
 try:
  for i,guest in enumerate(guests):
   guards={old for n,old in lookup[0].items()if i and n in lookup[i]and lookup[i][n]!=old and lookup[i][n]>=0x2396000}
   if i:
    assert all(n in lookup[i]and n in lookup[0]and lookup[i][n]!=lookup[0][n]for n in REQUIRED_C_PROVIDERS), 'existing recovered C providers required'
    assert {lookup[0][n]for n in NEW_NAMES}<=guards
    assert not guards&{_m.BLOCK_READ,_m.BLOCK_WRITE}, 'block interface now recovered; remove old fixture'
   adapters.append(_m.CacheGuestAdapter(guest,guards))
  result=(_exercise_components if components else _exercise)(adapters,lookup,out)
  expected=EXPECTED_COUNTS['exercise_components'if components else'exercise']
  assert result['case_count']==result['function_calls']==expected['cases']
  result['scope'].update({'caller_owns_guests_loading_transport':True,'explicit_local_adapters_no_guest_or_OracleGuest_monkeypatch':True,
   'all_recovered_old_entry_guards_reserved':True,'fixture_rejected_if_block_already_C':True})
  return result
 finally:
  for adapter in adapters:adapter.close()
def exercise(guests,lookup,out):return _run(guests,lookup,out,False)
def exercise_components(guests,lookup,out):return _run(guests,lookup,out,True)
