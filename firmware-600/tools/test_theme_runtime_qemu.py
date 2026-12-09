"""Native shell/menu, message-box control states and ordinary window close.
No USB controller or disk writes; physical pen and LCD appearance are pending.
Status checks use native QMP clicks, an RTC-read fixture for clock formats,
and VBUS power for long debugger pauses. LCD VRAM and scanout are compared.
"""
import json,struct,time,sys
from pathlib import Path
from test_sd_candidate_qemu import TestRemote,DATA

def exercise(r,qmp,out,kernel):
 r.__class__=TestRemote
 meta=json.loads(kernel.with_suffix('.json').read_text());s={k:int(v,16)for k,v in meta['symbols'].items()}
 # Long debugger pauses must not race the native idle/backlight consumers.
 # Dedicated power-matrix regressions cover the actual standby decisions.
 old_vbus=r.read(0x1000022,1);r.write(0x1000022,b'\x80')
 def word(a):return struct.unpack('<I',r.read(a,4))[0]
 def put(a,v):r.write(a,struct.pack('<I',v))
 def regs():return list(struct.unpack('<21I',bytes.fromhex(r.command('g'))))
 def setregs(v):assert r.command('G'+struct.pack('<21I',*v).hex())=='OK'
 def key(n):qmp('send-key',{'keys':[{'type':'qcode','data':n}],'hold-time':80});time.sleep(.25)
 def pen(x,y,down):
  qmp('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':x*32767//159}},{'type':'abs','data':{'axis':'y','value':y*32767//239}},{'type':'btn','data':{'button':'left','down':down}}]});time.sleep(.2)
 def tap(x,y):pen(x,y,True);pen(x,y,False);time.sleep(.15)
 def shot(name):
  qmp('stop');qmp('screendump',{'filename':str((out/(name+'.ppm')).resolve())})
  from PIL import Image
  Image.open(out/(name+'.ppm')).save(out/(name+'.png'))
 entry,terminal=0x2037a6e,0x27efb00
 def begin(address,args=(),end=terminal):
  assert r.command(f'Z0,{entry:x},2')=='OK';assert r.command(f'Z0,{end:x},2')=='OK'
  qmp('cont');time.sleep(.1)
  if qmp('query-status')['running']:key('f12')
  qmp('stop');saved=regs();assert saved[16]==entry,list(map(hex,saved));assert r.command(f'z0,{entry:x},2')=='OK'
  old=r.read(saved[18]-4,4);v=list(saved);v[16]=address;v[18]-=4;v[6:10]=list(args)+[0]*(4-len(args));r.write(v[18],struct.pack('<I',end));setregs(v);return saved,old,end
 def finish(frame):
  saved,old,end=frame;v=regs();assert v[16]==end,list(map(hex,v));result=v[4];r.write(saved[18]-4,old);setregs(saved);assert r.command(f'z0,{end:x},2')=='OK';return result
 def call(address,*args):
  frame=begin(address,args,terminal+32);assert r.command('c').startswith(('T05','S05'));return finish(frame)
 def api(offset,*args):return call(word(0x2000324+offset),*args)
 def rect(window):
  api(0x118,window,DATA+500);return struct.unpack('<4i',r.read(DATA+500,16))
 def control_rect(window):
  l,t,right,bottom=rect(window);x,y=client(window);return x,y,x+right-l,y+bottom-t
 def center(window):
  l,t,right,bottom=control_rect(window);return (l+right)//2,(t+bottom)//2
 def client(window):
  put(DATA+600,0);put(DATA+604,0);api(0xf4,window,DATA+600,DATA+604);return word(DATA+600),word(DATA+604)
 def shell_active():
  h=word(0x22931dc);return h and word(h+0x74) in (0x2040102,s['theme_status_proc'])
 diag=s['theme_diagnostic'];assert word(diag)==1 and word(diag+4) and word(diag+24)==1 and word(diag+28)==0
 assert word(diag+32)==0x200b3ae,'native button class was not retained'
 # GetWindowClassInfo uses its explicit mask, not a zero/default mask.
 r.write(DATA,b'button\0');r.write(DATA+100,struct.pack('<6I',DATA,9,0,0,0,0));api(0x19c,DATA+100)
 info=struct.unpack('<6I',r.read(DATA+100,24));assert info[2]&0x20 and info[4]==s['theme_button_proc']
 home=word(0x22931dc);pool=tuple(word(0x2292adc+i*0xd4+8)for i in range(6));fonts=r.read(0x22930e0,8)
 status=word(0x22931e4);assert word(status+0x74)==s['theme_status_proc'] and word(diag+40)>0,'native status bar not themed'
 # The clock runs the original formatter and font with an RTC-read fixture.
 # Check all native 24/12-hour branches; never write the emulated RTC itself.
 from PIL import Image
 sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
 from prepare_theme_icons import icons
 sprites=icons();clock_cases=[];status_levels=[]
 format_flag=r.read(0x3fdd,1);clock_state=r.read(0x22a42b4,16);refresh=word(0x2380828)
 r.write(terminal+64,b'\x40\x06')
 for label,hour,sec,h24 in [('24h',13,1,True),('12h-time',13,1,False),('12h-PM',13,0,False),('12h-AM',0,0,False),('12h-midnight',0,1,False)]:
  r.write(0x3fdd,bytes([(format_flag[0]&127)|(128 if h24 else 0)]));put(0x2380828,1)
  frame=begin(s['theme_status_proc'],(status,0x838,0,0));assert r.command('Z0,2004f34,2')=='OK';rtc_reads=0
  while True:
   assert r.command('c').startswith(('T05','S05'));v=regs()
   if v[16]==frame[2]:break
   assert v[16]==0x2004f34,list(map(hex,v));rtc_reads+=1
   r.write(v[6],bytes([hour,47,sec,0,0,0,0,0]));r.write(v[7],bytes(8));v[4]=0;v[16]=terminal+64;setregs(v)
  assert r.command('z0,2004f34,2')=='OK';finish(frame);assert rtc_reads==1
  if h24 or sec:
   expected='13'if h24 else '01'if hour else '12'
   assert r.read(0x22a6ddc,3)==expected.encode()+b'\0' and r.read(0x22a6de0,3)==b'47\0'
  qmp('cont');time.sleep(.04);qmp('stop') # Commit the native LCD scanout.
  shot('theme-clock-'+label);clock=Image.open(out/('theme-clock-'+label+'.png')).convert('L')
  base=clock.getpixel((128,230));tones=set(clock.crop((92,223,123,237)).getdata())
  assert base==112 and tones=={32,base},(label,tones,base)
  clock_cases.append({'case':label,'hour':hour,'minute':47,'second':sec,'native_RTC_read_fixture':True,'clock_ink':32,'background':base,'white_inset':False})
 r.write(0x3fdd,format_flag);r.write(0x22a42b4,clock_state);put(0x2380828,refresh)
 # Compare every status sprite pixel with the compiled source grid, including
 # the formerly collapsed V600 level 2. No scaled raster or gray shadow.
 original_light=call(s['light_level']);model600=word(0x2415000+668)==2
 for level in range(3 if model600 else 2):
  if level==0:call(s['light_display'],0)
  else:qmp('cont');tap(141+level,229+level);qmp('stop')
  qmp('cont');time.sleep(.1);qmp('stop')
  assert call(s['light_level'])==level and word(diag+44)==level,('native backlight click',level,word(diag+44))
  shot('theme-status-light-'+str(level));im=Image.open(out/('theme-status-light-'+str(level)+'.png')).convert('L');base=im.getpixel((128,230))
  black=min(im.getdata());white=max(im.getdata());assert base==black+(white-black)*2//3
  volume=call(0x208ae38);placements=((32,8),(52,13 if volume else 14),(72,9),(134,10+level))
  assert r.read(0x380200,1)[0]&7==1;vram=r.read(0x3c0000+220*40,20*40)
  for x,index in placements:
   for yy in range(16):
    for xx in range(16):
     value=sprites[index].getpixel((xx,yy));assert value in (0,1,4)
     assert im.getpixel((x+xx,222+yy))=={0:base,1:black,4:white}[value],(level,index,xx,yy)
     raw=(vram[(yy+2)*40+(x+xx)//4]>>(6-2*((x+xx)&3)))&3
     assert raw=={0:2,1:0,4:3}[value],('LCD VRAM',level,index,xx,yy,raw)
  status_levels.append({'level':level,'pixel_grid':'16x16 at 1:1; exact match','tones':[black,base,white]})
 call(s['light_display'],original_light);call(s['theme_status_proc'],status,0x838,0,0)
 shot('theme-desktop');qmp('cont');tap(8,230);qmp('stop');menu=word(0x22931dc)
 assert word(menu+0x74)==s['theme_start_proc'];mx,my=client(menu);shot('theme-start-menu')
 from PIL import Image
 im=Image.open(out/'theme-start-menu.png').convert('L');levels=[]
 for i in range(7):
  crop=im.crop((mx+4,my+28+i*24,mx+20,my+44+i*24));tones=sorted(set(crop.getdata()));assert len(tones)>=3,(i,tones);levels.append(tones)
 assert word(diag+16)>0
 # Original volume slider remains a native row. Drag at different absolute
 # samples, then confirm it did not launch or close a menu command.
 qmp('cont');pen(mx+45,my+108,True);pen(mx+62,my+108,True);pen(mx+62,my+108,False);qmp('stop');assert word(0x22931dc)==menu;shot('theme-volume')
 qmp('cont');tap(110,180);qmp('stop');assert shell_active(),('outside tap did not close start menu',hex(home),hex(word(0x22931dc)))
 # Original USB command still opens the ordinary disk/Debug choice, without
 # selecting either controller mode. Escape cancels the native chooser.
 qmp('cont');tap(9,231);qmp('stop');menu=word(0x22931dc);mx,my=client(menu)
 qmp('cont');tap(mx+40,my+132);qmp('stop');assert word(0x22931dc)!=menu;shot('theme-usb-menu')
 for _ in range(3):
  if shell_active():break
  qmp('cont');key('esc');qmp('stop')
 assert shell_active()
 # Real native MessageBox callback and native button notification handling.
 r.write(DATA,'按钮外观测试'.encode('gbk')+b'\0');r.write(DATA+80,'外观测试'.encode('gbk')+b'\0')
 frame=begin(word(0x2000324+0x2b8),(0,DATA,DATA+80,1));qmp('cont');time.sleep(.5);qmp('stop');dialog=word(0x22931dc);assert dialog!=home
 ok=api(0x288,dialog,1);cancel=api(0x288,dialog,2);assert ok and cancel
 for button in (ok,cancel):
  assert word(button+0x74)==s['theme_button_proc'];dc=api(0x320,button);assert dc and api(0x4d0,dc)==12
 shot('theme-buttons-normal')
 normal=Image.open(out/'theme-buttons-normal.png').convert('L');glyph_bounds=[]
 for button in (ok,cancel):
  l,t,right,bottom=control_rect(button);crop=normal.crop((l+4,t+2,right-4,bottom-2));dark=min(crop.getdata())
  ys=[yy for yy in range(t+2,bottom-2)if any(normal.getpixel((xx,yy))==dark for xx in range(l+4,right-4))]
  assert ys and abs((min(ys)+max(ys))/2-(t+bottom-1)/2)<=1,((l,t,right,bottom),ys)
  glyph_bounds.append({'button':hex(button),'glyph_y':[min(ys),max(ys)],'button_y':[t,bottom]})
 x,y=center(ok);qmp('cont');pen(x,y,True);qmp('stop');assert api(0x40,ok,0xf0f2,0,0)&4;shot('theme-buttons-pressed')
 qmp('cont');pen(x+1,y+1,False);qmp('stop');assert finish(frame)==1,'native OK command changed'
 frame=begin(word(0x2000324+0x2b8),(0,DATA,DATA+80,1));qmp('cont');time.sleep(.4);qmp('stop');dialog=word(0x22931dc)
 ok=api(0x288,dialog,1);cancel=api(0x288,dialog,2);assert ok and cancel
 api(0x9c,ok,0);qmp('cont');time.sleep(.2);qmp('stop');shot('theme-buttons-disabled');x,y=center(cancel)
 qmp('cont');tap(x,y);qmp('stop');assert finish(frame)==2,'native Cancel command changed'
 # Ordinary built-in application still closes through its original title X.
 frame=begin(word(0x21e8b64));qmp('cont');time.sleep(.5);qmp('stop');time_window=word(0x22931dc);assert word(time_window+0x74)==0x206aca8
 shot('theme-time-setup');qmp('cont');tap(150,10);qmp('stop');finish(frame)
 qmp('cont');time.sleep(.2);qmp('stop');assert shell_active() and r.read(0x22930e0,8)==fonts
 after=tuple(word(0x2292adc+i*0xd4+8)for i in range(6));assert after==pool,(pool,after)
 assert word(diag+36)>0
 r.write(0x1000022,old_vbus)
 report={'scope':__doc__,'kernel_sha256':meta['output_sha256'],'model':'BBK V600'if word(0x2415000+668)==2 else 'BBK 9288S',
  'cases':['native GUI init preserves return and glyph globals','shared button class retains ROM input procedure and private DCs','start menu themed sprites with native geometry','native volume drag stays in menu','USB mode chooser opens and cancels','native MessageBox pressed/disabled/Cancel states','ordinary time setup title close and GUI resource restoration'],
  'icon_gray_levels':levels,'button_font_height':12,'button_native_proc':'0x200b3ae','font_and_dc_pool_restored':True,
  'button_glyph_bounds':glyph_bounds,'statusbar_native_proc':'0x2040aaa','statusbar_themed':True,
  'clock_cases':clock_cases,'status_icon_levels':status_levels,'status_icons_pixel_exact':True,
  'status_panel_flush':'native MemToScreen, screen rectangle 0,220..159,239',
  'theme_diagnostic':list(struct.unpack('<12I',r.read(diag,48))),'input_scope':'isolated QMP pen; distinct coordinates between taps; physical LCD/pen not accepted'}
 (out/'theme-runtime-validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n');return report
