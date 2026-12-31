"""Original/C word-copy CFG and actual private/SDK consumer type probes."""
import source_tree
from pathlib import Path
import argparse,gzip,hashlib,json,os,subprocess
from test_c_recovery import ROOT,config
from native_flow import Image
from audit_c_stack import own_frame
from initialized_data_state import ROM,RAM,END,SIZE,typed_fields

def audit(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);F=ROOT/'firmware-rebuild'
    raw=config.SOURCE.read_bytes()[64:]
    op=json.loads(gzip.decompress((F/'build/system-linked/native/opcode-map.json.gz').read_bytes()))['entries']
    original=Image(raw,0x2000000,0x2000000,0x2099016,op)
    flow=original.trace(0x2004772)
    assert not flow['calls']and not flow['unresolved']
    assert {at for i in flow['instructions'].values()for at in range(i.address,i.end)}==set(range(0x2004772,0x2004794))
    registers={15:0}
    for at in (0x2004772,0x2004778,0x200477e):original.constant_step(original.decode(at),registers)
    assert (registers[6],registers[8],registers[7])==(ROM,RAM,END)
    assert original.decode(0x200478a).word==0x316a and original.decode(0x200478c).word==0x3d8a
    spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text())
    module=json.loads((F/'build/system-linked/C/C-probe.json').read_text());data=(F/'build/system-linked/C/C-probe.bin').read_bytes()
    base=int(module['address'],16);entry=int(module['symbols']['native_runtime_initialize_data'],16)
    candidate=Image(data,base,base,base+len(data),op);C=candidate.trace(entry)
    assert not C['calls']and not C['unresolved']
    code=sorted(C['instructions'].values(),key=lambda i:i.address);end=max(i.end for i in code)
    assert {at for i in code for at in range(i.address,i.end)}==set(range(entry,end))
    sdk=Path(os.environ['BBK9288S_SDK_INCLUDE'])
    prefix='''#define DL_DOWN
#define GUI_TEXT_USE_SDK_FONT_TYPES
#define GUI_GC_USE_SDK_COLOR_TYPES
#include "sysCOMM.h"
#include "ros33/ros33.h"
#include "ros33/itron.h"
#include "sysGUI.h"
#include "RT_table/RT_GUI.h"
#include "native_runtime.h"
#include "native_gui_font_lifecycle.h"
'''
    probes=[]
    conditions=(('positive','sizeof(unsigned)==4 && __builtin_types_compatible_p(__typeof__(&native_runtime_initialize_data),void(*)(void)) && __builtin_offsetof(T_GUI_CharsetOps,is_this_charset)==32 && __builtin_types_compatible_p(__typeof__(&native_gui_font_ISOMatches),__typeof__(((T_GUI_CharsetOps*)0)->is_this_charset))'),
        ('wrong-return','__builtin_types_compatible_p(__typeof__(&native_runtime_initialize_data),int(*)(void))'),
        ('wrong-argument','__builtin_types_compatible_p(__typeof__(&native_runtime_initialize_data),void(*)(unsigned))'),
        ('wrong-consumer-field-offset64','__builtin_offsetof(T_GUI_CharsetOps,is_this_charset)==64'),
        ('wrong-consumer-signed-char','__builtin_types_compatible_p(__typeof__(((T_GUI_CharsetOps*)0)->is_this_charset),unsigned(*)(const signed char*))'))
    for name,condition in conditions:
        source=out/(name+'.c');obj=out/(name+'.o')
        source.write_bytes((prefix+'_Static_assert('+condition+',"initialized-data producer / SDK consumer ABI");\n').encode())
        command=[str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-Werror',
            '-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',str(sdk),*source_tree.sources(F/'src').includes,'-c',str(source),'-o',str(obj)]
        run=subprocess.run(command,capture_output=True,text=True)
        (out/(name+'.log')).write_bytes((run.stdout+run.stderr).encode())
        assert (run.returncode==0)==(name=='positive'),(name,run.stderr)
        if name!='positive':assert 'static assertion failed'in run.stderr
        probes.append({'name':name,'actual_exit':run.returncode,'source_SHA256':hashlib.sha256(source.read_bytes()).hexdigest()})
    result={'result':'PASS_ORIGINAL_C_COPY_CFG_AND_PRIVATE_SDK_TYPES','fixed_input_SHA256':hashlib.sha256(config.SOURCE.read_bytes()).hexdigest(),
        'original_range':['0x2004772','0x2004794'],'original_SHA256':hashlib.sha256(raw[0x4772:0x4794]).hexdigest(),
        'source_ROM':[hex(ROM),hex(ROM+SIZE)],'destination_RAM':[hex(RAM),hex(END)],'copy_bytes':SIZE,'word_copies':SIZE//4,
        'original_calls':[],'C_calls':[],'C_range':[hex(entry),hex(end)],'C_code_bytes':end-entry,
        'original_own_frame':own_frame(original,0x2004772,0x2004794),'C_own_frame':own_frame(candidate,entry,end),
        'BSS_or_zero_fill':False,'special_register_operation_or_new_ASM':False,'original_body_used_by_C':False,
        'current_exact_typed_ROM_source_fields':len(typed_fields(spec)),'field_count_is_not_a_global_limit':True,
        'compiler_probes':probes,'private_initializer_void_ABI_not_published_SDK_API':True,
        'SDK_consumer_headers':{p:hashlib.sha256((sdk/p).read_bytes()).hexdigest()for p in ('common/sysTypes.h','gui/guiCommon.h','gui/guiGdi.h','RT_table/RT_GUI.h')},
        'complete_task_stack_or_physical_memory_acceptance':False}
    (out/'VALIDATION.json').write_bytes((json.dumps(result,indent=2)+'\n').encode());return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True)
    print(json.dumps(audit(parser.parse_args().out),indent=2))
