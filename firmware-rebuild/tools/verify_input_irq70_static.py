from legacy_sources import flat_sources
from pathlib import Path
import json,os,sys,hashlib,gzip,copy,subprocess,ast,re,shutil
S=Path(os.environ.get('BBK_IRQ70_TEST_SOURCE')or Path(__file__).resolve().parents[2]);F=S/'firmware-rebuild';R=S;A=Path(os.environ.get('BBK_IRQ70_PROOF_ROOT')or F/'build/IRQ70-proof');A.mkdir(parents=True,exist_ok=True);sys.path.insert(0,str(F/'tools'));sys.path.insert(0,str(R/'firmware-rebuild/tools'))
os.environ.update(BBK9288S_SOURCE=os.environ['BBK9288S_SOURCE'],BBK9288S_QEMU=os.environ['BBK9288S_QEMU'],BBK9288S_TOOLCHAIN=os.environ['BBK9288S_TOOLCHAIN'])
import config
from typed_input_vectors import validated_input_vector_slots,validate_input_vector_C_types,validate_input_vector_module
from native_flow import Image
from audit_c_stack import own_frame,cpu_boundary
O=A/(sys.argv[1]if len(sys.argv)>1 else'static-r1');O.mkdir(exist_ok=False);B=F/'build/IRQ70-primary-r1';M=F/'build/IRQ70-moved-r1';p=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text());op=json.loads(gzip.decompress((B/'native/opcode-map.json.gz').read_bytes()))['entries'];original=config.SOURCE.read_bytes()[64:];im=Image(original,0x2000000,0x2000e54,0x2099016,op);slots=validated_input_vector_slots(original,0x2000000,p,im);assert list(slots)==[0x2000118]
types=validate_input_vector_C_types(p,slots,flat_sources(F/'src'),O/'C-types');proof=[]
for b in(B,M):proof+=validate_input_vector_module(p,slots,b/'C',json.loads((b/'C/C-probe.json').read_text()),op)
prefix='#define GUI_MENU_SUPPORT_USE_SDK_TYPES\n'+next(ast.literal_eval(x.value)for x in ast.parse((F/'tools/verify_gui_lifecycle_sdk.py').read_text()).body if isinstance(x,ast.Assign)and any(isinstance(k,ast.Name)and k.id=='prefix'for k in x.targets));h=O/'genuine-SDK.h';h.write_text(prefix);objects=[]
base=[str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Wall','-Wextra','-Werror','-Wno-unused-function','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',str(flat_sources(F/'src'))]
for name,args in(('private',[]),('genuine-SDK',['-I',os.environ['BBK9288S_SDK_INCLUDE'],'-include',str(h)])):
    obj=O/(name+'.o');run=subprocess.run(base+args+['-fstack-usage','-c',str(flat_sources(F/'src')/'input_irq70.c'),'-o',str(obj)],capture_output=True);(O/(name+'.log')).write_bytes(run.stdout+run.stderr);assert run.returncode==0,run.stderr;objects.append(obj.read_bytes())
assert objects[0]==objects[1]==(B/'C/input_irq70.o').read_bytes()==(M/'C/input_irq70.o').read_bytes()
negative=[]
def reject(name,fn):
    try:fn()
    except(ValueError,AssertionError)as e:negative.append({'name':name,'rejected':True,'reason':str(e)});return
    raise AssertionError('bad gate accepted '+name)
bad=copy.deepcopy(p);bad['ROM_input_interrupt_vector_slots'][0]['address']='0x200011c';reject('unproved_vector_position',lambda:validated_input_vector_slots(original,0x2000000,bad,im))
badabi=copy.deepcopy(p);next(f for f in badabi['functions']if f['name']=='native_input_irq70')['return']='unsigned';reject('ordinary_CALL_return_for_hardware_IRQ',lambda:validated_input_vector_slots(original,0x2000000,badabi,im))
module=json.loads((B/'C/C-probe.json').read_text());wrong=copy.deepcopy(module);wrong['C_bodies']['native_input_irq70_body']='0x2009d00';reject('body_target_falls_back_to_original_ROM',lambda:validate_input_vector_module(p,slots,B/'C',wrong,op))
fault=O/'wrong-CPU-frame';fault.mkdir();shutil.copy2(B/'C/C-probe.elf',fault/'C-probe.elf');raw=bytearray((B/'C/C-probe.bin').read_bytes());at=int(module['symbols']['native_input_irq70'],0)-int(module['address'],0);raw[at:at+2]=b'\0\0';(fault/'C-probe.bin').write_bytes(raw);badframe=copy.deepcopy(module);badframe['sha256']=hashlib.sha256(raw).hexdigest();reject('naked_frame_missing_register_save',lambda:validate_input_vector_module(p,slots,fault,badframe,op))
raw=(B/'C/C-probe.bin').read_bytes();base_at=int(module['address'],0);memory=Image(raw,base_at,base_at,base_at+len(raw),op);listing=subprocess.check_output([str(config.TOOLCHAIN/'llvm-readelf.exe'),'--symbols','--wide',str(B/'C/C-probe.elf')],text=True);functions={}
for line in listing.splitlines():
    m=re.match(r'\s*\d+:\s+([0-9a-fA-F]+)\s+(\d+)\s+FUNC\s+\S+\s+\S+\s+\S+\s+(\S+)',line)
    if m:functions[m[3]]=(int(m[1],16),int(m[2]))
frames={}
for name in('native_input_irq70_body','settle_serial_bus'):
    first,size=functions[name];frames[name]={'address':hex(first),'bytes':size,**own_frame(memory,first,first+size)}
entry=int(module['symbols']['native_input_irq70'],0);body=int(module['C_bodies']['native_input_irq70_body'],0);cpu=cpu_boundary(memory,entry,entry+24,'gpio_adc_irq_register_frame',body)
peak=8+72+4+frames['native_input_irq70_body']['machine_own_frame_max_bytes']+4+frames['settle_serial_bus']['machine_own_frame_max_bytes']
receipt={'result':'PASS_IRQ70_PINNED_VECTOR_ACTUAL_TYPES_CPU_FRAME_NEGATIVE_GATES_AND_OWN_BUDGET','actual_vector_slots':[hex(x)for x in slots],'actual_types':types,'actual_primary_and_full_moved_module_frames':proof,'private_actual_SDK_primary_moved_objects_equal':True,'not_a_public_GUI_SDK_slot':True,'negative_gates':negative,'ordinary_C_functions':frames,'CPU_frame':cpu,'single_IRQ_body_nonrecursive_peak_bytes_including_hardware_and_return_PCs':peak,'whole_system_task_ISR_nesting_bound_proven':False,'business_ASM_bytes':0,'necessary_CPU_entry_bytes':24,'volatile_C_delays_not_physical_cycle_timing_proof':True};(O/'validation.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({k:v for k,v in receipt.items()if k not in('actual_types','actual_primary_and_full_moved_module_frames','ordinary_C_functions','CPU_frame')},indent=2))
