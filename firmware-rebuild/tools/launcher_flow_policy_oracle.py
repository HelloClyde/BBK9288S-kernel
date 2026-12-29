from launcher_flow_oracle_common import *

from basic_renderer_components import BASIC_DRAWING, basic_drawing_address
def address(lookup,index,name):
 direct={'native_launcher_backend_device_mode':('native_resource_SetStandbyEnabled',0x200507c),
         'native_gui_backend_DrawBitmap':('native_gui_PutImageArea',0x2022c3c),
         'native_launcher_backend_MessageBox':('native_gui_MessageBox',0x202a60a)}
 if name in direct:
  provider,original=direct[name]
  if lookup[0].get(provider)!=original or provider not in lookup[index] or name in lookup[index]:
   raise ValueError('missing or stale launcher dependency: '+name)
  return lookup[index][provider]
 if name in BASIC_DRAWING:
  provider,factory=BASIC_DRAWING[name]
  if provider in lookup[index]or name in lookup[index]:
   return basic_drawing_address(lookup[index],index,name)
 if name in lookup[index]:return lookup[index][name]
 if name in SPEC.get('imports',{}):return int(SPEC['imports'][name],16)
 target=SPEC.get('bindings',{}).get(name)
 if target in lookup[index]:return lookup[index][target]
 raise KeyError(name)

def args_at(r,v,n):return list(v[6:6+min(n,4)])+(list(struct.unpack('<'+'I'*(n-4),r.read(v[18]+4,4*(n-4))))if n>4 else[])

