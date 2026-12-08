"""Full native GUI/ROS manager window, menus and text dialog; no storage-write acceptance."""
import json,struct,time

def exercise(r,qmp,out,kernel):
 meta=json.loads(kernel.with_suffix('.json').read_text());s={k:int(v,16)for k,v in meta['symbols'].items()}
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
 # Resolve the resource-manager record used by the system launcher. Calling
 # the symbol directly hid alpha.14's incorrect builtin-record offset.
 manager_slot=int(meta.get('task_manager',{}).get('resource_manager_slot','0x21e8a0c'),16)
 launched=word(manager_slot)
 stack=r.read(saved[18]-4,4);v=list(saved);v[16]=launched;v[18]-=4;v[6:10]=[0]*4
 r.write(v[18],struct.pack('<I',done));assert r.command('G'+struct.pack('<21I',*v).hex())=='OK'
 qmp('cont');time.sleep(2);qmp('stop')
 diag=s['resource_manager_diagnostic'];window=word(diag+4)
 shot('manager-through-system-launcher')
 (out/'manager-launch-route.json').write_text(json.dumps({'kernel_sha256':meta['output_sha256'],
  'builtin_entry_slot':hex(manager_slot),'resolved_entry':hex(launched),
  'time_setup_builtin':hex(word(0x21e8b64)),'time_setup_export':hex(word(0x2000a5c)),
  'expected_entry':hex(s['resource_manager']),'active_window':hex(word(0x22931dc)),
  'manager_window':hex(window)},indent=2)+'\n',encoding='utf-8',newline='\n')
 assert launched==s['resource_manager'],'system launcher still opens the legacy resource manager'
 assert word(0x21e8b64)==word(0x2000a5c)==0x206b0fa,'resource-manager patch changed native time setup'
 assert window and window==word(0x22931dc),([hex(x)for x in regs()],hex(window),hex(word(0x22931dc)))
 assert r.read(word(diag+8),4)==b'A:\\\0'
 shot('manager-main');qmp('cont')
 tap(140,45);qmp('stop');popup=word(0x22931dc)
 assert popup!=window,'manager action menu did not open'
 shot('manager-actions');qmp('cont')
 key('down');key('ret');time.sleep(.2)
 # New... submenu -> Folder -> native editable-name dialog.
 key('ret');time.sleep(.3);qmp('stop')
 dialog=word(0x22931dc);shot('manager-name-dialog');assert dialog not in (0,window)
 qmp('cont');key('esc');time.sleep(.3);qmp('stop')
 shot('manager-after-dialog-escape')
 assert word(0x22931dc)==window,{'active':hex(word(0x22931dc)),'manager':hex(window),'dialog':hex(dialog),'pc':hex(regs()[16]),'diag':list(struct.unpack('<20I',r.read(diag,80)))}
 qmp('cont');tap(10,206);qmp('stop')
 assert word(diag+6*4)==1,'multi-selection toggle did not respond'
 qmp('cont');key('esc');time.sleep(.5);qmp('stop')
 assert regs()[16]==done,[hex(v)for v in regs()]
 assert word(diag+4)==0,'manager did not clean up its window'
 r.write(saved[18]-4,stack);assert r.command('G'+struct.pack('<21I',*saved).hex())=='OK'
 qmp('cont');time.sleep(.2);qmp('stop');shot('manager-closed')
 # The adjacent builtin is time setup, not another resource-manager alias.
 # Open its native window and close it through the normal titlebar control.
 assert r.command(f'Z0,{entry:x},2')=='OK'
 qmp('cont');time.sleep(.1)
 if qmp('query-status')['running']:key('a')
 time.sleep(.2);qmp('stop');time_saved=regs();assert time_saved[16]==entry
 assert r.command(f'z0,{entry:x},2')=='OK'
 time_stack=r.read(time_saved[18]-4,4);v=list(time_saved)
 v[16]=word(0x21e8b64);v[18]-=4;v[6:10]=[0]*4
 r.write(v[18],struct.pack('<I',done));assert r.command('G'+struct.pack('<21I',*v).hex())=='OK'
 qmp('cont');time.sleep(1);qmp('stop');time_window=word(0x22931dc)
 assert time_window and word(time_window+0x74)==0x206aca8,'time setup did not open its native window'
 assert word(diag+4)==0,'time setup incorrectly opened the resource manager'
 shot('manager-time-setup-preserved');qmp('cont');tap(150,10);qmp('stop')
 assert regs()[16]==done,'native time setup did not close normally'
 r.write(time_saved[18]-4,time_stack);assert r.command('G'+struct.pack('<21I',*time_saved).hex())=='OK'
 assert r.command(f'z0,{done:x},2')=='OK'
 qmp('cont');time.sleep(.2);qmp('stop')
 report={'scope':__doc__,'kernel_sha256':meta['output_sha256'],'window':hex(window),
  'cases':['native window and path','touch action menu','native new-folder submenu/name edit dialog','Escape closes name dialog','touch multi-select','root Escape closes and releases window'],
  'storage':'full-boot A_ready may remain 0; actual A/B metadata and file transactions are covered by manager-qemu-validation.json',
  'entry':'system launcher resource-manager builtin record at '+hex(manager_slot)+'; time setup record/export remain native',
  'entry_slot':hex(manager_slot),
  'time_setup':{'entry':'0x0206b0fa','window_proc':'0x0206aca8','window':hex(time_window),'native_returned':True},
  'fixture':'builtin record entry called at native GUI1 GetMessage epilogue; all UI, timer, heap and ROS code execute'}
 (out/'manager-runtime-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
 return report
