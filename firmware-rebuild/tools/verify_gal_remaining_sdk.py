"""True SDK types, product TU equality and deliberate wrong-ABI rejections."""
import source_tree
from pathlib import Path
import argparse,hashlib,json,subprocess
from test_c_recovery import ROOT,config
from gui_gal_remaining_sdk import build as build_callers
from time_settings_sdk_probe import _environment

def verify(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False);F=ROOT/'firmware-rebuild'
    build_callers(out/'callers')
    import os
    sdk=Path(os.environ.get('BBK9288S_SDK_INCLUDE',ROOT.parent/'BBK9288S-sdk/vendor/Down_Include'))
    prefix='''#define DL_DOWN
#define GUI_GC_USE_SDK_COLOR_TYPES
#include "sysCOMM.h"
#include "ros33/ros33.h"
#include "ros33/itron.h"
#include "sysGUI.h"
#include "RT_table/RT_GUI.h"
#undef FN
'''
    header=out/'real-sdk.h';header.write_text(prefix);env=_environment();rows=[]
    sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
    flags=[str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',str(sdk),*source_tree.sources(F/'src').includes]
    for name in('gui_fb2_remaining','gui_gal_transfer'):
        obj=out/(name+'.o');args=flags+['-include',str(header),'-c',str(source_tree.sources(F/'src').file(name+'.c')),'-o',str(obj)]
        run=subprocess.run(args,capture_output=True,text=True,env=env);(out/(name+'.log')).write_text(run.stdout+run.stderr);assert run.returncode==0,run.stderr
        normal=F/'build/system-linked/C'/(name+'.o');assert obj.read_bytes()==normal.read_bytes(),name
        rows.append({'source':name,'command':args,'normal_and_true_SDK_object_sha256':sha(obj)})
    pairs=[('T_GAL_GraphicContext',n,'native_gui_fb2_'+n)for n in('PutHLine','GetHLine','PutVLine','GetVLine','GetBox','PutImageArea')]
    pairs += [('T_GAL_Output',n,'native_gui_gal_'+n)for n in('GetPalette','SetPalette','GetBox','PutHLine','GetHLine','PutVLine','GetVLine','PutImageArea','PutSubImageArea')]
    assertions='\n'.join('_Static_assert(__builtin_types_compatible_p(__typeof__(&'+fn+'),__typeof__((('+record+'*)0)->'+field+')),"SDK callback '+field+'");'for record,field,fn in pairs)
    base=prefix+'#include "gui_gal_driver_completion.h"\n'
    controls=[('positive',assertions),('wrong-read-return','_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_fb2_GetHLine),int(*)(T_GAL_pGC,int,int,int,void*)),"wrong read return");'),('wrong-image-return','_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_fb2_PutImageArea),void(*)(T_GAL_pGC,unsigned,unsigned,unsigned,unsigned,unsigned char*,int,int,int)),"wrong image return");'),('wrong-const-buffer','_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_fb2_PutHLine),void(*)(T_GAL_pGC,int,int,int,const void*)),"wrong buffer const");'),('wrong-field-offset','_Static_assert(__builtin_offsetof(T_GAL_GraphicContext,GetHLine)==128,"wrong field");'),('wrong-full-SDK-size','_Static_assert(sizeof(T_GAL_GraphicContext)==168,"native prefix is not full SDK record");')]
    probes=[]
    for name,text in controls:
        src=out/(name+'.c');src.write_text(base+text+'\n');args=flags+['-c',str(src),'-o',str(out/(name+'.o'))]
        run=subprocess.run(args,capture_output=True,text=True,env=env);(out/(name+'.log')).write_text(run.stdout+run.stderr)
        assert(run.returncode==0)==(name=='positive'),(name,run.stderr)
        if name!='positive':assert'static assertion failed'in run.stderr,(name,run.stderr)
        probes.append({'name':name,'command':args,'actual_exit':run.returncode,'source_sha256':sha(src)})
    result={'result':'PASS_TRUE_SDK_PRODUCT_TYPES_AND15_CALLBACKS','product_TUs_byte_identical':rows,'positive_type_assertions':15,'probes':probes,'native_GC_prefix_bytes':168,'actual_full_SDK_GC_bytes':172,'full_record_nominal_equivalence_claimed':False,'whole_system_C_complete':False}
    (out/'VALIDATION.json').write_text(json.dumps(result,indent=2)+'\n');return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(verify(a.out),indent=2))
