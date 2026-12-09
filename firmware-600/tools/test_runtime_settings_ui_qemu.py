"""Native GUI/ROS settings, BMP decoder and splash; isolated A sector fixture.
The real window loop, drawing, input and audio-call ownership execute. Music
controller calls are fenced for ABI/cleanup checks, not acoustic acceptance.
"""
import json,struct,time,zlib,io
from test_sd_candidate_qemu import fat16_fixture,DATA,RET,TestRemote
from test_runtime_settings_qemu import config

def exercise(r,qmp,out,kernel):
 r.__class__=TestRemote # Chunk large GDB packets; same connected Remote socket.
 meta=json.loads(kernel.with_suffix('.json').read_text());s={k:int(v,16)for k,v in meta['symbols'].items()};disk=fat16_fixture();sector_io=[];audio_calls=[];button_metrics=[]
 def word(a):return struct.unpack('<I',r.read(a,4))[0]
 def put(a,v):r.write(a,struct.pack('<I',v))
 def regs():return list(struct.unpack('<21I',bytes.fromhex(r.command('g'))))
 def setregs(v):assert r.command('G'+struct.pack('<21I',*v).hex())=='OK'
 def key(name):qmp('send-key',{'keys':[{'type':'qcode','data':name}],'hold-time':80});time.sleep(.25)
 def tap(x,y):
  qmp('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':x*32767//159}},{'type':'abs','data':{'axis':'y','value':y*32767//239}},{'type':'btn','data':{'button':'left','down':True}}]});time.sleep(.15)
  qmp('input-send-event',{'events':[{'type':'btn','data':{'button':'left','down':False}}]});time.sleep(.3)
 def shot(name):
  qmp('stop');qmp('screendump',{'filename':str((out/(name+'.ppm')).resolve())})
  from PIL import Image
  Image.open(out/(name+'.ppm')).save(out/(name+'.png'))
 def title_bounds(name):
  from PIL import Image
  im=Image.open(out/(name+'.png')).convert('L');bg=im.getpixel((100,5));body=im.getpixel((100,20))
  rows=[y for y in range(2,18)if any(im.getpixel((x,y))>bg+40 for x in range(4,56))]
  assert rows and min(rows)==4 and max(rows)==15,(name,rows)
  assert all(im.getpixel((x,y))==body for y in (18,19)for x in range(4,136)),'old title overhang remains'
  return [min(rows),max(rows)]
 sector_pcs=(0x2081e62,0x2081ec0);yield_pc=0x2037720;done=0x27ef600;entry=0x2037a6e
 old_init=r.read(0x20803f6,4);r.write(0x20803f6,bytes.fromhex('046c4006'));r.write(RET,bytes.fromhex('4006'))
 for pc in sector_pcs:assert r.command(f'Z0,{pc:x},2')=='OK'
 def handle(v):
  pc=v[16]
  if pc in sector_pcs:
   lba,n,buf=v[7:10];off=(lba-32+63)*512;n*=512;assert 0<=off<=len(disk)-n
   if pc==sector_pcs[0]:r.write(buf,disk[off:off+n])
   else:disk[off:off+n]=r.read(buf,n)
   sector_io.append((pc,lba,n));v[4]=0;v[16]=RET;setregs(v);return True
  return False
 def drive(stops):
  v=regs()
  if v[16] in stops:return v
  handle(v)
  for _ in range(10000):
   response=r.command('c');assert response.startswith(('T05','S05')),response;v=regs()
   if v[16] in stops:return v
   if handle(v):continue
   raise AssertionError(('unexpected PC',list(map(hex,v))))
  raise AssertionError('excessive native I/O')
 def begin(address,args=(),terminal=done):
  assert r.command(f'Z0,{entry:x},2')=='OK';qmp('cont');time.sleep(.1)
  if qmp('query-status')['running']:key('f12')
  qmp('stop');saved=regs();assert saved[16]==entry,[hex(v)for v in saved]
  assert r.command(f'z0,{entry:x},2')=='OK';assert r.command(f'Z0,{terminal:x},2')=='OK'
  old=r.read(saved[18]-4,4);v=list(saved);v[16]=address;v[18]-=4;v[6:10]=list(args)+[0]*(4-len(args));r.write(v[18],struct.pack('<I',terminal));setregs(v);return saved,old,terminal
 def finish(frame):
  saved,old,terminal=frame;assert regs()[16]==terminal,list(map(hex,regs()));result=regs()[4];r.write(saved[18]-4,old);setregs(saved);assert r.command(f'z0,{terminal:x},2')=='OK';return result
 def call(address,*args):
  frame=begin(s[address]if isinstance(address,str)else address,args,done+32);drive({done+32});return finish(frame)
 def button_labels(window,ids):
  # Measure native text and the real control client area, including padding.
  # Inspect each control's own DC without allocating another surface.
  for ident in ids:
   control=call(word(0x2000324+0x288),window,ident)
   call(word(0x2000324+0xa4),control,DATA+700)
   x,y,right,bottom=struct.unpack('<4i',r.read(DATA+700,16));width,height=right-x,bottom-y
   r.write(DATA+600,bytes(64));call(word(0x2000324+0x12c),control,DATA+600,64)
   caption=r.read(DATA+600,64).split(b'\0',1)[0]
   dc=call(word(0x2000324+0x320),control);assert dc,'native private client DC missing'
   font_height=call(word(0x2000324+0x4d0),dc);call(word(0x2000324+0x4d8),dc,DATA+600,len(caption),DATA+740)
   text_width,text_height=struct.unpack('<2i',r.read(DATA+740,8))
   assert font_height==12 and text_width+12<=width and text_height+10<=height,(ident,caption,width,height,text_width,text_height,font_height)
   button_metrics.append({'caption':caption.decode('gbk'),'client':[width,height],'text':[text_width,text_height],'font_height':font_height})
 def create(path,data):
  r.write(DATA,path+b'\0');r.write(DATA+300,b'wb\0');h=call('fs_0',DATA,DATA+300);assert h
  r.write(DATA+1024,data);assert call('fs_3',DATA+1024,1,len(data),h)==len(data);assert call('fs_1',h)==0
 def ui_yield():
  assert r.command(f'Z0,{yield_pc:x},2')=='OK';v=drive({yield_pc,done});assert r.command(f'z0,{yield_pc:x},2')=='OK';return v
 def resume_input(fn):qmp('cont');fn();qmp('stop')
 audio_pcs=(0x2087cd8,0x20884dc,0x20888b6,0x208815e,0x208897e)
 def audio(v):
  pc=v[16];assert pc in audio_pcs,list(map(hex,v));audio_calls.append((pc,v[6],v[7]))
  if pc==audio_pcs[0]:
   raw=struct.unpack('<8I',r.read(v[6],32));assert raw[0:2]==(2,1) and not any(raw[3:7]);assert r.read(raw[2],12)==b'A:\\BOOT.WAV\0';v[4]=4
  elif pc==audio_pcs[4]:
   r.write(v[7],struct.pack('<16I',0x20001,*([0]*15)));v[4]=1
  else:
   assert v[6]==4
   if pc==audio_pcs[1]:assert struct.unpack('<3I',r.read(v[7],12))==(0,0,1)
   v[4]=1
  v[16]=RET;setregs(v)
 def audio_run(stops):
  v=regs()
  if v[16] in audio_pcs:audio(v)
  for _ in range(10000):
   response=r.command('c');assert response.startswith(('T05','S05')),response;v=regs();pc=v[16]
   if pc in stops:return v
   if handle(v):continue
   audio(v)
  raise AssertionError('music did not return')

 try:
  assert call('fs_22')==0 and word(0x2391888)==1
  assert call('runtime_settings_load')==1
  # Strongly contrasting checker image: actual native decoder + bitmap fill.
  w,h=160,240;pixels=b''.join((b'\0\0\0' if (x//20+y//20)%2 else b'\xff\xff\xff')for y in range(h)for x in range(w))
  bmp=struct.pack('<2sIHHI',b'BM',54+len(pixels),0,0,54)+struct.pack('<IiiHHIIiiII',40,w,h,1,24,0,len(pixels),0,0,0,0)+pixels
  create(b'A:\\BOOT.BMP',bmp)
  pcm=bytes(160);wav=b'RIFF'+struct.pack('<I',36+len(pcm))+b'WAVEfmt '+struct.pack('<IHHIIHH',16,1,1,8000,16000,2,16)+b'data'+struct.pack('<I',len(pcm))+pcm;create(b'A:\\BOOT.WAV',wav)
  longname='开机图片测试超长文件名称_abcdefghijklmnop.BMP'.encode('gbk')
  r.write(DATA+4096,config(7,picture=b'A:\\'+longname));assert call('runtime_settings_save',DATA+4096)==1
  from PIL import Image
  gif=io.BytesIO();a=Image.new('RGB',(160,240),'black');b=Image.new('RGB',(160,240),'white')
  a.save(gif,format='GIF',save_all=True,append_images=[b],duration=200,loop=0,disposal=1)
  create(b'A:\\BOOT.GIF',gif.getvalue())
  # Actual original System Settings builtin, native icon list and dispatcher.
  menu_frame=begin(word(int(meta['runtime_settings']['entry_slot'],16)));ui_yield()
  qmp('cont');time.sleep(.4);qmp('stop');native=word(0x22931dc);listbox=word(0x22f8574)
  assert word(s['settings_ui_diagnostic']+20)==15
  assert call(0x2038024,listbox,0xf18b,0,0)==15
  assert word(0x23808f8)==6 or word(0x23808f8)==7 # No separate eighth Tools icon.
  def page(index):
   assert call(0x2038024,listbox,0xf186,index,0)!=0xffffffff
   qmp('cont');key('ret');qmp('stop')
   if regs()[16] in sector_pcs:ui_yield()
   shot('native-settings-page-'+str(index))
   assert word(s['settings_ui_diagnostic']+4) and word(0x22931dc)!=native,(struct.unpack('<16I',r.read(s['settings_ui_diagnostic'],64)),struct.unpack('<9I',r.read(s['runtime_settings_diagnostic'],36)))
  initial_dc_pool=tuple(word(0x2292adc+i*0xd4+8)for i in range(6))
  original_sbc_font=word(0x22930e0);original_font=word(0x22930e4)
  diag=s['settings_ui_diagnostic'];page(11);shot('settings-power');window=word(diag+4);cfg=word(diag+8);before=word(s['runtime_usb_light']);small_font=word(0x22930e4);assert small_font!=original_font
  resume_input(lambda:tap(65,94));assert word(cfg)==6 and word(s['runtime_usb_light'])==before
  io_before=len(sector_io);resume_input(lambda:tap(115,207));assert word(diag+4)==0 and word(0x22931dc)==native and word(s['runtime_usb_light'])==before and len(sector_io)==io_before and word(0x22930e4)==original_font and word(0x22930e0)==original_sbc_font
  page(11);resume_input(lambda:tap(65,94));qmp('cont');tap(30,207);qmp('stop')
  if regs()[16] in sector_pcs:ui_yield()
  qmp('cont');time.sleep(.4);qmp('stop')
  shot('settings-save-state')
  assert word(diag+16)==1 and word(s['runtime_usb_light'])==0 and word(diag+4)==0,(struct.unpack('<16I',r.read(diag,64)),struct.unpack('<9I',r.read(s['runtime_settings_diagnostic'],36)),hex(regs()[16]))
  page(13);shot('settings-main');window=word(diag+4);assert word(0x22930e4)==small_font
  # Original, still picture and GIF share one native mode dropdown.
  staged=word(diag+8);assert not (word(staged)&8)
  from PIL import Image
  display_art=Image.open(out/'settings-main.png').convert('L');display_bg=display_art.getpixel((14,26))
  display_dark=sum(display_art.getpixel((x,y))<70 for y in range(24,78)for x in range(12,150))
  display_light=sum(display_art.getpixel((x,y))>display_bg+20 for y in range(24,78)for x in range(12,150))
  assert 300<display_dark<2400 and display_light>700,('display illustration missing',display_dark,display_light)
  unchanged=word(staged);io_before=len(sector_io);resume_input(lambda:tap(80,46));assert word(staged)==unchanged and len(sector_io)==io_before
  resume_input(lambda:tap(48,96));qmp('cont');key('down');key('ret');qmp('stop');assert word(staged)&8 and not (word(staged)&32)
  label=call(word(0x2000324+0x288),window,90)
  r.write(DATA+600,bytes(64));call(word(0x2000324+0x12c),label,DATA+600,64)
  displayed=r.read(DATA+600,64).split(b'\0',1)[0];assert displayed==longname[:14]+b'...';shot('settings-long-filename')
  qmp('cont');tap(80,126);qmp('stop');ui_yield()
  qmp('cont');time.sleep(.3);qmp('stop');shot('settings-picture-chooser')
  qmp('cont');key('ret');qmp('stop')
  if regs()[16] in sector_pcs:ui_yield()
  qmp('cont');time.sleep(.3);qmp('stop');assert word(0x22931dc)==window
  assert r.read(staged+276,12)==b'A:\\BOOT.BMP\0'
  # Visual preview is isolated from music.
  qmp('cont');tap(136,170);qmp('stop')
  if regs()[16] in sector_pcs:ui_yield()
  qmp('cont');time.sleep(.2);qmp('stop');shot('settings-preview');assert word(s['boot_media_diagnostic']+20)
  qmp('cont');time.sleep(3.5);qmp('stop');assert word(0x22931dc)==window
  resume_input(lambda:tap(48,96));qmp('cont');key('down');key('down');key('ret');qmp('stop');ui_yield()
  qmp('cont');time.sleep(.3);qmp('stop');shot('settings-gif-chooser');qmp('cont');key('ret');qmp('stop')
  if regs()[16] in sector_pcs:ui_yield()
  qmp('cont');time.sleep(.3);qmp('stop');assert word(0x22931dc)==window
  assert (word(staged)&40)==40 and r.read(staged+800,12)==b'A:\\BOOT.GIF\0'
  # Duration popup: 5 seconds applies only to visual playback.
  resume_input(lambda:tap(128,96));qmp('cont');key('down');key('down');key('ret');qmp('stop')
  assert word(staged+12)==5 and word(staged+796)==3
  # Mode popup cancel preserves edits; default bypasses custom media, and
  # reselecting an existing GIF restores it without asking for the file again.
  flags_before=word(staged);resume_input(lambda:tap(48,96));shot('settings-mode-menu');resume_input(lambda:tap(132,46));assert word(staged)==flags_before and word(diag+4)==window and word(0x22931dc)==window,('mode cancel',hex(word(diag+4)),hex(word(0x22931dc)),hex(word(staged)))
  resume_input(lambda:tap(48,96));resume_input(lambda:tap(36,118));shot('settings-mode-default-probe');assert not (word(staged)&40),('mode default',hex(word(diag+4)),hex(word(0x22931dc)),hex(word(staged)))
  resume_input(lambda:tap(48,96));qmp('cont');key('down');key('down');key('ret');qmp('stop');assert (word(staged)&40)==40
  button_labels(window,(25,31,50,1,2));shot('settings-boot-selected');qmp('cont');tap(30,207);qmp('stop')
  if regs()[16] in sector_pcs:ui_yield()
  qmp('cont');time.sleep(.3);qmp('stop');assert not word(diag+4)
  page(14);shot('settings-music');window=word(diag+4);staged=word(diag+8)
  assert word(staged+12)==5 and word(staged+796)==3 and word(staged)&32
  from PIL import Image
  art=Image.open(out/'settings-music.png').convert('L')
  dark=sum(art.getpixel((x,y))<70 for y in range(24,78)for x in range(12,150))
  background=art.getpixel((14,26))
  light=sum(art.getpixel((x,y))>background+20 for y in range(24,78)for x in range(12,150))
  assert 300<dark<2200 and light>700,('music illustration missing',dark,light)
  unchanged=word(staged);io_before=len(sector_io);resume_input(lambda:tap(80,46))
  assert word(staged)==unchanged and word(0x22931dc)==window and len(sector_io)==io_before,'decoration triggered an action'
  qmp('cont');tap(80,126);qmp('stop');ui_yield()
  qmp('cont');time.sleep(.3);qmp('stop');shot('settings-music-chooser');qmp('cont');key('ret');qmp('stop')
  if regs()[16] in sector_pcs:ui_yield()
  qmp('cont');time.sleep(.3);qmp('stop');assert word(0x22931dc)==window
  assert word(staged)&16 and r.read(staged+536,12)==b'A:\\BOOT.WAV\0'
  assert word(staged+796)==3 and word(staged+12)==5
  for removed in (50,80,81):assert call(word(0x2000324+0x288),window,removed) in (0,0xffffffff)
  button_labels(window,(32,1,2));shot('settings-music-selected')
  caption_bounds={'display':title_bounds('settings-boot-selected'),'music':title_bounds('settings-music-selected')}
  from PIL import Image
  layout=Image.open(out/'settings-music-selected.png').convert('L')
  label_rows=[y for y in range(162,180)if any(layout.getpixel((x,y))<70 for x in range(10,114))]
  icon_rows=[y for y in range(158,178)if any(layout.getpixel((x,y))<70 for x in range(130,148))]
  assert label_rows and icon_rows and abs(min(label_rows)+max(label_rows)-min(icon_rows)-max(icon_rows))<=4,(label_rows,icon_rows)
  for pc in audio_pcs:assert r.command(f'Z0,{pc:x},2')=='OK'
  watch=s['boot_media_preview'];assert r.command(f'Z0,{watch:x},2')=='OK'
  qmp('cont');tap(136,170);qmp('stop');drive({watch})
  return_pc=word(regs()[18]);assert 0x2000000<=return_pc<0x2430000
  assert r.command(f'z0,{watch:x},2')=='OK';assert r.command(f'Z0,{return_pc:x},2')=='OK'
  audio_run({return_pc});assert regs()[4]==1;assert r.command(f'z0,{return_pc:x},2')=='OK'
  qmp('cont');time.sleep(.3);qmp('stop')
  assert word(0x22931dc)==window and word(s['boot_media_diagnostic']+32)==0
  icon_audio_calls=[hex(a[0])for a in audio_calls];assert [a[0]for a in audio_calls if a[0]!=audio_pcs[4]]==list(audio_pcs[:4])
  audio_calls.clear()
  for pc in audio_pcs:assert r.command(f'z0,{pc:x},2')=='OK'
  shot('settings-music-after-preview');resume_input(lambda:key('esc'));assert not word(diag+4)
  for _ in range(2):
   page(14);resume_input(lambda:key('esc'));assert not word(diag+4) and word(0x22930e4)==original_font and word(0x22930e0)==original_sbc_font
  page(12);shot('settings-resource');resume_input(lambda:key('esc'));assert not word(diag+4)
  shot('settings-original-menu');qmp('cont');key('esc');qmp('stop');assert finish(menu_frame)==0
  # Real native bitmap load/draw and RTC-driven automatic return.
  r.write(DATA+4096,config(15,seconds=3,picture=b'A:\\BOOT.BMP'))
  frame=begin(s['boot_media_preview'],(DATA+4096,));watch=s['boot_splash_proc'];assert r.command(f'Z0,{watch:x},2')=='OK'
  for _ in range(64):
   v=drive({watch,done});assert v[16]!=done,('splash returned before native painting',word(s['boot_media_diagnostic']+16))
   if v[7]==0x144 and word(s['boot_media_diagnostic']+8):break
   assert r.command('s').startswith(('T05','S05'))
  else:raise AssertionError('splash did not paint')
  shot('boot-picture');assert word(s['boot_media_diagnostic']+20)
  from PIL import Image
  picture=Image.open(out/'boot-picture.png').convert('L')
  assert abs(picture.getpixel((10,10))-picture.getpixel((30,10)))>80,'splash was not visible above the desktop'
  assert abs(picture.getpixel((10,10))-picture.getpixel((10,30)))>80,'checker pixels did not reach the screen'
  assert r.command(f'z0,{watch:x},2')=='OK';drive({done});assert finish(frame)==1 and word(s['boot_media_diagnostic']+20)==0
  # GIF actually changes screen pixels, rather than showing its first frame.
  r.write(DATA+4096,config(47,seconds=3,animation=b'A:\\BOOT.GIF'))
  frame=begin(s['boot_media_preview'],(DATA+4096,));ui_yield()
  qmp('cont');time.sleep(.1);qmp('stop');shot('boot-gif-first')
  from PIL import Image
  first_pixel=Image.open(out/'boot-gif-first.png').convert('L').getpixel((80,120));changed=False
  for _ in range(8):
   qmp('cont');time.sleep(.1);qmp('stop');shot('boot-gif-next')
   value=Image.open(out/'boot-gif-next.png').convert('L').getpixel((80,120))
   if abs(value-first_pixel)>80:changed=True;break
  assert changed and word(s['boot_media_diagnostic']+24)>=2,'GIF never advanced'
  drive({done});assert finish(frame)==1 and not word(s['boot_media_diagnostic']+20)
  # Touch skips a longer splash and releases the native bitmap/window early.
  r.write(DATA+4096,config(15,seconds=10,picture=b'A:\\BOOT.BMP'))
  frame=begin(s['boot_media_preview'],(DATA+4096,));ui_yield()
  qmp('cont');qmp('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':80*32767//159}},{'type':'abs','data':{'axis':'y','value':120*32767//239}},{'type':'btn','data':{'button':'left','down':True}}]});time.sleep(.2);qmp('stop')
  if regs()[16]!=done:drive({done})
  assert finish(frame)==1 and word(s['boot_media_diagnostic']+20)==0
  qmp('cont');qmp('input-send-event',{'events':[{'type':'btn','data':{'button':'left','down':False}}]});time.sleep(.2);qmp('stop')
  # Missing media returns without opening a splash.
  r.write(DATA+4096,config(15,picture=b'A:\\MISSING.BMP'))
  assert call('boot_media_preview',DATA+4096)==0 and word(s['boot_media_diagnostic']+20)==0
  # Last directory + sort/reverse actually reach the native resource window.
  r.write(DATA,b'A:\\LAST\0');assert call('fs_12',DATA)==0
  r.write(DATA+4096,config(6,sort=2,reverse=1,directory=b'A:\\LAST'))
  assert call('runtime_settings_save',DATA+4096)==1
  frame=begin(word(int(meta['task_manager']['resource_manager_slot'],16)));ui_yield()
  manager=s['resource_manager_diagnostic'];assert r.read(word(manager+8),8)==b'A:\\LAST\0'
  assert word(manager+80)==2 and word(manager+84)==1
  call(0x2038024,word(manager+4),0x66,0,0)
  drive({done});assert finish(frame)==0 and word(manager+4)==0
  # Audio boundaries stay owned while a shorter visual has already ended.
  for pc in audio_pcs:assert r.command(f'Z0,{pc:x},2')=='OK'
  r.write(DATA+4096,config(23,music=b'A:\\BOOT.WAV',music_seconds=1))
  frame=begin(s['boot_media_preview'],(DATA+4096,));audio_run({done});assert finish(frame)==1
  assert [a[0]for a in audio_calls if a[0]!=audio_pcs[4]]==list(audio_pcs[:4])
  # Starting boot music returns to the desktop without a visible music page.
  home=word(0x22931dc);before=len(audio_calls)
  r.write(DATA+4096,config(23,music=b'A:\\BOOT.WAV',music_seconds=1))
  frame=begin(s['boot_music_start'],(DATA+4096,));audio_run({done});assert finish(frame)==1
  assert word(0x22931dc)==home and word(s['boot_media_diagnostic']+32)==4
  assert word(s['music']+16)==3,'legacy duration must not change fixed boot music timing'
  r.write(DATA+4096,config(15,seconds=1,picture=b'A:\\BOOT.BMP'))
  frame=begin(s['boot_media_preview'],(DATA+4096,));audio_run({done});assert finish(frame)==1
  assert word(s['boot_media_diagnostic']+32)==4,'music was incorrectly tied to visual duration'
  # Let the native desktop loop service its hidden timer and finish cleanup.
  while True:
   response=r.command('c');assert response.startswith(('T05','S05')),response;v=regs()
   if handle(v):continue
   closing=v[16]==audio_pcs[3];audio(v)
   if closing:break
  assert r.command(f'Z0,{yield_pc:x},2')=='OK';drive({yield_pc});assert r.command(f'z0,{yield_pc:x},2')=='OK'
  assert not word(s['boot_media_diagnostic']+28) and not word(s['boot_media_diagnostic']+32) and word(0x22931dc)==home
  for pc in audio_pcs:assert r.command(f'z0,{pc:x},2')=='OK'
  # Exercise the actual startup hook after native calibration/storage restore.
  # Only sectors survive in a cold guest test elsewhere; here clear the
  # preferences cache while retaining native GUI initialization for drawing.
  points=struct.pack('<6H',6000,6000,30000,30000,54000,54000)
  model=word(0x2415000+668);geometry=word(0x23806d4)|(word(0x23806d8)<<16)
  record=struct.pack('<5I',0x354c4354,1,model,1,geometry)+points
  create(b'A:\\9288CAL0.DAT',record+struct.pack('<I',zlib.crc32(record)))
  r.write(DATA+4096,config(15,seconds=1,picture=b'A:\\BOOT.BMP'))
  assert call('runtime_settings_save',DATA+4096)==1
  put(s['loaded'],0);assert not word(s['boot_media_diagnostic']+4)
  paints=word(s['boot_media_diagnostic']+8)
  assert call('calibration_boot')==1
  assert word(s['boot_media_diagnostic']+4)==1 and word(s['boot_media_diagnostic']+8)>paints
  paints=word(s['boot_media_diagnostic']+8)
  assert call('calibration_boot')==1 and word(s['boot_media_diagnostic']+8)==paints
  # Caption, speaker and repeated BMP playback must return all pooled DCs.
  assert tuple(word(0x2292adc+i*0xd4+8)for i in range(6))==initial_dc_pool
  report={'scope':__doc__,'kernel_sha256':meta['output_sha256'],'model':'BBK V600' if word(0x2415000+668)==2 else 'BBK 9288S',
   'cases':['original System Settings retains eleven entries and adds four native items','12-dot native body font, bounded GBK filename label and original font restored on exit','cancel discards edits without disk writes','native OK uses FAT and updates idle policy','BMP and moving GIF pixels, RTC timeout and persisted startup-hook playback','separate visual/music pages, exclusive default/BMP/GIF modes and fixed 3-second music','touch skips and missing picture bypasses splash','resource manager restores existing directory and reverse/time sort','independent background music survives visual exit and cleans up on desktop timer'],
   'display_header_art':{'native_painted':True,'decorative':True,'dark_pixels':display_dark,'light_pixels':display_light},'display_mode_dropdown_and_preview_icon':True,'music_header_art':{'native_painted':True,'decorative':True,'dark_pixels':dark,'light_pixels':light},'caption_glyph_y':caption_bounds,'filename_and_speaker_center_aligned':True,'caption_and_speaker_DC_pool_restored':True,'speaker_icon_touch_preview_calls':icon_audio_calls,'fixed_music_seconds':3,'button_text_metrics':button_metrics,'sector_operations':len(sector_io),'audio_boundary_calls':[hex(a[0])for a in audio_calls],'hardware_verified':False}
  (out/'runtime-settings-ui-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n');return report
 finally:
  r.write(0x20803f6,old_init)
  for pc in sector_pcs:r.command(f'z0,{pc:x},2')
