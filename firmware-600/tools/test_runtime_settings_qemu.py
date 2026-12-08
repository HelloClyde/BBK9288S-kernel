"""Production C33 settings on native FAT; only sectors and ROS semaphores are fixtures.
Cold guests retain just disk sectors. No physical NAND/audio/brightness claim.
"""
import hashlib,json,struct,zlib
from build_sd_candidate import BUILD_DIR,CANDIDATE_NAME
from test_calibration_qemu import CalibrationGuest
from test_sd_candidate_qemu import fat16_fixture,DATA

def config(flags=7,sort=0,reverse=0,seconds=3,directory=b'A:\\',picture=b'',music=b'',music_seconds=3,animation=b''):
 return struct.pack('<4I',flags,sort,reverse,seconds)+b''.join(p.ljust(260,b'\0')for p in (directory,picture,music))+struct.pack('<I',music_seconds)+animation.ljust(260,b'\0')

def main():
 image=BUILD_DIR/(CANDIDATE_NAME+'.bin');meta=json.loads(image.with_suffix('.json').read_text());cases=[]
 for matched in (False,True):
  disk=fat16_fixture();g=CalibrationGuest(image,meta,disk,matched)
  def write(p,b):
   g.r.write(DATA,p+b'\0');g.r.write(DATA+300,b'wb\0');h=g.call('fs_0',DATA,DATA+300);assert h,p
   g.r.write(DATA+1024,b);assert g.call('fs_3',DATA+1024,1,len(b),h)==len(b);assert g.call('fs_1',h)==0
  def read(p):
   g.r.write(DATA,p+b'\0');g.r.write(DATA+300,b'rb\0');h=g.call('fs_0',DATA,DATA+300);assert h,p
   n=g.call('fs_2',DATA+1024,1,8192,h);assert n<=8192;raw=g.r.read(DATA+1024,n);assert g.call('fs_1',h)==0;return raw
  def save(c):g.r.write(DATA+4096,c);return g.call('runtime_settings_save',DATA+4096)
  try:
   assert g.call('runtime_settings_load')==1;assert g.r.read(g.s['runtime_settings'],1060)==config()
   custom=config(6,2,1,5,b'A:\\folder')
   assert save(custom)==1;first=read(b'A:\\9288CFG0.DAT');assert len(first)==1076 and zlib.crc32(first[:1072])==struct.unpack_from('<I',first,1072)[0]
   before=bytes(disk);assert save(custom)==1 and bytes(disk)==before
   second=config(7,1,0,10,b'A:\\');assert save(second)==1
   newer=read(b'A:\\9288CFG1.DAT');assert struct.unpack_from('<I',newer,8)[0]==2
   assert g.get(g.s['runtime_usb_light'])==1
   # Both MSC ownership and a foreign worker prohibit all storage operations.
   before=bytes(disk);io=g.io;g.put(0x2308c08,1);assert save(custom)==0 and g.io==io;g.put(0x2308c08,0)
   g.put(0x2319df8,g.base+8*72);assert save(custom)==0 and g.io==io;g.put(0x2319df8,g.base+72);assert bytes(disk)==before
   # Torn new slot: next boot must select the previous intact preferences.
   write(b'A:\\9288CFG1.DAT',newer[:400]);cases.append({'model':matched,'native_FAT_save_readback_and_unchanged_no_write':True,'MSC_and_worker_no_IO':True})
  finally:g.close()
  g=CalibrationGuest(image,meta,disk,matched)
  try:
   assert g.call('runtime_settings_load')==1 and g.r.read(g.s['runtime_settings'],1060)==custom
   assert g.get(g.s['runtime_usb_light'])==0
   g.r.write(DATA,b'A:\\folder\0');assert g.call('fs_12',DATA)==0
   g.r.write(DATA,b'A:\\folder\0');g.call('runtime_remember',DATA,1,0)
   saved=read(b'A:\\9288CFG1.DAT');assert struct.unpack_from('<4I',saved,12)==(6,1,0,5)
   # Native filesystem + actual production BMP/WAV/MP3 preflight code.
   w,h=8,8;stride=(w*3+3)&~3;pixels=b'\x00\xff\x00'*(w*h)
   bmp=struct.pack('<2sIHHI',b'BM',54+len(pixels),0,0,54)+struct.pack('<IiiHHIIiiII',40,w,h,1,24,0,len(pixels),0,0,0,0)+pixels
   write(b'A:\\BOOT.BMP',bmp);g.r.write(DATA,b'A:\\BOOT.BMP\0')
   assert g.call('boot_picture_check',g.s['fm_native_fs'],DATA,DATA+600,DATA+604)==1
   assert struct.unpack('<2I',g.r.read(DATA+600,8))==(w,h)
   pcm=bytes(160);wav=b'RIFF'+struct.pack('<I',36+len(pcm))+b'WAVEfmt '+struct.pack('<IHHIIHH',16,1,1,8000,16000,2,16)+b'data'+struct.pack('<I',len(pcm))+pcm
   write(b'A:\\BOOT.WAV',wav);g.r.write(DATA,b'A:\\BOOT.WAV\0');assert g.call('boot_music_check',g.s['fm_native_fs'],DATA)==2
   write(b'A:\\BAD.BMP',bmp[:50]);g.r.write(DATA,b'A:\\BAD.BMP\0');assert g.call('boot_picture_check',g.s['fm_native_fs'],DATA,DATA+600,DATA+604)==0
   write(b'A:\\BAD.MP3',b'ID3\4'+bytes(2)+b'\x7f\x7f\x7f\x7f'+bytes(50));g.r.write(DATA,b'A:\\BAD.MP3\0');assert g.call('boot_music_check',g.s['fm_native_fs'],DATA)==0xffffffff
   cases.append({'model':matched,'cold_SRAM_loss_and_torn_slot_fallback':True,'remember_directory_and_sort':True,'native_media_preflight':True})
   old=struct.pack('<3I',0x35474643,1,9)+config(6,seconds=5)[:796]
   write(b'A:\\9288CFG0.DAT',old+struct.pack('<I',zlib.crc32(old)));write(b'A:\\9288CFG1.DAT',b'bad')
  finally:g.close()
  g=CalibrationGuest(image,meta,disk,matched)
  try:
   assert g.call('runtime_settings_load')==1 and g.r.read(g.s['runtime_settings'],1060)==config(6,seconds=5,music_seconds=5)
   assert save(config(6,seconds=5,music_seconds=1))==1
   raw=read(b'A:\\9288CFG1.DAT');assert len(raw)==1076 and struct.unpack_from('<I',raw,4)[0]==2
   assert len(read(b'A:\\9288CFG0.DAT'))==812
   cases.append({'model':matched,'legacy_v1_migration_preserves_visual_timing':True,'independent_music_timing':True})
  finally:g.close()
 report={'scope':__doc__,'kernel_sha256':meta['output_sha256'],'cases':cases,'physical_device':False}
 (BUILD_DIR/'runtime-settings-qemu-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
 print('PASS native FAT settings in both cold model guests; fallback, wear, ownership, remembered state and media preflight')
if __name__=='__main__':main()
