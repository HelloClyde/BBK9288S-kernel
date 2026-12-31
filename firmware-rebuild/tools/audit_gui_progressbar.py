"""Pinned SDK progress callback, signed pair machine ABI and new own frames."""
import source_tree
from pathlib import Path
import argparse,gzip,hashlib,json,os,subprocess,sys
F=Path(__file__).resolve().parents[1];sys.path.insert(0,str(F.parent/'firmware-rebuild/tools'));import config
from native_flow import Image
from audit_c_stack import own_frame
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--linked',type=Path,default=F/'build/progress-1209-linked');a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
 sdk=Path(os.environ['BBK9288S_SDK_INCLUDE']).resolve();spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text());new=[f for f in spec['functions']if f['source']in('gui_progressbar.c','runtime_quotrem_pair.c')];assert len(new)==4
 prefix='#define DL_DOWN\n#define GUI_TEXT_USE_SDK_FONT_TYPES\n#define GUI_TEXT_USE_SDK_DRAW_TYPES\n#define GUI_GC_USE_SDK_COLOR_TYPES\n#define NATIVE_GUI_BITMAP_H\n#include "sysCOMM.h"\n#include "ros33/ros33.h"\n#include "ros33/itron.h"\n#include "sysGUI.h"\n#include "RT_table/RT_GUI.h"\n#include "native_gui_progressbar.h"\n'
 checks='_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_progressbar_proc),T_GUI_WndProc),"actual SDK progress callback");\n_Static_assert(__builtin_types_compatible_p(__typeof__(((GALPrefix*)0)->bits_fn),__typeof__(((T_GAL_Output*)0)->BitsPerPixel)),"exact SDK GAL bits_fn");\n_Static_assert(sizeof(NativeProgressData)==16 && __builtin_offsetof(NativeProgressData,position)==8,"private native heap record");\n_Static_assert(STY_PB_NOTIFY==1 && STY_PB_VERTICAL==2 && MSG_PB_SETRANGE==0xF0A0 && MSG_PB_SETSTEP==0xF0A1 && MSG_PB_SETPOS==0xF0A2 && MSG_PB_DELTAPOS==0xF0A3 && MSG_PB_STEPIT==0xF0A4,"fixed SDK progress messages");\n'
 cc=[str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',str(sdk),*source_tree.sources(F/'src').includes]
 env=dict(os.environ)
 for key in('CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','OBJC_INCLUDE_PATH','CLANG_RESOURCE_DIR'):env.pop(key,None)
 probes=[]
 for name,wrong,want in [('positive',None,None),('unsigned-message','int(*Wrong)(int,unsigned,unsigned,unsigned)','T_GUI_WndProc'),('unsigned-return','unsigned(*Wrong)(int,int,unsigned,unsigned)','T_GUI_WndProc'),('raw-GC-integer','int(*Wrong)(unsigned)','__typeof__(((T_GAL_Output*)0)->BitsPerPixel)')]:
  text=prefix+checks
  if wrong:text+='typedef '+wrong+';\n_Static_assert(__builtin_types_compatible_p(Wrong,'+want+'),"wrong same-width type must reject");\n'
  source=out/(name+'.c');source.write_bytes(text.encode());cmd=cc+['-H','-fsyntax-only',str(source)];run=subprocess.run(cmd,capture_output=True,env=env);(out/(name+'.log')).write_bytes(run.stdout+run.stderr)
  assert bool(run.returncode)==bool(wrong),(name,run.stderr)
  if wrong:assert b'static assertion failed'in run.stderr
  probes.append({'name':name,'exit':run.returncode,'expected_rejection':bool(wrong),'source_sha256':sha(source),'command':cmd})
 forced=out/'actual-SDK.h';forced.write_bytes((prefix+checks).encode());objects=[]
 for name in('gui_progressbar','gui_lifecycle_classes'):
  target=out/(name+'.o');cmd=cc+['-include',str(forced),'-c',str(source_tree.sources(F/'src').file(name+'.c')),'-o',str(target)];run=subprocess.run(cmd,capture_output=True,env=env);(out/(name+'.log')).write_bytes(run.stdout+run.stderr);assert run.returncode==0,(name,run.stderr)
  original=a.linked/'C'/(name+'.o');assert target.read_bytes()==original.read_bytes(),name+' SDK object differs'
  objects.append({'name':name,'source_sha256':sha(source_tree.sources(F/'src').file(name+'.c')),'object_sha256':sha(target),'SDK_object_byte_equal':True,'command':cmd})
 with gzip.open(a.linked/'native/opcode-map.json.gz','rt')as stream:ops=json.load(stream)['entries']
 raw=config.SOURCE.read_bytes()[64:];factory=Image(raw,0x2000000,0x2000e54,0x2099016,ops);module=json.loads((a.linked/'C/C-probe.json').read_text());base=int(module['address'],0);data=(a.linked/'C/C-probe.bin').read_bytes();image=Image(data,base,base,base+len(data),ops)
 rows=[]
 for f in new:
  start=int(f['start'],0);end=int(f['end'],0);linked=int(module['symbols'][f['name']],0);flow=image.trace(linked);last=max(i.end for i in flow['instructions'].values());nf=factory.trace(start)
  rows.append({'name':f['name'],'source':f['source'],'source_sha256':sha(source_tree.sources(F/'src').file(f['source'])),'original_first':f['start'],'original_end':f['end'],'original_sha256':hashlib.sha256(raw[start-0x2000000:end-0x2000000]).hexdigest(),'original_own_frame':own_frame(factory,start,end),'linked_entry':hex(linked),'linked_CFG_end':hex(last),'C_own_frame':own_frame(image,linked,last),'linked_calls':{hex(k):v for k,v in flow['calls'].items()},'linked_unresolved':flow['unresolved'],'native_unresolved':nf['unresolved']})
  assert not any(start<=target<end for target in flow['calls'])
 # Compile the ordinary u64 caller. The resulting machine caller consumes R4/R5;
 # actual three-VM normal pair observations independently compare both words.
 pair=out/'pair-caller.c';pair.write_text('#include "native_gui_progressbar.h"\nunsigned highword(int a,int b){return (unsigned)(native_runtime_QuotRemPair(a,b)>>32);}\nunsigned lowword(int a,int b){return (unsigned)native_runtime_QuotRemPair(a,b);}\n');cmd=cc+['-S',str(pair),'-o',str(out/'pair-caller.s')];subprocess.run(cmd,check=True,env=env)
 report={'result':'PASS','SDK_positive':1,'SDK_negative_rejections':3,'actual_SDK_objects':objects,'probes':probes,'new_C_own_frames':rows,'private_pair_contract':'ordinary C33 u64: low R4 remainder, high R5 quotient; no nominal SDK declaration exists','whole_call_stack_or_hardware_timing_proved':False,'source_image_sha256':sha(config.SOURCE),'module_sha256':module['sha256'],'compiler_sha256':sha(config.TOOLCHAIN/'clang.exe')};(out/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
