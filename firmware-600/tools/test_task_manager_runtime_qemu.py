"""Native tools icon, task-manager tabs and real ROS Debug cleanup.

Controller-only Debug stubs are the same boundary as the existing UI test.
Native ROS scheduling, GUI, heap, input and the Debug file-hook cleanup run.
"""
import json,struct,time

def exercise(r,qmp,out,kernel,launcher_probe_skipped=False):
 meta=json.loads(kernel.with_suffix('.json').read_text());s={k:int(v,16)for k,v in meta['symbols'].items()}
 def word(a):return struct.unpack('<I',r.read(a,4))[0]
 def regs():return list(struct.unpack('<21I',bytes.fromhex(r.command('g'))))
 def key(name):qmp('send-key',{'keys':[{'type':'qcode','data':name}],'hold-time':80});time.sleep(.3)
 def tap(x,y):
  qmp('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':x*32767//159}},{'type':'abs','data':{'axis':'y','value':y*32767//239}},{'type':'btn','data':{'button':'left','down':True}}]});time.sleep(.2)
  qmp('input-send-event',{'events':[{'type':'btn','data':{'button':'left','down':False}}]});time.sleep(.4)
 def shot(name):
  qmp('stop');qmp('screendump',{'filename':str((out/(name+'.ppm')).resolve())})
  from PIL import Image
  Image.open(out/(name+'.ppm')).save(out/(name+'.png'))
 def begin(address,done,args=()):
  entry=0x2037a6e
  assert r.command(f'Z0,{entry:x},2')=='OK';assert r.command(f'Z0,{done:x},2')=='OK'
  qmp('cont');time.sleep(.1)
  if qmp('query-status')['running']:key('f12')
  time.sleep(.2);qmp('stop');saved=regs();assert saved[16]==entry,[hex(v)for v in saved]
  assert r.command(f'z0,{entry:x},2')=='OK';old=r.read(saved[18]-4,4);v=list(saved);v[16]=address;v[18]-=4;v[6:10]=list(args)+[0]*(4-len(args))
  r.write(v[18],struct.pack('<I',done));assert r.command('G'+struct.pack('<21I',*v).hex())=='OK'
  qmp('cont');time.sleep(.3);qmp('stop');return saved,old
 def finish(frame,done):
  saved,old=frame;after=regs();assert after[16]==done,[hex(v)for v in after]
  r.write(saved[18]-4,old);assert r.command('G'+struct.pack('<21I',*saved).hex())=='OK'
  assert r.command(f'z0,{done:x},2')=='OK';return after[4]
 def answer_dialog(identifier):
  dialog=word(0x22931dc)
  assert dialog and dialog!=word(s['task_manager_diagnostic']+4)
  assert finish(begin(0x2037f76,0x27efd00,(dialog,0x120,identifier,0)),0x27efd00)==0
  qmp('cont');time.sleep(.6);qmp('stop')
 keyboard=r.read(0x20000a8,4);base=word(0x22523f8);stubs={}
 for name in ('usb_platform_claim','usb_platform_check','usb_platform_release','usb_start','usb_attach','usb_poll','usb_get_dtr','usb_get_session','usb_stop','usb_receive'):
  stubs[s[name]]=r.read(s[name],4);r.write(s[name],bytes.fromhex('046c4006'))
 try:
  assert finish(begin(s['debug_start'],0x27ef900),0x27ef900)==0;qmp('cont');time.sleep(3);qmp('stop')
  assert word(s['debug_state'])==2 and word(s['debug_error'])==0,(word(s['debug_state']),hex(word(s['debug_error'])),[hex(v)for v in regs()])
  # Actual native home -> Tools -> last icon. No direct task_manager call.
  qmp('cont');tap(144,36)
  for _ in range(6):key('down')
  qmp('stop');shot('task-manager-tools')
  assert word(0x23808f8)==7,'native tools category did not gain its seventh entry'
  qmp('cont');key('ret');time.sleep(.5);qmp('stop');diag=s['task_manager_diagnostic'];window=word(diag+4)
  shot('task-manager-background')
  assert window and window==word(0x22931dc),('task manager icon did not launch',hex(window),[hex(v)for v in regs()])
  assert word(diag+12)==1 and word(diag+16)==1,'Debug background row missing'
  # System tab shows all eight ROS slots; core GUI cannot be ended.
  qmp('cont');tap(132,27);qmp('stop');shot('task-manager-system')
  assert word(diag+12)==2 and word(diag+16)==8
  before=r.read(base+72,72);qmp('cont');tap(60,209);qmp('stop')
  assert word(0x22931dc)!=window,'protected-task explanation did not open'
  answer_dialog(1);assert word(0x22931dc)==window;assert word(diag+48)==0
  assert word(base+72+24)==0x203863e and r.read(0x20000a8,4)==keyboard
  # Background tab -> End -> native confirmation -> normal Debug cleanup.
  qmp('cont');tap(75,27);tap(60,209);qmp('stop');shot('task-manager-stop-confirmation')
  assert word(0x22931dc)!=window
  answer_dialog(6);qmp('cont');time.sleep(1);qmp('stop');shot('task-manager-after-stop')
  assert word(s['debug_state'])==4 and word(s['debug_error'])==0,(word(s['debug_state']),hex(word(s['debug_error'])))
  assert word(diag+48)==1 and word(diag+36)==0,'task-manager ending was not accepted'
  assert r.read(base+8*72+63,1)[0]&16,'Debug worker did not exit natively'
  assert word(s['owner'])==0 and r.read(0x20000a8,4)==keyboard
  qmp('cont');key('esc');qmp('stop');assert word(diag+4)==0
  # A real native time-setup window is an ordinary application fixture.
  # Launch the manager over its GetMessage loop, request its exit, then let
  # the original loop run its own normal cleanup after the manager closes.
  time_done,manager_done=0x27efb00,0x27efc00
  time_frame=begin(0x206b0fa,time_done);time_window=word(0x22931dc)
  assert time_window and word(time_window+0x74)==0x206aca8
  manager_frame=begin(word(int(meta['task_manager']['entry_slot'],16)),manager_done)
  assert word(diag+4);qmp('cont');tap(20,27);qmp('stop');shot('task-manager-applications')
  assert word(diag+12)==0 and word(diag+16)>=1
  qmp('cont');tap(60,209);qmp('stop');answer_dialog(6)
  assert word(diag+36)==0 and word(diag+40)==1,'native application close request failed'
  if word(diag+4):qmp('cont');key('esc');qmp('stop')
  assert word(diag+4)==0;finish(manager_frame,manager_done)
  qmp('cont');time.sleep(.6);qmp('stop');finish(time_frame,time_done)
  report={'kernel_sha256':meta['output_sha256'],'launcher_probe_skipped':launcher_probe_skipped,'entry':'physical QMP touch on native Tools tab, Down/Enter selects new task-manager icon',
   'cases':['all six existing tools preserved plus seventh task-manager icon','real background Debug row','eight ROS slots and protected core GUI','native stop confirmation via dialog command','Debug STOPPED/error0 and task8 dormant via cleanup','native task-manager close','ordinary native time-setup application handles WM_CLOSE and returns after cleanup'],
   'controller_only_stubs':list(stubs),'hardware_verified':False,'scope':__doc__}
  (out/'task-manager-runtime-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
  return report
 finally:
  for address,data in stubs.items():r.write(address,data)
