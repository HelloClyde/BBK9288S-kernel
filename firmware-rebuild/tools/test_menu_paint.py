"""Full menu-paint flags, real font/GAL pixels, and charset selection."""
import messagebox_integration_harness as D
from messagebox_integration_harness import Path,json,struct,hashlib,W,U
import shutil
from gui_lifecycle_cases import initialize
from gui_lifecycle_natural import active_gui
P=0x2740000;ITEM=P;SIZE=P+0x100;IMAGE_A=P+0x200;IMAGE_B=P+0x240
BITS=P+0x300;TEXT=P+0x500;WINDOW=P+0x800;MENU=P+0xa00;CLIP=P+0xb00
DEV_A=P+0xc00;DEV_B=P+0xd00;CS_A=P+0xe00;CS_B=P+0xf00
FLAGS=(0,4,0x800,0x100,0x10000,0x10004,0x804,0x10100)

def exercise(gs,ns,out,spec):
 cache=D.F/'build/system-linked/native/opcode-map.json.gz';cache.parent.mkdir(parents=True,exist_ok=True)
 if not cache.exists():shutil.copyfile(D.F/'build/MessageBox1280/native/opcode-map.json.gz',cache)
 assert cache.read_bytes()==(D.F/'build/MessageBox1280/native/opcode-map.json.gz').read_bytes()
 records=[]
 def check(name,label,action):
  values=[action(g,ns[i],i)for i,g in enumerate(gs)]
  if not values[0]==values[1]==values[2]:
   (out/'menu-first-difference.json').write_text(json.dumps({'subject':name,'label':label,'values':values},indent=2)+'\n',encoding='utf8');raise AssertionError(name+' '+label)
  records.append({'function':name,'label':label,'value':values[0]});(out/'partial-menu-cases.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf8');print('MENU PASS',len(records),name,label,flush=True)
 for mbc,sbc in [(DEV_A,DEV_B),(0,DEV_B),(DEV_A,0),(DEV_B,DEV_A)]:
  def charset(g,n,i):
   r=g.remote;r.write(DEV_A,bytes(108));r.write(DEV_B,bytes(108));r.write(DEV_A+92,W(CS_A));r.write(DEV_B+92,W(CS_B))
   r.write(CS_A,bytes(48));r.write(CS_B,bytes(48));r.write(CS_A+12,W(TEXT));r.write(CS_B+12,W(TEXT+64));r.write(TEXT,b'GBK\0');r.write(TEXT+64,b'ISO8859-1\0');r.write(0x22930e0,W(sbc,mbc))
   value,events=g.run(n['native_gui_GetSysCharset'],[]);assert not events;return {'return':value,'name':r.read(value,16).hex()}
  check('native_gui_GetSysCharset',f'mbc{mbc:x}-sbc{sbc:x}',charset)
 primary=json.loads((D.F/'build/MessageBox1280/C/C-probe.json').read_text(encoding='utf8'));moved=json.loads((out/'moved/C-probe.json').read_text(encoding='utf8'))
 for i,g in enumerate(gs):
  g.initialized_data_module=(None,primary,moved)[i];initialize(g,ns[i],spec,i);active_gui(g,ns[i],i,spec,out,'menu')
 def prepare(g,n,flags=0,state=0):
  r=g.remote;r.write(P,bytes(0x1800));r.write(BITS,bytes((j*17)&3 for j in range(64)))
  r.write(IMAGE_A,struct.pack('<4I4B2I',0,5,3,5,1,8,0,0,BITS,0xffffffff));r.write(IMAGE_B,struct.pack('<4I4B2I',0,3,2,3,1,8,0,0,BITS+32,0xffffffff))
  r.write(TEXT,b'File\0');r.write(ITEM,W(1,flags,state,11,IMAGE_A,IMAGE_B,0,TEXT,0xdeadbeef,0,0));r.write(SIZE,W(13,99))
  r.write(WINDOW,W(1,0,0,159,239,2,50,157,237,0,0,0,MENU));r.write(MENU,W(2,0,0,0,ITEM));r.write(CLIP,W(0,0,159,239))
  g.run(n['native_gui_SelectClipRect'],[0,0]);r.write(0x3c0000,b'\x55'*9600);r.write(0x3c2580,b'\x55'*9600)
 def pixels(r):return {'front':r.read(0x3c2580,9600).hex(),'shadow':r.read(0x3c0000,9600).hex(),'item':r.read(ITEM,44).hex(),'size':r.read(SIZE,8).hex()}
 for flags in FLAGS:
  for incoming in (0,13,-5):
   def size(g,n,i):
    prepare(g,n,flags);g.remote.write(SIZE,W(incoming,99));value,events=g.run(n['native_gui_menu_BarItemSize'],[ITEM,SIZE]);assert value is None and not events
    return {'item':g.remote.read(ITEM,44).hex(),'size':g.remote.read(SIZE,8).hex()}
   check('native_gui_menu_BarItemSize',f'flags{flags:x}-in{incoming}',size)
 for flags in FLAGS:
  for state in (0,8):
   def paint(g,n,i):
    prepare(g,n,flags,state);g.run(n['native_gui_menu_BarItemSize'],[ITEM,SIZE]);width=U(g.remote,SIZE)
    value,events=g.run(n['native_gui_menu_PaintItem'],[0,ITEM,10,40,width,20]);assert value is None and not events;return pixels(g.remote)
   check('native_gui_menu_PaintItem',f'flags{flags:x}-state{state:x}',paint)
 for kind in ('none','wrong-header','text','bitmap','mixed','owner-after-text','clipped'):
  def bar(g,n,i):
   prepare(g,n);r=g.remote
   if kind=='none':r.write(WINDOW+48,W(0))
   if kind=='wrong-header':r.write(MENU,W(3))
   if kind=='bitmap':r.write(ITEM+4,W(4))
   if kind in ('mixed','owner-after-text','clipped'):
    second=ITEM+64;third=ITEM+128;r.write(ITEM+40,W(second))
    flags=0x100 if kind=='owner-after-text'else 0x10000
    r.write(second,W(1,flags,8,12,IMAGE_A,IMAGE_B,0,TEXT,77,0,third));r.write(third,W(1,0x800,0,13,IMAGE_A,IMAGE_B,0,TEXT,88,0,0))
   clip=CLIP if kind=='clipped'else 0
   if clip:r.write(CLIP,W(5,30,80,52))
   value,events=g.run(n['native_gui_menu_Paint'],[WINDOW,0,clip]);assert value is None and not events
   return {'pixels':pixels(r),'all_three_items':r.read(ITEM,44).hex()+r.read(ITEM+64,44).hex()+r.read(ITEM+128,44).hex()}
  check('native_gui_menu_Paint','dynamic-'+kind,bar)
 # First owner-draw item reads the factory's prior uninitialized local size.
 # Record its public cached-width and actual painter args separately.
 observations=[]
 for poison in (0,0x55,0xaa):
  values=[]
  for i,g in enumerate(gs):
   prepare(g,ns[i],0x100);g.remote.write(D.STACK-2048,bytes([poison])*2048)
   def paint_args(r,v):return 0,{'args':list(v[6:10])+list(struct.unpack('<2I',r.read(v[18]+4,8)))}
   value,events=g.run(ns[i]['native_gui_menu_Paint'],[WINDOW,0,0],handlers={ns[i]['native_gui_menu_PaintItem']:paint_args})
   values.append({'value':value,'cached_width':U(g.remote,ITEM+32),'painter_calls':events})
  assert values[1]==values[2];observations.append({'prior_stack_byte':poison,'values':values,'ordinary_equivalence_case':False})
 assert len({v['values'][0]['cached_width']for v in observations})>1
 assert len({v['values'][1]['cached_width']for v in observations})==1
 (out/'owner-draw-prior-stack-observations.json').write_text(json.dumps({'classification':'explicit zero-initialized first owner-draw local correction; public width and painter args differ, no padding/mask','observations':observations},indent=2)+'\n',encoding='utf8')
 for i,g in enumerate(gs):g.run(ns[i]['native_gui_TerminateGUI'],[])
 (out/'menu-family-validation.json').write_text(json.dumps({'result':'PASS_ALL4_DIRECT_BRANCHES_REAL_MENU_PIXELS','ordinary_records':len(records),'owner_draw_observations':3,'fixtures':'native menu record layouts, real Data1/GUI/Font/GAL/GC; normal paints have no synthetic returns','menu_creation_lifecycle_C_claimed':False,'native_or_BDA_callbacks_stubbed_in_ordinary_cases':False},indent=2)+'\n',encoding='utf8')
 return records

D.exercise=exercise
if __name__=='__main__':D.main()
