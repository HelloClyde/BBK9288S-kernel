"""New GUI48 real own frames, never a complete GUI task stack bound."""
import source_tree
from pathlib import Path
import gzip,hashlib,json,re,subprocess
from test_c_recovery import config
from native_flow import Image
from audit_c_stack import own_frame
from gui_lifecycle_cases import SOURCE_NAMES
F=Path(__file__).resolve().parents[1];B=F/'build/system-linked';O=F/'build/gui-lifecycle-stack-v5';O.mkdir(parents=True,exist_ok=True)
spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text());selected=[f for f in spec['functions']if f['source']in SOURCE_NAMES];assert len(selected)==58
usage={};objects=[]
for source in SOURCE_NAMES:
 obj=O/(Path(source).stem+'.o');cmd=[str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-fstack-usage',*source_tree.sources(F/'src').includes,'-c',str(source_tree.sources(F/'src').file(source)),'-o',str(obj)]
 subprocess.run(cmd,check=True);assert obj.read_bytes()==(B/'C'/obj.name).read_bytes(),source
 objects.append({'source':source,'object_sha256':hashlib.sha256(obj.read_bytes()).hexdigest(),'actual_linked_object_byte_equal':True})
 for line in obj.with_suffix('.su').read_text().splitlines():
  location,count,kind=line.split('\t');usage[location.rsplit(':',1)[1]]={'compiler_reported_local_bytes':int(count),'compiler_kind':kind}
listing=subprocess.check_output([str(config.TOOLCHAIN/'llvm-readelf.exe'),'--sections','--wide',str(B/'C/C-probe.elf')],text=True);sections={}
for line in listing.splitlines():
 m=re.match(r'\s*\[\s*\d+\]\s+(\S+)\s+PROGBITS\s+([0-9a-fA-F]+)\s+\S+\s+([0-9a-fA-F]+)',line)
 if m:sections[m[1]]=(int(m[2],16),int(m[3],16))
with gzip.open(B/'native/opcode-map.json.gz','rt')as stream:op=json.load(stream)['entries']
body=(B/'kernel-system-C.bin').read_bytes()[64:];im=Image(body,0x2000000,0x2396000,0x2000000+len(body),op);rows=[]
for f in selected:
 at,size=sections['.c_'+f['name']];row={'name':f['name'],'address':hex(at),'code_bytes':size,**usage[f['name']],**own_frame(im,at,at+size)};assert row['compiler_kind']=='static';rows.append(row)
r={'result':'PASS','original_entries':len(rows),'own_machine_frame_max_bytes':max(x['machine_own_frame_max_bytes']for x in rows),'functions':rows,'objects':objects,'transitive_GUI_task_stack_bound_proven':False,'calls_and_return_addresses_interrupts_native_backends_not_in_own_frame':True}
(O/'validation.json').write_text(json.dumps(r,indent=2)+'\n');print('PASS',len(rows),r['own_machine_frame_max_bytes'])
