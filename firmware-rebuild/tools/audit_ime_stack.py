import source_tree
from pathlib import Path
import os,sys,json,hashlib,subprocess,re,gzip
S=Path(os.environ.get('BBK_MSGBOX_TEST_SOURCE')or Path(__file__).resolve().parents[2]);F=S/'firmware-rebuild';R=S;A=Path(os.environ.get('BBK_MSGBOX_PROOF_ROOT')or F/'build/ime-proof');A.mkdir(parents=True,exist_ok=True);B=F/'build'/os.environ.get('BBK_IME_BUILD','Ime-GUI-WIP-v4')
sys.path.insert(0,str(R/'firmware-rebuild/tools'));import config
sys.path.insert(0,str(F/'tools'));from native_flow import Image
from audit_c_stack import own_frame
O=Path(os.environ.get('BBK_IME_STACK_OUT')or A/'own-stack');O.mkdir(exist_ok=False)
source_names=('gui_ime_characters.c', 'gui_ime_host.c', 'gui_ime_keyboard.c', 'gui_ime_main.c', 'gui_ime_open.c', 'gui_ime_paint.c', 'gui_ime_render.c', 'gui_ime_selector.c', 'gui_ime_state.c', 'gui_rect_reverse.c', 'gui_text_byte_boundary.c', 'pen_capture.c', 'pen_evaluator.c', 'pen_features.c', 'pen_math.c', 'pen_model.c', 'pen_normalizer.c')
spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text());fs=[f for f in spec['functions']if f['source']in source_names];assert len(fs)==56
usage={};objects=[]
for source in sorted({f['source']for f in fs}):
 obj=O/(Path(source).stem+'.o');subprocess.run([str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-fstack-usage',*source_tree.sources(F/'src').includes,'-c',str(source_tree.sources(F/'src').file(source)),'-o',str(obj)],check=True);assert obj.read_bytes()==(B/'C'/obj.name).read_bytes()
 objects.append({'source':source,'object_equal':True,'sha256':hashlib.sha256(obj.read_bytes()).hexdigest()})
 for line in obj.with_suffix('.su').read_text().splitlines():
  loc,count,kind=line.split('\t');usage[loc.rsplit(':',1)[1]]={'compiler_local_bytes':int(count),'kind':kind}
sections={}
for line in subprocess.check_output([str(config.TOOLCHAIN/'llvm-readelf.exe'),'--sections','--wide',str(B/'C/C-probe.elf')],text=True).splitlines():
 m=re.match(r'\s*\[\s*\d+\]\s+(\S+)\s+PROGBITS\s+([0-9a-fA-F]+)\s+\S+\s+([0-9a-fA-F]+)',line)
 if m:sections[m[1]]=(int(m[2],16),int(m[3],16))
with gzip.open(B/'native/opcode-map.json.gz','rt')as f:op=json.load(f)['entries']
body=(B/'kernel-system-C.bin').read_bytes()[64:];im=Image(body,0x2000000,0x2396000,0x2000000+len(body),op);rows=[]
for f in fs:
 at,size=sections['.c_'+f['name']];assert usage[f['name']]['kind']=='static';rows.append({'name':f['name'],'original_entry':f['start'],'section_bytes':size,**usage[f['name']],**own_frame(im,at,at+size)})
names={f['name']for f in fs};r={'result':'PASS_STATIC_OWN_IME56_FRAMES','own_new_entries':56,'new_business_ASM_bytes':0,'objects':objects,'functions':rows,'other_C_helpers':{k:v for k,v in usage.items()if k not in names},'selected_C_section_bytes':sum(v['section_bytes']for v in rows),'max_own_machine_frame':max(v['machine_own_frame_max_bytes']for v in rows),'new_private_BSS_globals':False,'GUI_callbacks_and_ROS_interrupt_nesting_have_no_universal_task_bound':True,'full_transitive_task_stack_bound_proven':False}
(O/'validation.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({k:v for k,v in r.items()if k not in('functions','objects')},indent=2))
