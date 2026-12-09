"""C33 task snapshots, guarded WM_CLOSE and the actual native AudioStop.

Window/TCB/audio records are fixtures; ROS locks, PostMessage, driver status
and set_flg boundaries are intercepted. No audio hardware or file is opened.
"""
import json,struct
from build_sd_candidate import BUILD_DIR,CANDIDATE_NAME
from verify_model_backlight_qemu import Guest
from model_fixture import inject_loader

def main():
 image=BUILD_DIR/(CANDIDATE_NAME+'.bin');meta=json.loads(image.with_suffix('.json').read_text());s={k:int(v,16)for k,v in meta['symbols'].items()};records=[]
 for matched in (False,True):
  g=Guest(image);r=g.r;calls=[];base=0x231a2c8;data=0x27e0000
  def word(a):return struct.unpack('<I',r.read(a,4))[0]
  def put(a,v):r.write(a,struct.pack('<I',v))
  def lock(v):v[17]=0;r.write(0x2319e01,b'\x03');return 0
  def unlock(v):v[17]=0x10;r.write(0x2319e01,b'\0');return 0
  def post(v):assert v[6:10]==[0x2451000,0x66,0,0];calls.append('WM_CLOSE');return 0
  def audio(v):assert v[6]==1;r.write(v[7],struct.pack('<16I',1|(2<<16),*([0]*15)));return 1
  def flag(v):assert v[6:8]==[7,1];calls.append('native AudioStop set_flg');return 0
  try:
   if matched:inject_loader(r)
   g.call(int(meta['bootstrap'],16),stop=0x200468a)
   assert g.call(s['board_kind'])==(2 if matched else 1)
   for a in (0x22523f8,0x225243c,0x2252440):put(a,base)
   put(0x2319df8,base+72);put(base+72+24,0x203863e);r.write(0x2319e00,bytes(2));r.write(0x231962c,b'\xff'*640)
   handlers={0x20927de:lock,0x2092808:unlock,0x2037f76:post,0x208897e:audio,word(0x2000abc):flag}
   for a in handlers:assert r.command(f'Z0,{a:x},2')=='OK'
   def call(name,args):return r.invoke4(s[name],args,handlers=handlers,psr=0x10)[0]
   assert call('tm_collect',(data,0))==0 and word(data)==8
   original_tcbs=r.read(base,9*72)
   for i in range(8):assert call('tm_end',(data+8+i*88,0))==0xfffffffe
   assert r.read(base,9*72)==original_tcbs and not calls
   # One real adapter snapshot and native close packet, then a changed title.
   put(0x22931e4,0x2451000);put(0x2451000,0x110001);put(0x2451074,0x206aaaa);put(0x2451078,0x2451800);put(0x24510dc,0x2293138);r.write(0x2451800,b'Candidate\0')
   assert call('tm_collect',(data,0))==0 and word(data)==9
   assert call('tm_end',(data+8,0))==0 and calls==['WM_CLOSE']
   r.write(0x2451800,b'Changed\0');assert call('tm_end',(data+8,0))==0xfffffffd
   for name in ('theme_start_proc','theme_status_proc'):
    put(0x2451074,s[name]);assert call('tm_collect',(data,0))==0 and word(data)==8,'themed shell window became killable'
   put(0x2451074,0x206aaaa);assert call('tm_collect',(data,0))==0 and word(data)==9
   # AudioStop itself executes from the pinned ROM. Only its ROS wake is a
   # fixture; the backend record reaches STOPPED and its handle is retained.
   put(0x231962c,0x27e9000);put(0x2319630,0);put(0x2319634,0);put(0x2319638,2);put(0x23198ac,0)
   assert call('tm_collect',(data,0))==0 and word(data)==10
   row=data+8+9*88;assert word(row)==2 and word(row+4)==1
   assert call('tm_end',(row,0))==0 and word(0x2319638)==1 and word(0x231962c)==0x27e9000
   assert calls==['WM_CLOSE','native AudioStop set_flg']
   put(0x231962c,0x27ea000);assert call('tm_end',(row,0))==0xfffffffd
   assert r.read(base,9*72)==original_tcbs
   records.append({'known_600_fixture':matched,'cases':['eight ROS slots','all core slots reject ending without TCB writes','application close message','stale caption rejected','native AudioStop reaches STOPPED with handle retained','replaced audio handle rejected'],'native_calls':calls})
  finally:g.close()
 report={'kernel_sha256':meta['output_sha256'],'scope':__doc__,'cases':records,'hardware_verified':False}
 (BUILD_DIR/'task-manager-qemu-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
 print('PASS task manager C33 snapshots/protection/WM_CLOSE and native AudioStop on both model fixtures')

if __name__=='__main__':main()
