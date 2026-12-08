"""Native settings/version page: actual model/tag delivery, scrolling and close."""
import json,struct,time

def exercise(r,qmp,out,kernel):
 meta=json.loads(kernel.with_suffix('.json').read_text())
 def word(a):return struct.unpack('<I',r.read(a,4))[0]
 def regs():return list(struct.unpack('<21I',bytes.fromhex(r.command('g'))))
 def key(name):qmp('send-key',{'keys':[{'type':'qcode','data':name}],'hold-time':80});time.sleep(.25)
 def tap(x,y):
  qmp('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':x*32767//159}},{'type':'abs','data':{'axis':'y','value':y*32767//239}},{'type':'btn','data':{'button':'left','down':True}}]});time.sleep(.15)
  qmp('input-send-event',{'events':[{'type':'btn','data':{'button':'left','down':False}}]});time.sleep(.35)
 def shot(name):
  qmp('stop');qmp('screendump',{'filename':str((out/(name+'.ppm')).resolve())})
  from PIL import Image
  Image.open(out/(name+'.ppm')).save(out/(name+'.png'))
 entry,done=0x2037a6e,0x27ef800
 assert r.command(f'Z0,{entry:x},2')=='OK'
 assert r.command(f'Z0,{done:x},2')=='OK'
 qmp('cont');time.sleep(.1)
 if qmp('query-status')['running']:key('a')
 time.sleep(.2);qmp('stop');saved=regs();assert saved[16]==entry,[hex(v)for v in saved]
 assert r.command(f'z0,{entry:x},2')=='OK'
 launched=word(int(meta['system_info']['settings_entry_slot'],16));assert launched==0x205fae6
 stack=r.read(saved[18]-4,4);v=list(saved);v[16]=launched;v[18]-=4;v[6:10]=[0]*4
 r.write(v[18],struct.pack('<I',done));assert r.command('G'+struct.pack('<21I',*v).hex())=='OK'
 qmp('cont');time.sleep(1);qmp('stop');settings=word(0x22931dc)
 shot('system-info-settings');qmp('cont')
 for i in range(5):key('down')
 # Stop immediately before the real native SendMessage to the dictview,
 # after the patched R9 load. No synthetic text/window is injected.
 qmp('stop');assert r.command('Z0,2060246,2')=='OK';qmp('cont');key('ret');qmp('stop')
 value=regs();assert value[16]==0x2060246,[hex(v)for v in value]
 body=int(meta['system_info']['text'],16)
 assert value[7]==0x80a and value[9]==body,[hex(v)for v in value]
 expected_model='BBK V600' if word(0x2415000+668)==2 else 'BBK 9288S'
 prefix=('机型：'+expected_model+'\r\n系统版本：\r\n'+meta['release_tag']+'\r\n\r\n').encode('gbk')
 import config
 original=config.SOURCE.read_bytes();start=0x216d68+64
 original_body=original[start:original.index(0,start)]
 expected=prefix+original_body+b'\0'
 assert len(expected)<=meta['system_info']['text_capacity']
 assert r.read(body,len(expected))==expected,'native dictview received stale model/version'
 # Original nearby help and copyright data stay untouched.
 assert r.command('z0,2060246,2')=='OK';qmp('cont');time.sleep(.5);qmp('stop')
 window=word(0x22931dc);assert window not in (0,settings)
 assert word(window+0x74)==0x206000c,'wrong native version subpage'
 shot('system-info');qmp('cont')
 # Scroll the original description and return, exercising the original widget.
 key('down');key('up');qmp('stop');shot('system-info-after-scroll');qmp('cont')
 tap(150,10);qmp('stop');assert word(0x22931dc)==settings
 qmp('cont');key('esc');time.sleep(.5);qmp('stop');shot('system-info-settings-closed');assert regs()[16]==done,([hex(v)for v in regs()],hex(word(0x22931dc)),hex(settings))
 r.write(saved[18]-4,stack);assert r.command('G'+struct.pack('<21I',*saved).hex())=='OK'
 assert r.command(f'z0,{done:x},2')=='OK';qmp('cont');time.sleep(.2);qmp('stop')
 report={'kernel_sha256':meta['output_sha256'],'release_tag':meta['release_tag'],
  'model':expected_model,'cached_board':word(0x2415000+668),
  'entry':'native system settings builtin '+meta['system_info']['settings_entry_slot']+', then Version Information selected with native keys',
  'fixture':'settings entry invoked at GUI1 GetMessage return; native GUI/ROS, text renderer and physical QMP keys/touch execute',
  'window':hex(window),'text_bytes':len(expected),
  'cases':['real native dictview SendMessage receives detected model and complete tag',
   'original product description retained','native scroll','close version subpage to settings','close settings returns normally'],
  'hardware_verified':False}
 (out/'system-info-runtime-validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
 return report
