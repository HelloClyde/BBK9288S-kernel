"""Real host filesystem + C manager state machine; native ABI tested separately."""
import ctypes as C
import _ctypes
import os
from pathlib import Path
import tempfile
import unittest
from test_debug_models import build

ROOT=Path(__file__).resolve().parents[1]
U=C.c_uint; P=C.c_void_p; S=C.c_char_p
class Info(C.Structure):_fields_=[('size',U),('attr',U),('date',U),('time',U)]
class Find(C.Structure):_fields_=[('words',U*136),('phase',U),('directory',C.c_char*260)]
class Entry(C.Structure):_fields_=[('name',C.c_char*260),('info',Info)]
STAT=C.CFUNCTYPE(C.c_int,P,S,C.POINTER(Info))
FIRST=C.CFUNCTYPE(C.c_int,P,S,C.POINTER(Find),C.POINTER(Entry))
NEXT=C.CFUNCTYPE(C.c_int,P,C.POINTER(Find),C.POINTER(Entry))
FCLOSE=C.CFUNCTYPE(C.c_int,P,C.POINTER(Find))
OPEN=C.CFUNCTYPE(P,P,S,S)
CLOSE=C.CFUNCTYPE(C.c_int,P,P)
READ=C.CFUNCTYPE(C.c_int,P,P,P,U)
WRITE=C.CFUNCTYPE(C.c_int,P,P,P,U)
PATH=C.CFUNCTYPE(C.c_int,P,S)
RENAME=C.CFUNCTYPE(C.c_int,P,S,S)
SYNC=C.CFUNCTYPE(C.c_int,P)
FOUND=C.CFUNCTYPE(C.c_int,P,S,C.POINTER(Info))
class FS(C.Structure):_fields_=[('context',P),('stat',STAT),('first',FIRST),('next',NEXT),('find_close',FCLOSE),('open',OPEN),('close',CLOSE),('read',READ),('write',WRITE),('mkdir',PATH),('rmdir',PATH),('remove',PATH),('rename',RENAME),('sync',SYNC)]

class FileManagerTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.compiled=tempfile.TemporaryDirectory();dll=Path(cls.compiled.name)/'fm.dll'
  build(ROOT/'tests/debug_models/fm_core_model.c',dll,['-shared']);cls.lib=C.CDLL(str(dll))
  l=cls.lib;l.fm_test_size.restype=U;l.fm_test_read.argtypes=(P,U);l.fm_test_path.argtypes=(P,U);l.fm_test_path.restype=S
  l.fm_job_init.argtypes=(P,C.POINTER(FS));l.fm_job_start.argtypes=(P,U,P,U,S)
  l.fm_job_step.argtypes=(P,);l.fm_job_cancel.argtypes=(P,);l.fm_job_resolve.argtypes=(P,U)
  l.fm_job_search.argtypes=(P,P,S,FOUND,P)
  l.fm_name_valid.argtypes=(S,);l.fm_path_valid.argtypes=(S,);l.fm_equal.argtypes=(S,S);l.fm_inside.argtypes=(S,S)
  l.fm_join.argtypes=(P,S,S);l.fm_parent.argtypes=(P,);l.fm_match.argtypes=(S,S)
 @classmethod
 def tearDownClass(cls):
  if os.name=='nt':_ctypes.FreeLibrary(cls.lib._handle)
  else:_ctypes.dlclose(cls.lib._handle)
  del cls.lib;cls.compiled.cleanup()
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name)
  for drive in 'AB':(self.base/drive).mkdir()
  self.handles={};self.finds={};self.serial=0;self.writes=0;self.fail_write=False;self.fail_commit=False;self.corrupt_readback=False;self.callback_errors=[]
  def protect(default):
   def decorate(fn):
    def run(*args):
     try:return fn(*args)
     except Exception as e:self.callback_errors.append(e);return default
    return run
   return decorate
  def info(path):
   st=path.stat();return Info(st.st_size if path.is_file() else 0,0x10 if path.is_dir() else 0x20,0,int(st.st_mtime)&0xffffffff)
  @STAT
  @protect(-1)
  def stat(_,path,out):
   p=self.path(path)
   if not p.exists():return 0
   out[0]=info(p);return 1
  @FIRST
  @protect(-1)
  def first(_,path,find,out):
   p=self.path(path)
   if not p.is_dir():return -1
   names=list(p.iterdir())
   if not names:return 0
   self.serial+=1;key=self.serial;find.contents.words[0]=key;self.finds[key]=iter(names)
   return next_item(find,out)
  def next_item(find,out):
   try:p=next(self.finds[find.contents.words[0]])
   except StopIteration:return 0
   out.contents.name=p.name.encode('gbk');out.contents.info=info(p);return 1
  @NEXT
  @protect(-1)
  def next_(_,find,out):return next_item(find,out)
  @FCLOSE
  @protect(-1)
  def find_close(_,find):del self.finds[find.contents.words[0]];return 0
  @OPEN
  @protect(None)
  def open_(_,path,mode):
   self.serial+=1;key=self.serial
   try:self.handles[key]=(self.path(path).open(mode.decode()),path,mode)
   except OSError:return None
   return key
  @CLOSE
  @protect(-1)
  def close(_,key):self.handles.pop(key)[0].close();return 0
  @READ
  @protect(-1)
  def read(_,key,buffer,n):
   h,path,mode=self.handles[key];data=h.read(n)
   if self.corrupt_readback and b'~F' in path and data:data=bytes([data[0]^1])+data[1:]
   C.memmove(buffer,data,len(data));return len(data)
  @WRITE
  @protect(-1)
  def write(_,key,buffer,n):
   self.writes+=1
   if self.fail_write:return -1
   return self.handles[key][0].write(C.string_at(buffer,n))
  @PATH
  @protect(-1)
  def mkdir(_,p):self.path(p).mkdir();return 0
  @PATH
  @protect(-1)
  def rmdir(_,p):self.path(p).rmdir();return 0
  @PATH
  @protect(-1)
  def remove(_,p):self.path(p).unlink();return 0
  @RENAME
  @protect(-1)
  def rename(_,a,b):
   if self.fail_commit and b'~F' in a and a.endswith(b'.TMP'):return -1
   src,dst=self.path(a),self.path(b)
   if dst.exists():return -1
   src.rename(dst);return 0
  @SYNC
  def sync(_):return 0
  self.ops=FS(None,stat,first,next_,find_close,open_,close,read,write,mkdir,rmdir,remove,rename,sync)
  self.job=C.create_string_buffer(self.lib.fm_test_size());self.lib.fm_job_init(self.job,C.byref(self.ops))
 def tearDown(self):
  for h,_,_ in self.handles.values():h.close()
  self.tmp.cleanup()
  self.assertFalse(self.callback_errors,self.callback_errors)
 def path(self,p):
  s=p.decode('gbk');drive=s[0].upper();parts=s[3:].split('\\') if s[3:] else []
  return self.base.joinpath(drive,*parts)
 def put(self,path,data=b'data'):
  p=self.path(path);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);return p
 def start(self,op,paths,dest=None):
  self.sources=((C.c_char*260)*len(paths))()
  for i,p in enumerate(paths):self.sources[i].value=p
  result=self.lib.fm_job_start(self.job,op,self.sources,len(paths),dest)
  self.assertEqual(result,0)
 def run_job(self,resolve=1):
  for _ in range(100000):
   state=self.lib.fm_job_step(self.job)
   if state==2:self.assertEqual(self.lib.fm_job_resolve(self.job,resolve),0)
   elif state!=1:
    self.assertFalse(self.handles);self.assertFalse(self.finds);return state
  self.fail('nonterminating job')
 def value(self,field):return self.lib.fm_test_read(self.job,field)
 def no_temporary(self):self.assertFalse(list(self.base.rglob('~F*')))
 def test_paths_and_gbk_trail_backslash(self):
  l=self.lib
  for p in (b'A:\\',b'B:\\data\\file.txt','A:\\系统\\kernel.bin'.encode('gbk')):self.assertEqual(l.fm_path_valid(p),1)
  for p in (b'A:relative',b'C:\\data',b'A:\\..\\x',b'A:\\x\\',b'A:\\x//y',b'A:\\x:evil'):self.assertEqual(l.fm_path_valid(p),0,p)
  for n in (b'..',b'.',b'',b'x.',b'x ',b'a\\b',b'a/b',b'a?b',b'a:b'):self.assertEqual(l.fm_name_valid(n),0,n)
  ch=next(chr(n)for n in range(0x4e00,0x9fff)if self.gbk_slash(chr(n)))
  p=('A:\\'+ch+'目录').encode('gbk');out=C.create_string_buffer(260)
  self.assertEqual(l.fm_path_valid(p),1);self.assertEqual(l.fm_join(out,p,b'x.bin'),1)
  self.assertEqual(l.fm_parent(out),1);self.assertEqual(out.value,p)
  self.assertEqual(l.fm_equal(b'a:\\TEST',b'A:\\test'),1)
  self.assertEqual(l.fm_inside(b'A:\\test2',b'A:\\test'),0)
 @staticmethod
 def gbk_slash(s):
  try:return s.encode('gbk')[-1]==0x5c
  except UnicodeError:return False
 def test_verified_cross_drive_copy_preserves_source(self):
  data=bytes(range(256))*73;src=self.put(b'A:\\large.bin',data)
  self.start(1,[b'A:\\large.bin'],b'B:\\');self.assertEqual(self.run_job(),3)
  self.assertEqual(self.path(b'B:\\large.bin').read_bytes(),data);self.assertEqual(src.read_bytes(),data);self.no_temporary()
 def test_empty_file_and_system_directory_are_allowed(self):
  p='A:\\系统\\empty.txt'.encode('gbk');self.put(p,b'')
  self.start(1,[p],b'B:\\');self.assertEqual(self.run_job(),3)
  self.assertEqual(self.path(b'B:\\empty.txt').read_bytes(),b'')
  self.start(3,[p]);self.assertEqual(self.run_job(),3);self.assertFalse(self.path(p).exists())
 def test_recursive_cross_drive_move(self):
  self.put(b'A:\\tree\\nested\\file.bin',b'1234');self.put(b'A:\\tree\\other.txt',b'abc')
  self.start(2,[b'A:\\tree'],b'B:\\');self.assertEqual(self.run_job(),3)
  self.assertFalse(self.path(b'A:\\tree').exists());self.assertEqual(self.path(b'B:\\tree\\nested\\file.bin').read_bytes(),b'1234');self.no_temporary()
 def test_recursive_delete_and_directory_rename(self):
  self.put(b'A:\\tree\\nested\\x',b'abc');self.start(5,[b'A:\\tree'],b'A:\\renamed');self.assertEqual(self.run_job(),3)
  self.assertFalse(self.path(b'A:\\tree').exists());self.start(3,[b'A:\\renamed']);self.assertEqual(self.run_job(),3)
  self.assertFalse(self.path(b'A:\\renamed').exists())
 def test_conflict_overwrite_retains_original_until_commit(self):
  self.put(b'A:\\x',b'new'*5000);self.put(b'B:\\x',b'old')
  self.start(1,[b'A:\\x'],b'B:\\')
  while self.lib.fm_job_step(self.job)!=2:pass
  self.assertEqual(self.path(b'B:\\x').read_bytes(),b'old');self.lib.fm_job_resolve(self.job,1)
  self.assertEqual(self.run_job(),3);self.assertEqual(self.path(b'B:\\x').read_bytes(),b'new'*5000);self.no_temporary()
 def test_skip_move_retains_source_parent(self):
  self.put(b'A:\\dir\\x',b'new');self.put(b'B:\\dir\\x',b'old')
  self.start(2,[b'A:\\dir'],b'B:\\');self.assertEqual(self.run_job(resolve=2),3)
  self.assertEqual(self.path(b'A:\\dir\\x').read_bytes(),b'new');self.assertEqual(self.path(b'B:\\dir\\x').read_bytes(),b'old');self.assertEqual(self.value(4),1)
 def test_cancel_and_write_failure_preserve_originals(self):
  for fail in (False,True):
   self.put(b'A:\\x',b'new'*5000);self.put(b'B:\\x',b'old');self.fail_write=fail
   self.start(2,[b'A:\\x'],b'B:\\')
   for _ in range(100):
    state=self.lib.fm_job_step(self.job)
    if state==2:self.lib.fm_job_resolve(self.job,1)
    if self.writes or state==4:break
   if not fail:self.lib.fm_job_cancel(self.job)
   self.assertIn(self.run_job(),(4,5));self.assertEqual(self.path(b'B:\\x').read_bytes(),b'old');self.assertTrue(self.path(b'A:\\x').exists());self.no_temporary()
   self.writes=0
 def test_failed_commit_rolls_back_backup(self):
  self.put(b'A:\\x',b'new');self.put(b'B:\\x',b'old');self.fail_commit=True
  self.start(1,[b'A:\\x'],b'B:\\');self.assertEqual(self.run_job(),4)
  self.assertEqual(self.path(b'B:\\x').read_bytes(),b'old');self.no_temporary()
 def test_corrupt_readback_is_rejected(self):
  self.put(b'A:\\x',b'new');self.put(b'B:\\x',b'old');self.corrupt_readback=True
  self.start(1,[b'A:\\x'],b'B:\\');self.assertEqual(self.run_job(),4)
  self.assertEqual(self.path(b'B:\\x').read_bytes(),b'old');self.no_temporary()
 def test_self_descendant_root_and_overlapping_batch_rejected(self):
  self.put(b'A:\\dir\\x',b'x');self.start(1,[b'A:\\dir'],b'A:\\dir');self.assertEqual(self.run_job(),4)
  self.sources=((C.c_char*260)*2)();self.sources[0].value=b'A:\\';self.sources[1].value=b'A:\\dir'
  self.assertLess(self.lib.fm_job_start(self.job,3,self.sources,1,None),0)
  self.sources[0].value=b'A:\\dir';self.sources[1].value=b'A:\\dir\\x'
  self.assertLess(self.lib.fm_job_start(self.job,3,self.sources,2,None),0)
 def test_search_gbk_wildcards_and_no_writes(self):
  self.put('A:\\目录\\中文.txt'.encode('gbk'));self.put(b'A:\\nested\\other.bin');self.put(b'A:\\ROOT.TXT')
  self.sources=((C.c_char*260)*1)();self.sources[0].value=b'A:\\';found=[]
  @FOUND
  def emit(_,path,info):found.append(path.decode('gbk'));return 0
  self.assertEqual(self.lib.fm_job_search(self.job,self.sources,b'*.txt',emit,None),0);self.assertEqual(self.run_job(),3)
  self.assertEqual(len(found),2);self.assertIn('A:\\目录\\中文.txt',found);self.assertEqual(self.writes,0)
  self.assertEqual(self.lib.fm_match('中文名字.txt'.encode('gbk'),'名字'.encode('gbk')),1)

if __name__=='__main__':unittest.main()
