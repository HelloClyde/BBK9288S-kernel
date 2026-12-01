"""Production C33 calibration hooks + native validator and A FAT across cold guests.

NAND sectors and ROS semaphores are fixtures; no physical touch/NAND acceptance.
"""
import hashlib,json,struct,zlib
from build_sd_candidate import BUILD_DIR,CANDIDATE_NAME,EXT,RESERVE
from verify_model_backlight_qemu import Guest
from test_sd_candidate_qemu import DATA,fat16_fixture
from model_fixture import inject_loader

class CalibrationGuest:
 def __init__(self,image,meta,disk,matched):
  self.g=Guest(image);self.r=r=self.g.r;self.s={k:int(v,16)for k,v in meta['symbols'].items()};self.disk=disk;self.prompts=0;self.io=0
  if matched:inject_loader(r)
  self.g.call(int(meta['bootstrap'],16),stop=0x200468a);self.g.call(0x2004772);self.g.call(0x209727a,(EXT+RESERVE-1,0x26fffff))
  r.write(0x40270,bytes(16));r.write(0x402a0,bytes(8));self.base=0x27d0000
  for a in (0x22523f8,0x2252428,0x2252430,0x225243c,0x2252440):self.put(a,self.base)
  self.put(0x2319df8,self.base+72);r.write(0x2319e00,bytes(4));self.put(0x23806d4,160);self.put(0x23806d8,240)
  self.g.call(self.s['board_kind'])
  def sector(reading):
   def run(v):
    assert self.get(0x2319df8)==self.base+72 and v[17]&0x10 and r.read(0x2319e00,2)==b'\0\0'
    lba,n,buf=v[7:10];off=(lba-32+63)*512;n*=512;assert 0<=off<=len(disk)-n
    if reading:r.write(buf,disk[off:off+n])
    else:disk[off:off+n]=r.read(buf,n)
    self.io+=1;return 0
   return run
  def prompt(_):self.prompts+=1;return 0
  self.handlers={0x209331c:lambda _:0,0x2093274:lambda _:0,0x20803f6:lambda _:0,0x2081e62:sector(True),0x2081ec0:sector(False),0x2008950:prompt}
  for a in self.handlers:assert r.command(f'Z0,{a:x},2')=='OK'
 def put(self,a,v):self.r.write(a,struct.pack('<I',v))
 def get(self,a):return struct.unpack('<I',self.r.read(a,4))[0]
 def call(self,name,*args):return self.r.invoke4(self.s[name]if isinstance(name,str)else name,args,handlers=self.handlers,psr=0x10)[0]
 def commit(self,points,manual=False):
  self.r.write(DATA,struct.pack('<6H',*points))
  if manual:return self.r.invoke4(0x205fd76,(DATA,),stop=0x205fd7c,handlers=self.handlers,psr=0x10)[0]
  return self.call('calibration_commit',DATA)
 def read(self,slot):
  path=f'A:\\9288CAL{slot}.DAT'.encode()+b'\0';self.r.write(DATA,path);self.r.write(DATA+100,b'rb\0');h=self.call('fs_0',DATA,DATA+100);assert h
  n=self.call('fs_2',DATA+256,1,100,h);out=self.r.read(DATA+256,n);assert self.call('fs_1',h)==0;return out
 def write(self,slot,raw):
  self.r.write(DATA,f'A:\\9288CAL{slot}.DAT'.encode()+b'\0');self.r.write(DATA+100,b'wb\0');h=self.call('fs_0',DATA,DATA+100);assert h
  self.r.write(DATA+256,raw);assert self.call('fs_3',DATA+256,1,len(raw),h)==len(raw);assert self.call('fs_1',h)==0
 def clear(self):self.r.write(0x3fcc,bytes(12));self.r.write(0x2292318,bytes(8))
 def close(self):self.g.close()

