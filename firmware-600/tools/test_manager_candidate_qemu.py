"""C33 manager jobs against both real FAT engines; only sector I/O/ROS are fixtures."""
import hashlib,json,struct
from pathlib import Path
from build_sd_candidate import BUILD_DIR,CANDIDATE_NAME,EXT,RESERVE,STATE,SD_NEW,SD_START,G1_NEW
from verify_model_backlight_qemu import Guest
from test_sd_candidate_qemu import fat16_fixture,DATA
from model_fixture import inject_loader
from patch_firmware import load,words

def main():
 image=BUILD_DIR/(CANDIDATE_NAME+'.bin');meta=json.loads(image.with_suffix('.json').read_text());s={k:int(v,16)for k,v in meta['symbols'].items()}
 g=Guest(image);r=g.r;records=[];sectors=[]
 try:
  inject_loader(r);g.call(int(meta['bootstrap'],16),stop=0x200468a);g.call(0x2004772);g.call(0x209727a,(EXT+RESERVE-1,0x26fffff))
  r.write(0x40270,bytes(16));r.write(0x402a0,bytes(8))
  def get(a):return struct.unpack('<I',r.read(a,4))[0]
  def put(a,v):r.write(a,struct.pack('<I',v))
  base=0x27d0000
  for a in (0x22523f8,0x225243c,0x2252440):put(a,base)
  put(0x2319df8,base+72);r.write(0x2319e00,bytes(4))
  def lock(reg):reg[17]&=~0x10;r.write(0x2319e01,b'\3');return 0
  def unlock(reg):reg[17]|=0x10;r.write(0x2319e01,b'\0');return 0
  disks=[fat16_fixture(),fat16_fixture()]
  def transfer(drive,reading):
   def run(reg):
    if drive:lba=reg[6];n=512;buffer=reg[7];off=lba*512
    else:lba=reg[7];n=reg[8]*512;buffer=reg[9];off=(lba-32+63)*512
    assert 0<=off<=len(disks[drive])-n,(drive,lba,n)
    if reading:r.write(buffer,disks[drive][off:off+n])
    else:disks[drive][off:off+n]=r.read(buffer,n)
    sectors.append((drive,reading,lba));return 0
   return run
  sdread=SD_NEW+0x208ec20-SD_START;sdwrite=SD_NEW+0x208ed1e-SD_START
  handlers={0x20927de:lock,0x2092808:unlock,0x209331c:lambda _:0,0x2093274:lambda _:0,
   0x20803f6:lambda _:0,0x2081e62:transfer(0,True),0x2081ec0:transfer(0,False),sdread:transfer(1,True),sdwrite:transfer(1,False)}
  for a in handlers:assert r.command(f'Z0,{a:x},2')=='OK'
  r.write(SD_NEW+0x208e3a4-SD_START,words(0x6c04,0x0640))
  r.write(SD_NEW+0x208eafc-SD_START,load(4,len(disks[1])//512)+words(0xc018,0x3c64,0x6c04,0x0640))
  r.write(0x300f46,b'\0')
  def call(name,*args):return r.invoke4(s[name]if isinstance(name,str)else name,args,handlers=handlers,psr=0x10)[0]
  assert call('fs_22')==0;assert call('mount_b')==0
  assert call('fm_native_context')==1
  job=0x27c0000;source=DATA+0x2000;dest=DATA+0x3000;buffer=DATA+0x4000
  size,state_off,error_off,files_off,dirs_off,bytes_off,frames_off,frame_size=struct.unpack('<8I',r.read(s['fm_core_layout'],32))
  assert size<0x10000
  def path(at,value):r.write(at,value+b'\0')
  def create(p,data):
   path(source,p);r.write(dest,b'wb\0');h=call('fs_0',source,dest);assert h,(p,r.read(0x2308aa0,8).hex())
   r.write(buffer,data);assert call('fs_3',buffer,1,len(data),h)==len(data);assert call('fs_1',h)==0
  def read(p):
   path(source,p);r.write(dest,b'rb\0');h=call('fs_0',source,dest);assert h,p
   n=call('fs_2',buffer,1,8192,h);assert n<=8192;data=r.read(buffer,n);assert call('fs_1',h)==0;return data
  def operation(op,src,target=None):
   call('fm_job_init',job,s['fm_native_fs']);path(source,src)
   if target:path(dest,target)
   assert call('fm_job_start',job,op,source,1,dest if target else 0)==0
   for step in range(10000):
    state=call('fm_job_step',job)
    if state==2:assert call('fm_job_resolve',job,1)==0
    elif state!=1:break
   record={'op':op,'source':src.decode('gbk'),'destination':target.decode('gbk')if target else None,
     'state':state,'error':hex(get(job+error_off)),'files':get(job+files_off),'dirs':get(job+dirs_off),'steps':step+1}
   if state!=3:
    depth=get(job+24);frame=job+frames_off+depth*frame_size
    record.update({'depth':depth,'frame_source':r.read(frame,260).split(b'\0')[0].decode('gbk',errors='replace'),
       'frame_dest':r.read(frame+260,260).split(b'\0')[0].decode('gbk',errors='replace'),
       'frame_phase':get(frame+frame_size-12),'find_open':get(frame+frame_size-8),
       'A_errno':r.read(0x2308aa0,8).hex(),'B_errno':r.read(G1_NEW+0x260,8).hex()})
   records.append(record)
   (BUILD_DIR/'manager-qemu-progress.json').write_text(json.dumps(records,indent=2)+'\n')
   assert state==3,record
  payload=bytes(range(256))*19
  create(b'A:\\SOURCE.BIN',payload)
  operation(1,b'A:\\SOURCE.BIN',b'B:\\');assert read(b'B:\\SOURCE.BIN')==payload
  # Overwriting is a verified temporary + backup transaction, using native renames.
  create(b'A:\\SOURCE.BIN',b'replaced');operation(1,b'A:\\SOURCE.BIN',b'B:\\');assert read(b'B:\\SOURCE.BIN')==b'replaced'
  path(source,b'A:\\TREE');assert call('fs_12',source)==0
  path(source,b'A:\\TREE\\NEST');assert call('fs_12',source)==0
  create(b'A:\\TREE\\NEST\\FILE.TXT',b'nested native FAT')
  operation(2,b'A:\\TREE',b'B:\\');assert read(b'B:\\TREE\\NEST\\FILE.TXT')==b'nested native FAT'
  operation(5,b'B:\\TREE',b'B:\\RENAMED')
  operation(3,b'B:\\RENAMED')
  path(source,'A:\\系统'.encode('gbk'));assert call('fs_12',source)==0
  p='A:\\系统\\测试.txt'.encode('gbk');create(p,b'unrestricted system directory')
  operation(3,p)
  for drive,err in [(0,0x2308aa4),(1,G1_NEW+0x264)]:
   path(source,(b'A'if not drive else b'B')+b':\\SOURCE.BIN')
   assert call('fs_21',source,buffer)==0
  report={'scope':__doc__,'kernel_sha256':hashlib.sha256(image.read_bytes()).hexdigest(),
   'cases':records,'sector_operations':len(sectors),'physical_storage':'not tested',
   'fixtures':'synthetic GUI1 TCB, CPU locks/semaphores and A/B sector transport; actual C33 core/adapter/FAT metadata/copy/CRC/rename/remove execute'}
  (BUILD_DIR/'manager-qemu-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
  print('PASS manager C33/native A+B FAT',len(records),'jobs,',len(sectors),'sector operations')
 finally:g.close()
if __name__=='__main__':main()
