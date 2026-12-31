"""Only linked target C and moved target C; never executes factory/old-C row input."""
import source_tree
from pathlib import Path
import os,sys,json,struct,hashlib
import argparse,shutil
R=Path(__file__).resolve().parents[2];S=R;F=S/'firmware-rebuild';B=F/'build/system-linked'
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--reuse-moved',type=Path);args=p.parse_args();out=args.out;out.mkdir(parents=True,exist_ok=False)
sys.path.insert(0,str(R/'firmware-rebuild/tools'));import config
sys.path.insert(0,str(F/'tools'));from test_system_c import OracleGuest
from link_c_module import build as link_C
from oracle_module_ownership import choose_isolated_moved_address
spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text());primary=json.loads((B/'C/C-probe.json').read_text());receipt=json.loads((B/'system-C-build-validation.json').read_text());assert hashlib.sha256((B/'kernel-system-C.bin').read_bytes()).hexdigest()==receipt['output_sha256']
binding={k:receipt[k]for k in ('C_profile_sha256','C_sources_sha256','C_headers_sha256','output_sha256')};moved_folder=out/'moved'
if args.reuse_moved:
 assert json.loads((args.reuse_moved/'product-source-binding.json').read_text())==binding
 shutil.copytree(args.reuse_moved,moved_folder);moved=json.loads((moved_folder/'C-probe.json').read_text())
else:moved=link_C(moved_folder,address=choose_isolated_moved_address(primary),profile=F/'profiles/system-c-recovery-9288s.json',image_link=True)
(moved_folder/'product-source-binding.json').write_text(json.dumps(binding,indent=2)+'\n')
name='native_gui_packed2_OperationRow';old={int(f['start'],0)for f in spec['functions']if f['name']in [name,'native_gui_packed2_ApplyByteOperation']};pix=0x27d0000;source=pix+0x200
# Independent per-pixel reference uses a bit string; no translated native byte/shift loop.
def reference(before,src,x,y,width,phase,operation):
 result=bytearray(before);bits=''.join(f'{b:08b}'for b in src)
 for i in range(width):
  pixel=y*160+x+i;byte=pixel//4;lane=pixel%4;shift=6-lane*2;old=(result[byte]>>shift)&3;value=int(bits[phase+2*i:phase+2*i+2],2)
  value=[value,value|old,value&old,3-value,3-old][operation]
  result[byte]=(result[byte]&~(3<<shift))|(value<<shift)
 return bytes(result)
cases=[(1,0,2,2,1)]+[(x,1,width,phase,op)for x in [0,1,3,4]for width in [1,2,5,8]for phase in [0,1,2,3,4,6,7]for op in range(5)];reports=[]
for label,meta,blob in [('linked-target-C',primary,B/'C/C-probe.bin'),('moved-target-C',moved,moved_folder/'C-probe.bin')]:
 g=OracleGuest(B/'kernel-system-C.bin',out,label);journal=(out/(label+'-calls.jsonl')).open('a')
 try:
  assert hashlib.sha256(blob.read_bytes()).hexdigest()==meta['sha256'];g.remote.write(int(meta['address'],0),blob.read_bytes());g.remote.write(int(spec['fixed_RAM_objects']['native_gui_screen_width']['address'],0),struct.pack('<I',160));assert g.remote.read(int(spec['fixed_RAM_objects']['native_gui_screen_width']['address'],0),4)==struct.pack('<I',160)
  for at in old:assert g.remote.command(f'Z0,{at:x},2')=='OK'
  digests=[]
  for index,(x,y,width,phase,op)in enumerate(cases):
   journal.write(json.dumps({'index':index,'vector':[x,y,width,phase,op],'entry':meta['symbols'][name]})+'\n');journal.flush()
   before=bytes((i*37+index*11+9)&255 for i in range(128));src=bytes((i*53+index*7+23)&255 for i in range(16));g.remote.write(pix,before);g.remote.write(source,src);_,events=g.run(int(meta['symbols'][name],0),[pix,x,y,width,source,phase,op]);assert not events
   actual=g.remote.read(pix,128);expected=reference(before,src,x,y,width,phase,op);assert actual==expected,(label,index,x,y,width,phase,op)
   digests.append(hashlib.sha256(actual).hexdigest())
  reports.append({'target':label,'module_sha256':meta['sha256'],'cases':len(cases),'digests':digests});print('TARGET_ONLY_PIXEL_REFERENCE_PASS',label,len(cases),flush=True)
 finally:journal.close();g.close()
assert reports[0]['digests']==reports[1]['digests']
report={'result':'PASS_TARGET_C_AND_MOVED_C_INDEPENDENT_PER_PIXEL_REFERENCE','cases_per_target':len(cases),'exact_previously_unsafe_factory_input_tested_only_on_target_C':cases[0],'factory_or_old_C_row_calls':0,'factory_body_guards':sorted(old),'kernel_sha256':hashlib.sha256((B/'kernel-system-C.bin').read_bytes()).hexdigest(),'packed_operations_C_sha256':hashlib.sha256((source_tree.sources(F/'src').file('gui_packed_operations.c')).read_bytes()).hexdigest(),'reports':reports,'physical_device':False,'factory_equivalence_for_forbidden_input':'NOT_CLAIMED','whole_system_C_complete':False};(out/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
