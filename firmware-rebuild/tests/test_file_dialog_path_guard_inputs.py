"""Different incoming scratch tails must become identical explicit test inputs."""
from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from file_dialog_path_guard_inputs import *

class Remote:
 def __init__(self,seed):self.seed=seed;self.mem={};self.writes=[]
 def read(self,a,n):return bytes(self.mem.get(a+i,self.seed)for i in range(n))
 def write(self,a,b):self.writes.append((a,len(b)));self.mem.update({a+i:v for i,v in enumerate(b)})
class FileDialogGuardInputTests(unittest.TestCase):
 def test_long_case_initializes_every_compared_tail_byte_not_the_prefix_or_neighbors(self):
  for size in (65536+1024,MAX_COMPARED):
   guests=[Remote(seed)for seed in (0,0x79,0xf3)]
   for r in guests:
    initialize_long_path_guard_tails(r,size)
    self.assertEqual(r.writes,[(P+PREFIX,size-PREFIX),(NODE+PREFIX,size-PREFIX)])
    for base in (P,NODE):
     self.assertEqual(r.read(base,PREFIX),bytes([r.seed])*PREFIX)
     self.assertEqual(r.read(base+PREFIX,size-PREFIX),bytes(size-PREFIX))
     self.assertEqual(r.read(base+size,1),bytes([r.seed]))
 def test_existing_short_case_does_not_change_inputs(self):
  r=Remote(0xa5);initialize_long_path_guard_tails(r,PREFIX);self.assertEqual(r.writes,[])
 def test_invalid_span_is_rejected_before_any_write(self):
  for size in (0,PREFIX-1,MAX_COMPARED+1,1.5,True):
   r=Remote(0x9a)
   with self.assertRaises(ValueError):initialize_long_path_guard_tails(r,size)
   self.assertEqual(r.writes,[])
if __name__=='__main__':unittest.main()
