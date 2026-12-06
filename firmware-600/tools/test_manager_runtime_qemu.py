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
 stack=r.read(saved[18]-4,4);v=list(saved);v[16]=s['resource_manager'];v[18]-=4;v[6:10]=[0]*4
 r.write(v[18],struct.pack('<I',done));assert r.command('G'+struct.pack('<21I',*v).hex())=='OK'
 qmp('cont');time.sleep(2);qmp('stop')
 diag=s['resource_manager_diagnostic'];window=word(diag+4)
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
 assert r.command(f'z0,{done:x},2')=='OK'
 qmp('cont');time.sleep(.2);qmp('stop');shot('manager-closed')
 report={'scope':__doc__,'kernel_sha256':meta['output_sha256'],'window':hex(window),
  'cases':['native window and path','touch action menu','native new-folder submenu/name edit dialog','Escape closes name dialog','touch multi-select','root Escape closes and releases window'],
  'storage':'full-boot A_ready may remain 0; actual A/B metadata and file transactions are covered by manager-qemu-validation.json',
  'fixture':'manager entry injected at native GUI1 GetMessage epilogue; all UI, timer, heap and ROS code execute'}
 (out/'manager-runtime-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
 return report
