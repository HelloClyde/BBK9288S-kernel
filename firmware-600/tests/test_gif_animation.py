"""Real GIF LZW, palettes and composition against Pillow reference frames."""
import ctypes as C,io,tempfile,unittest,os,_ctypes
from pathlib import Path
from PIL import Image,ImageDraw
from test_debug_models import build
ROOT=Path(__file__).resolve().parents[1]
class GifTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();p=Path(cls.tmp.name)/'gif.dll'
  build(ROOT/'tests/debug_models/gif_model.c',p,['-shared','-Wno-misleading-indentation'])
  cls.lib=C.CDLL(str(p));cls.lib.model_init.argtypes=(C.c_void_p,C.c_uint);cls.lib.model_canvas.restype=C.POINTER(C.c_ubyte)
 @classmethod
 def tearDownClass(cls):
  if os.name=='nt':_ctypes.FreeLibrary(cls.lib._handle)
  else:_ctypes.dlclose(cls.lib._handle)
  cls.tmp.cleanup()
 def decode(self,data,reference=True):
  buf=C.create_string_buffer(data);self.assertEqual(self.lib.model_init(buf,len(data)),1);count=0
  image=Image.open(io.BytesIO(data))
  while True:
   r=self.lib.model_next()
   if not r:break
   self.assertEqual(r,1);image.seek(count);rgba=image.convert('RGBA');rgb=Image.new('RGBA',rgba.size,'white');rgb.alpha_composite(rgba)
   expected=bytes(((((r*77+g*150+b*29)>>8)*3+127)>>8)for r,g,b,a in rgb.getdata())
   actual=C.string_at(self.lib.model_canvas(),len(expected))
   if reference:self.assertEqual(actual,expected,f'frame {count}')
   self.assertGreaterEqual(self.lib.model_delay(),40);count+=1
  self.assertEqual(count,image.n_frames);return count
 def test_lzw_width_growth_local_palettes_and_subblocks(self):
  frames=[]
  for n in range(3):
   im=Image.new('RGB',(160,120));im.putdata([((i*41+n*71)%256,(i//7*29)%256,(i//160*17+n*59)%256)for i in range(160*120)]);frames.append(im)
  b=io.BytesIO();frames[0].save(b,format='GIF',save_all=True,append_images=frames[1:],duration=[80,120,200],loop=0,optimize=False)
  self.assertEqual(self.decode(b.getvalue()),3)
 def test_transparency_and_restore_disposal(self):
  for disposal in (1,2,3):
   frames=[]
   for n in range(3):
    im=Image.new('RGBA',(64,48),(255,255,255,0));ImageDraw.Draw(im).rectangle((n*12,8,n*12+12,30),fill=(255 if n==0 else 0,255 if n==1 else 0,255 if n==2 else 0,255));frames.append(im)
   b=io.BytesIO();frames[0].save(b,format='GIF',save_all=True,append_images=frames[1:],duration=100,loop=0,disposal=disposal)
   self.assertEqual(self.decode(b.getvalue()),3)
 def test_truncated_and_out_of_bounds_streams(self):
  im=Image.new('RGB',(8,8),'black');b=io.BytesIO();im.save(b,format='GIF');data=b.getvalue()
  for size in range(len(data)):
   buf=C.create_string_buffer(data[:size]);r=self.lib.model_init(buf,size)
   if r:
    for _ in range(4):
     r=self.lib.model_next()
     if r<=0:break
    self.assertEqual(r,-1)
  bad=bytearray(data);bad[6:8]=(161).to_bytes(2,'little');buf=C.create_string_buffer(bytes(bad));self.assertEqual(self.lib.model_init(buf,len(bad)),0)