def main():
 image=BUILD_DIR/(CANDIDATE_NAME+'.bin');meta=json.loads(image.with_suffix('.json').read_text());cases=[]
 p=[6000,6000,30000,30000,54000,54000];p2=[v+100 for v in p];p3=[v+200 for v in p]
 for matched in (False,True):
  disk=fat16_fixture();g=CalibrationGuest(image,meta,disk,matched)
  try:
   assert g.call('calibration_boot')==0 and g.prompts==1
   assert g.commit(p)==1
   original=g.read(0);assert len(original)==36 and zlib.crc32(original[:32])==struct.unpack_from('<I',original,32)[0]
   sram=g.r.read(0x3fcc,12);assert sram!=bytes(12)
   before=bytes(disk);assert g.commit(p)==1 and bytes(disk)==before
   assert g.commit([0]*6)==0 and bytes(disk)==before
   cases.append({'model':matched,'initial_save_and_readback':True,'unchanged_and_invalid_no_writes':True})
  finally:g.close()
  # New QEMU process: all SRAM and kernel RAM are fresh; only sectors survive.
  g=CalibrationGuest(image,meta,disk,matched)
  try:
   g.clear();assert g.call('calibration_boot')==1 and not g.prompts
   assert g.r.read(0x3fcc,12)==sram
   assert g.commit(p2,manual=True)==1
   second=g.read(1);assert struct.unpack_from('<I',second,12)[0]==2
   # Read I/O failure must not turn an unknown old slot into a write target.
   before=bytes(disk);address=g.s['fs_0'];assert g.r.command(f'Z0,{address:x},2')=='OK'
   g.put(0x2308aa0,0x30);g.handlers[address]=lambda _:0
   assert g.commit(p3)==1 and bytes(disk)==before
   del g.handlers[address];assert g.r.command(f'z0,{address:x},2')=='OK'
   cases.append({'model':matched,'read_IO_failure':'existing slots untouched'})
   g.write(1,second[:-1]);g.clear();assert g.call('calibration_boot')==1 and g.r.read(0x3fcc,12)==sram
   # A failed replacement writes the other slot; the old one stays usable.
   address=g.s['fs_3'];assert g.r.command(f'Z0,{address:x},2')=='OK';g.handlers[address]=lambda _:0
   assert g.commit(p3)==1
   del g.handlers[address];assert g.r.command(f'z0,{address:x},2')=='OK'
   assert g.read(0)==original;g.clear();assert g.call('calibration_boot')==1 and g.r.read(0x3fcc,12)==sram
   cases.append({'model':matched,'cold_restore':True,'manual_recalibration':True,'truncated_new_slot_falls_back':True,'failed_write_preserves_previous':True})
   g.write(1,b'bad')
   for label,raw in [('CRC',original[:-1]+bytes([original[-1]^1])),('short',original[:20]),('extra',original+b'x')]:
    g.write(0,raw);g.clear();old=g.prompts;assert g.call('calibration_boot')==0 and g.prompts==old+1
    assert g.r.read(0x3fcc,12)==bytes(12);cases.append({'model':matched,'invalid_record':label,'native_dialog_fallback':True})
   for label,offset,value in [('version',4,2),('model',8,1 if matched else 2),('geometry',16,0)]:
    raw=bytearray(original);struct.pack_into('<I',raw,offset,value);struct.pack_into('<I',raw,32,zlib.crc32(raw[:32]))
    g.write(0,raw);g.clear();assert g.call('calibration_boot')==0;cases.append({'model':matched,'invalid_record':label,'native_dialog_fallback':True})
   raw=bytearray(original);raw[20:32]=bytes(12);struct.pack_into('<I',raw,32,zlib.crc32(raw[:32]));g.write(0,raw);g.clear()
   assert g.call('calibration_boot')==0;cases.append({'model':matched,'valid_CRC_invalid_points':'native validator rejects'})
   before=bytes(disk);g.put(0x2319df8,g.base+8*72);assert g.call('calibration_load')==0 and bytes(disk)==before
   cases.append({'model':matched,'worker_context':'no storage operations'})
  finally:g.close()
 report={'scope':__doc__,'kernel_sha256':hashlib.sha256(image.read_bytes()).hexdigest(),'cases':cases,'physical_device':False}
 (BUILD_DIR/'calibration-qemu-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
 print(f'PASS {len(cases)} calibration cases; native FAT, cold SRAM loss, manual update, corrupt/failure fallback')

if __name__=='__main__':main()
