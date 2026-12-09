"""Native GUI/ROS manager with real FAT metadata and isolated sector transport.
UI writes only the disposable FAT fixture, never the original NAND/device.
"""
import json,struct,time
from test_sd_candidate_qemu import TestRemote,DATA,RET,fat16_fixture

def exercise(r,qmp,out,kernel):
 r.__class__=TestRemote
 meta=json.loads(kernel.with_suffix('.json').read_text());s={k:int(v,16)for k,v in meta['symbols'].items()}
 disk=fat16_fixture();sector_io=[];metrics=[]
 # Font measurements stop GUI1 repeatedly. Model USB power for this long
 # UI session; idle/standby behaviour has its own dedicated regression.
 old_vbus=r.read(0x1000022,1);r.write(0x1000022,b'\x80')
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
 # Keep native GUI/ROS, directory scanner and FAT routines. Fence only
 # physical A-sector transport; the cold NAND image remains read-only.
 sector_pcs=(0x2081e62,0x2081ec0);yield_pc=0x2037720
 old_init=r.read(0x20803f6,4);r.write(0x20803f6,bytes.fromhex('046c4006'));r.write(RET,bytes.fromhex('4006'))
 for pc in sector_pcs:assert r.command(f'Z0,{pc:x},2')=='OK'
 def drive(stops):
  v=regs()
  for _ in range(10000):
   if v[16] in stops:return v
   if v[16] in sector_pcs:
    lba,n,buf=v[7:10];off=(lba-32+63)*512;n*=512;assert 0<=off<=len(disk)-n
    if v[16]==sector_pcs[0]:r.write(buf,disk[off:off+n])
    else:disk[off:off+n]=r.read(buf,n)
    sector_io.append((v[16],lba,n));v[4]=0;v[16]=RET;assert r.command('G'+struct.pack('<21I',*v).hex())=='OK'
   response=r.command('c');assert response.startswith(('T05','S05')),response;v=regs()
  raise AssertionError('excessive native FAT I/O')
 def settle():
  for _ in range(20):
   if regs()[16] in sector_pcs:
    assert r.command(f'Z0,{yield_pc:x},2')=='OK';drive({yield_pc,done});assert r.command(f'z0,{yield_pc:x},2')=='OK'
   qmp('cont');time.sleep(.2);qmp('stop')
   if regs()[16] not in sector_pcs and word(s['resource_manager_diagnostic']+60)==0:return
  raise AssertionError('native directory scan did not settle')
 def call(address,*args):
  assert r.command(f'Z0,{entry:x},2')=='OK';qmp('cont');time.sleep(.1)
  if qmp('query-status')['running']:key('f12')
  qmp('stop');saved=regs();assert saved[16]==entry,list(map(hex,saved));assert r.command(f'z0,{entry:x},2')=='OK'
  terminal=done+32;assert r.command(f'Z0,{terminal:x},2')=='OK'
  old=r.read(saved[18]-4,4);v=list(saved);v[16]=s[address]if isinstance(address,str)else address;v[18]-=4;v[6:10]=list(args)+[0]*(4-len(args))
  r.write(v[18],struct.pack('<I',terminal));assert r.command('G'+struct.pack('<21I',*v).hex())=='OK';result=drive({terminal})[4]
  r.write(saved[18]-4,old);assert r.command('G'+struct.pack('<21I',*saved).hex())=='OK';assert r.command(f'z0,{terminal:x},2')=='OK';return result
 def path(value):r.write(DATA,value.encode('gbk')+b'\0')
 def create(value):
  path(value);r.write(DATA+300,b'wb\0');h=call('fs_0',DATA,DATA+300);assert h,value;assert call('fs_1',h)==0
 def control_metrics(window,ids):
  for ident in ids:
   control=call(word(0x2000324+0x288),window,ident);assert control
   call(word(0x2000324+0xa4),control,DATA+600);x,y,right,bottom=struct.unpack('<4i',r.read(DATA+600,16))
   call(word(0x2000324+0x12c),control,DATA+300,64);caption=r.read(DATA+300,64).split(b'\0')[0]
   dc=call(word(0x2000324+0x320),control);assert dc
   height=call(word(0x2000324+0x4d0),dc);call(word(0x2000324+0x4d8),dc,DATA+300,len(caption),DATA+640)
   tw,th=struct.unpack('<2i',r.read(DATA+640,8));assert height==12 and tw+12<=right-x and th+10<=bottom-y,(ident,caption,tw,th,right,bottom,height)
   metrics.append({'id':ident,'caption':caption.decode('gbk'),'client':[right-x,bottom-y],'text':[tw,th],'font_height':height})
 assert call('fs_22')==0 and word(0x2391888)==1
 # The files are genuine FAT entries, not injected UI model rows.
 for name in ('学习资料','音乐','图片'):
  path('A:\\'+name);assert call('fs_12',DATA)==0
 for name in ('README.TXT','长文件名测试_abcdefghijklmnop.txt','BOOT.BMP','BOOT.GIF','BOOT.WAV','说明.txt','TEST.BIN','NOTES.TXT'):create('A:\\'+name)
 original_fonts=r.read(0x22930e0,8);dc_pool=tuple(word(0x2292adc+i*0xd4+8)for i in range(6))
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
 qmp('cont');time.sleep(.5);qmp('stop');settle()
 for _ in range(6):
  if regs()[16] in sector_pcs:settle()
  else:qmp('cont');time.sleep(.25);qmp('stop')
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
 assert word(diag+12)>=11 and word(diag+60)==0,'fixture directory did not finish scanning'
 control_metrics(window,range(100,108))
 from PIL import Image
 im=Image.open(out/'manager-through-system-launcher.png').convert('L');bar=im.getpixel((100,5));rows=[y for y in range(2,18)if any(im.getpixel((x,y))>bar+40 for x in range(4,56))]
 assert rows and min(rows)==4 and max(rows)==15,rows
 selected_pixels={im.getpixel((x,y))for y in range(70,82)for x in range(26,50)};assert len(selected_pixels)>1,'selected filename has no visible glyphs'
 shot('manager-main');qmp('cont')
 tap(140,32);qmp('stop');popup=word(0x22931dc)
 assert popup!=window,('manager action menu did not open',list(struct.unpack('<22I',r.read(diag,88))),hex(regs()[16]))
 shot('manager-actions');qmp('cont')
 key('down');key('ret');time.sleep(.2)
 # New... submenu -> Folder -> native editable-name dialog.
 key('ret');time.sleep(.3);qmp('stop')
 dialog=word(0x22931dc);shot('manager-name-dialog');assert dialog not in (0,window)
 control_metrics(dialog,(1,2))
 im=Image.open(out/'manager-name-dialog.png').convert('L');bar=im.getpixel((102,53));dialog_rows=[y for y in range(50,66)if any(im.getpixel((x,y))>bar+40 for x in range(6,66))];assert dialog_rows and min(dialog_rows)==52 and max(dialog_rows)==63,dialog_rows
 qmp('cont');key('esc');time.sleep(.3);qmp('stop')
 shot('manager-after-dialog-escape')
 assert word(0x22931dc)==window,{'active':hex(word(0x22931dc)),'manager':hex(window),'dialog':hex(dialog),'pc':hex(regs()[16]),'diag':list(struct.unpack('<20I',r.read(diag,80)))}
 qmp('cont');tap(10,206);qmp('stop')
 assert word(diag+6*4)==1,'multi-selection toggle did not respond'
 qmp('cont');tap(55,206);qmp('stop');assert word(diag+20)==word(diag+12),'select-all did not select every entry';shot('manager-multi-selected')
 command_count=word(diag+92)
 # Use distinct pen coordinates within the same button. An identical
 # absolute sample was not accepted in the isolated QEMU input fixture.
 qmp('cont');time.sleep(.7);tap(62,207);qmp('stop');assert word(diag+20)==0,('second select-all did not clear selection',command_count,list(struct.unpack('<24I',r.read(diag,96))),list(map(hex,regs())))
 qmp('cont')
 for _ in range(11):key('down')
 qmp('stop');assert word(diag+16)==11,('list keyboard navigation changed',list(struct.unpack('<22I',r.read(diag,88))),list(map(hex,regs())));shot('manager-long-names')
 qmp('cont')
 for _ in range(11):key('up')
 qmp('stop')
 # Turn multi-selection off and enter/leave a real folder, including an
 # empty-state view and the toolbar's native Up button.
 qmp('cont');tap(10,206);key('ret');qmp('stop');settle();assert r.read(word(diag+8),260).split(b'\0')[0]!=b'A:\\'
 shot('manager-empty-folder');qmp('cont');tap(100,32);qmp('stop');settle();assert r.read(word(diag+8),4)==b'A:\\\0'
 initial_count=word(diag+12)
 qmp('cont');tap(140,32);key('down');key('ret');key('ret');qmp('stop');new_dialog=word(0x22931dc);assert new_dialog!=window
 edit=call(word(0x2000324+0x288),new_dialog,11);r.write(DATA,'新建测试'.encode('gbk')+b'\0');call(word(0x2000324+0x130),edit,DATA)
 qmp('cont');tap(42,128);qmp('stop');settle();assert word(0x22931dc)==window and word(diag+12)==initial_count+1,'new folder not reflected in list'
 path('A:\\新建测试');assert call('fs_21',DATA,DATA+600)==0;shot('manager-created-folder')
 # All remaining operations are still reachable through More.
 qmp('cont');tap(138,33)
 for _ in range(5):key('down')
 key('ret');qmp('stop');assert word(0x22931dc)!=window;shot('manager-more-actions');qmp('cont');key('esc');qmp('stop');assert word(0x22931dc)==window
 qmp('cont');key('esc');qmp('stop');drive({done})
 assert regs()[16]==done,[hex(v)for v in regs()]
 assert word(diag+4)==0,'manager did not clean up its window'
 assert r.read(0x22930e0,8)==original_fonts,'manager did not restore the original fonts'
 r.write(saved[18]-4,stack);assert r.command('G'+struct.pack('<21I',*saved).hex())=='OK'
 qmp('cont');time.sleep(.2);qmp('stop');shot('manager-closed')
 dc_after=tuple(word(0x2292adc+i*0xd4+8)for i in range(6));assert dc_after==dc_pool,('manager leaked a drawing handle',dc_pool,dc_after)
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
  'storage':'isolated FAT16 A-sector fixture; actual native scanner/metadata execute; recursive A/B transactions also covered by manager-qemu-validation.json',
  'fixture_entries':initial_count,'sector_operations':len(sector_io),'button_text_metrics':metrics,'caption_glyph_y':[min(rows),max(rows)],'dialog_caption_glyph_y':[min(dialog_rows),max(dialog_rows)],'font_and_dc_pool_restored':True,
  'list_checks':['real Chinese and long-name FAT entries','selected filename visible','native touch toolbar/menu/name dialog','multi-select and select-all/clear','keyboard scrolling','enter folder and native Up','empty-state view','create folder and native list refresh','More actions remain reachable'],
  'input_scope':'QMP physical-pen fixture uses distinct coordinates between taps; repeated identical absolute samples not accepted; physical-device input pending',
  'entry':'system launcher resource-manager builtin record at '+hex(manager_slot)+'; time setup record/export remain native',
  'entry_slot':hex(manager_slot),
  'time_setup':{'entry':'0x0206b0fa','window_proc':'0x0206aca8','window':hex(time_window),'native_returned':True},
  'fixture':'builtin record entry called at native GUI1 GetMessage epilogue; all UI, timer, heap and ROS code execute'}
 (out/'manager-runtime-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
 for pc in sector_pcs:assert r.command(f'z0,{pc:x},2')=='OK'
 r.write(0x20803f6,old_init)
 r.write(0x1000022,old_vbus)
 return report