def exercise(gs,lookup,out):
 records=[];counts=collections.Counter();observations=[];actual_connection=[]
 def one(name,args,label,patch=(),returns=None,out_pointer=None,address_sensitive_ctor=False):
  returns=returns or{};results=[];raw_descriptors=[]
  for i,g in enumerate(gs):
   zero_inputs(g);r=g.remote;r.write(0x22929c4,bytes(68));r.write(0x402d8,bytes([0x6c,0x80,0xaa]));r.write(0x2380668,w(WIN));r.write(0x238066c,w(WIN));r.write(0x2380670,w(WIN));r.write(0x2380868,w(23));r.write(0x2380864,w(0xffffffff));r.write(0x22a4320,b'\x03')
   for n in range(17):r.write(0x23807b4+n*4,w(0x21d0000+n*528))
   for a,b in patch:r.write(a,b)
   handlers={};message_count=0
   def ret(kind,n,reply=0):
    def f(r,v):return returns.get(kind,reply),{'kind':kind,'args':args_at(r,v,n)}
    return f
   proto={
    'native_gui_DefaultMainWinProc':('default',4,0xdecafbad),'native_gui_SendMessage':('send',4,0),'native_gui_InvalidateRect':('invalidate',3,1),
    'native_gui_GetClientDC':('GetClientDC',1,DC),'native_gui_ReleaseDC':('ReleaseDC',1,0),'native_gui_SetInstantPaint':('instant',1,0),
    'native_gui_SetCapture':('capture',1,0),'native_gui_ReleaseCapture':('release',0,0),'native_gui_BeginPaint':('begin',1,DC),'native_gui_EndPaint':('end',2,0),
    'native_gui_DestroyMainWindow':('destroy',1,1),'native_gui_PostQuitMessage':('quit',1,0),'native_gui_ThrowAwayMessages':('throw',1,0),
    'native_gui_MainWindowCleanup':('cleanup',1,0),'native_gui_desk_FirstVisible':('first',0,WIN+0x20),'native_gui_SetActiveWindow':('active',1,0),
    'native_gui_GetActiveWindow':('getactive',0,WIN+0x40),'native_gui_ShowWindow':('show',2,1),'native_gui_IsWindowVisible':('visible',1,1),
    'native_gui_messagebox_UnregisterHook':('unregister_hook',1,0),'native_gui_desk_IsTimerInstalled':('timer_installed',2,0),'native_gui_SetTimer':('set_timer',3,0),'native_gui_KillTimer':('kill_timer',2,0),
    'native_gui_OpenImeWindow':('ime_open',1,0),'native_gui_messagebox_CloseIME':('ime_close',0,0),'native_resource_ResetAutoPowerCountdown':('usb_poll',0,0),'native_gui_connection_MaskTouchTransition':('connection_MMIO_action',0,0),
    'native_launcher_ReloadFontAndPen':('attach',1,0),'native_ros_sus_tsk':('suspend_task',1,0),
    'native_gui_backend_DrawBitmap':('bitmap',6,0),'native_gui_backend_BasicPutSubImage':('subimage',8,0),'native_gui_backend_BasicTextOutLen':('text',5,0),
    'native_settings_GetLanguage':('language',0,3),'native_settings_SetLanguage':('set_language',2,1),'native_launcher_select_category':('category',3,0)}
   real_connection='native_gui_connection_MaskTouchTransition'in lookup[i]
   for n,(kind,arity,reply)in proto.items():
    if n=='native_gui_connection_MaskTouchTransition'and real_connection:continue
    handlers[address(lookup,i,n)]=ret(kind,arity,reply)
   def screen(r,v):
    x,y=struct.unpack('<i',r.read(v[7],4))[0],struct.unpack('<i',r.read(v[8],4))[0]
    assert v[18]<=v[7]<STACK and v[18]<=v[8]<STACK
    r.write(v[7],w(x-returns.get('screen_dx',0)));r.write(v[8],w(y-returns.get('screen_dy',0)))
    return 0,{'kind':'screen_to_client','window':v[6],'x':x,'y':y,'dx':returns.get('screen_dx',0),'dy':returns.get('screen_dy',0)}
   handlers[address(lookup,i,'native_gui_ScreenToClient')]=screen
   def create(r,v):
    data=bytearray(r.read(v[6],52));callback=struct.unpack_from('<I',data,24)[0];assert callback==lookup[i]['native_launcher_daily_tip_proc'];struct.pack_into('<I',data,24,lookup[0]['native_launcher_daily_tip_proc'])
    return returns.get('create',WIN),{'kind':'create','desc':data.hex()}
   handlers[lookup[i]['native_gui_CreateMainWindow']]=create
   def get_message(r,v):
    nonlocal message_count
    message_count+=1;raw=words(WIN,18,28,0,0,0,0);r.write(v[6],raw)
    return int(message_count<=returns.get('messages',2)),{'kind':'get_message','window':v[7],'index':message_count,'message':raw.hex()}
   handlers[lookup[i]['native_gui_GetMessage']]=get_message
   def message(kind):
    def f(r,v):return 0,{'kind':kind,'message':r.read(v[6],28).hex()}
    return f
   handlers[lookup[i]['native_gui_TranslateMessage']]=message('translate');handlers[lookup[i]['native_gui_DispatchMessage']]=message('dispatch')
   assert not g.actual_event_watches
   if real_connection:g.actual_event_watches={lookup[i]['native_gui_connection_MaskTouchTransition']:('native_gui_connection_MaskTouchTransition','connection_MMIO_action',0)}
   trace_start=len(g.body_trace)
   try:ret_value,events=g.run(lookup[i][name],[x&0xffffffff for x in args],handlers)
   finally:g.actual_event_watches={}
   for row in g.body_trace[trace_start:]:
    if row.get('actual_connection_event'):actual_connection.append({'case':label,'implementation':i,**row})
   ga=bytearray(r.read(GA,GN));kernel=bytearray(r.read(K,KN));arena=bytearray(r.read(BASE,SIZE))
   if out_pointer is not None:
    at,provider=out_pointer;data=r.read(at,52);assert struct.unpack_from('<I',data,24)[0]==lookup[i][provider];raw_descriptors.append(data.hex())
    block,start=next((b,a)for b,a in [(ga,GA),(kernel,K),(arena,BASE)]if a<=at and at+52<=a+len(b));struct.pack_into('<I',block,at-start+24,lookup[0][provider])
   results.append({'return':ret_value,'events':events,'GA':ga.hex(),'K':kernel.hex(),'arena':arena.hex(),'desktop_menu':r.read(0x22931e8,4).hex(),'lamp_ports':r.read(0x402d8,3).hex()})
  if address_sensitive_ctor:
   assert out_pointer[0]==0x23806bc
   native_rect=None;semantic=[]
   for i,(result,raw)in enumerate(zip(results,raw_descriptors)):
    desc=struct.unpack('<13I',bytes.fromhex(raw));target=lookup[i][out_pointer[1]]
    if name=='native_launcher_daily_tip_create':
     left=(target-150)//2;top=(left-100)//2;rect=(left,top,left+150,top+99)
    else:rect=(0,0,target,0)
    assert desc[6]==target and desc[7:11]==rect,(label,i,desc,rect)
    if i==0:native_rect=rect
    converted=dict(result);kernel=bytearray.fromhex(converted['K']);struct.pack_into('<4I',kernel,out_pointer[0]-K+28,*native_rect);converted['K']=kernel.hex();semantic.append(converted)
   assert semantic[0]==semantic[1]==semantic[2],('other ctor bytes differ',label)
   observations.append({'function':name,'label':label,'classification':'address-sensitive callback/dimension overlap; NOT raw ordinary equality','out':'0x23806bc','callback_field_overwrites_WIDTH':'0x23806d4','left_field_overwrites_HEIGHT':'0x23806d8','per_guest_raw_descriptor_hex':raw_descriptors,'per_guest_callback_targets':[hex(t[out_pointer[1]])for t in lookup],'exact_per_guest_native_load_order_and_arithmetic_verified':True,'other_output_bytes_strict_after_explicit_identity_observation':True})
  else:
   records.append({'function':name,'label':label,'digest':same(results,out,label,{'function':name,'args':args,'patch':[(hex(a),b.hex())for a,b in patch],'returns':returns})});counts[name]+=1
  if len(records)%200==0:print('flow policy strict PASS',len(records),flush=True)
 for n in ['native_launcher_gui_gate_open','native_launcher_gui_gate_close']:
  for before in [0,1,2,255]:one(n,[],n+str(before),[(0x2380678,bytes([before,0xaa,0xbb,0xcc]))])
 for menu in [0,1,0xffffffff]:
  for target in [0,WIN]:one('native_launcher_restore_input',[],f'restore-{menu}-{target}',[(0x22931e8,w(menu)),(0x22a4218,w(target))])
 for show in [0,1,0xffffffff]:
  for exists in [0,WIN]:
   for visible in [0,1]:
    for menu in [0,1]:
     for remembered in [0,WIN+0x20]:
      for flag in [0,1,2]:one('native_launcher_usb_panel_gate',[show],f'gate-{show}-{exists}-{visible}-{menu}-{remembered}-{flag}',[(0x2380670,w(exists)),(0x22931e8,w(menu)),(0x22a4364,w(remembered)),(0x2380870,w(flag))],{'visible':visible})
 for value in [0,1,2,255,256,257,0xffffffff]:one('native_launcher_backlight_notify',[value],f'backlight-{value}')
 for n,provider,arity in [('native_launcher_daily_tip_create','native_launcher_daily_tip_proc',2),('native_launcher_usb_panel_create','native_launcher_usb_panel_proc',1)]:
  for width,height in [(160,240),(0,0),(149,99),(151,101),(0xffffffff,0x80000000),(0x7fffffff,1)]:
   for at in [OUT,0x23806b8,0x23806bc,0x23806b0]:one(n,[at,WIN][:arity],f'constructor-{n}-{width}-{height}-{at}',[(0x23806d4,words(width,height))],out_pointer=(at,provider),address_sensitive_ctor=at==0x23806bc)
 for messages in [0,1,3]:
  for result in [WIN,0xffffffff]:one('native_launcher_show_daily_tip',[WIN+0x40],f'modal-{messages}-{result}',returns={'messages':messages,'create':result})
 for msg in [0,16,49,96,102,177,0xffffffff]:
  for checked in [0,1,2]:one('native_launcher_daily_tip_proc',[WIN,msg,0,0],f'daily-band-{msg}-{checked}',[(0x2380860,w(checked))])
 for key in [0,1,28,103,105,106,108,109,0xffff]:
  for armed in [0,1,0xffffffff]:
   for current in [0,1,2,16,17,18,255]:one('native_launcher_daily_tip_proc',[WIN,18,key,0],f'daily-key-{key}-{armed}-{current}',[(0x2380858,w(armed)),(0x22a4320,bytes([current]))])
 for value in [0,1,17,18,255,256,0xffffffff]:one('native_launcher_daily_tip_proc',[WIN,96,0,0],f'daily-language-{value}',returns={'language':value})
 for msg in [1,2]:
  for x in [0,15,16,17,53,54,55,56,57,95,96,97,131,132,133]:
   for y in [71,72,73,89,90]:
    states=[(0,0xffffffff)]if msg==1 else[(0,0),(1,0),(1,1),(1,2),(1,0xffffffff)]
    for armed,pressed in states:one('native_launcher_daily_tip_proc',[WIN,msg,0,(y<<16)|x],f'daily-mouse-{msg}-{x}-{y}-{armed}-{pressed}',[(0x238085c,w(armed)),(0x2380864,w(pressed))])
 for msg in [0,2,18,96,102,177,0x144,0x831,0x832,0xffffffff]:
  for connected in [0,1,255]:
   for key in [0,1,28]:one('native_launcher_usb_panel_proc',[WIN,msg,key,0],f'usb-band-{msg}-{connected}-{key}',[(0x238086c,bytes([connected]))])
 for installed in [0,1,0xffffffff]:one('native_launcher_usb_panel_proc',[WIN,96,0,0],f'usb-installed-{installed}',returns={'timer_installed':installed})
 return {'result':'PASS','cases':records,'case_count':len(records),'per_function':dict(counts),'address_sensitive_ctor_observations':observations,'actual_C_connection_action_observations':actual_connection,'connection_action_no_result_or_PC_fixture':True}
