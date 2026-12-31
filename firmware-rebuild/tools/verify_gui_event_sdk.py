"""Real SDK IAL and IdleHandler types, including actual C object identity."""
import source_tree
from pathlib import Path
import argparse,ast,hashlib,json,os,subprocess,sys
F=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(F.parent/'firmware-rebuild/tools'))
import config
S=Path(os.environ['BBK9288S_SDK_INCLUDE'])
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--build',type=Path,default=F/'build/system-linked')
parser.add_argument('--out',type=Path,default=F/'build/event-SDK')
args=parser.parse_args();O=args.out;O.mkdir(parents=True,exist_ok=True)
old=ast.parse((F/'tools/verify_gui_lifecycle_sdk.py').read_text('utf-8'))
prefix=next(ast.literal_eval(n.value)for n in old.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='prefix'for t in n.targets))
prefix+='\n#include "gui/guiMsg.h"\n#include "gui_event_internal.h"\n'
data=json.loads((F/'profiles/typed-gui-event-callbacks-9288s.json').read_text('utf-8'))
checks=[]
for row in data['slots']:
    checks.append('_Static_assert(__builtin_types_compatible_p(__typeof__(&'+row['provider']+'),__typeof__(((T_IAL_Input*)0)->'+row['typed_field']['field']+')),"actual SDK '+row['typed_field']['field']+'");')
checks.extend([
 '_Static_assert(__builtin_types_compatible_p(native_gui_queue_wait_proc,T_MSG_IdleHandler),"SDK IdleHandler forward");',
 '_Static_assert(__builtin_types_compatible_p(T_MSG_IdleHandler,native_gui_queue_wait_proc),"SDK IdleHandler reverse");',
 '_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_lifecycle_AcquireEvents),T_MSG_IdleHandler),"actual callback C definition");',
 '_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_lifecycle_AcquireEvents),__typeof__(&fnMSG_IdleHandler)),"public SDK idle declaration");',
 '_Static_assert(sizeof(T_IAL_Input)==56 && __builtin_offsetof(T_IAL_Input,WaitEvent)==52,"SDK IAL offsets");',
 '_Static_assert(__builtin_offsetof(T_MSG_MsgQueue,OnIdle)==12 && __builtin_offsetof(native_gui_queue_fields,wait_proc)==12,"exact callback field only; records not claimed nominal aliases");',
])
negative=[
 ('old-unsigned-address-idle','unsigned (*Wrong)(unsigned,unsigned)','T_MSG_IdleHandler'),
 ('address-idle','void (*Wrong)(unsigned,unsigned)','T_MSG_IdleHandler'),
 ('signed-bool-idle','void (*Wrong)(T_MSG_pMsgQueue,int)','T_MSG_IdleHandler'),
 ('unsigned-coordinate','unsigned (*Wrong)(void)','__typeof__(((T_IAL_Input*)0)->GetMouseX)'),
 ('unsigned-xy','void (*Wrong)(unsigned,unsigned)','__typeof__(((T_IAL_Input*)0)->SetMouseXY)'),
 ('signed-wait-bool','int (*Wrong)(int)','__typeof__(((T_IAL_Input*)0)->WaitEvent)'),
]
cc=[str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-Werror','-Wno-invalid-source-encoding','-Wno-nonportable-include-path','-I',str(S),*source_tree.sources(F/'src').includes]
env=dict(os.environ)
for key in ('CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','OBJC_INCLUDE_PATH','CLANG_RESOURCE_DIR'):env.pop(key,None)
results=[]
for name,decl,want in [('positive',None,None),*negative]:
    code=prefix+'\n'.join(checks)+'\n'
    if decl:code+='typedef '+decl+';\n_Static_assert(__builtin_types_compatible_p(Wrong,'+want+'),"wrong type must reject");\n'
    p=O/(name+'.c');p.write_text(code,encoding='utf-8')
    r=subprocess.run(cc+['-fsyntax-only',str(p)],capture_output=True,text=True,env=env)
    (O/(name+'.log')).write_text(r.stdout+r.stderr,encoding='utf-8')
    assert (r.returncode!=0)==bool(decl),(name,r.stderr)
    if decl:assert 'static assertion failed'in r.stderr,r.stderr
    results.append({'name':name,'expected_rejection':bool(decl),'exit':r.returncode,'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
forced=O/'actual-SDK.h';forced.write_text(prefix+'\n'.join(checks)+'\n#ifdef FN\n#undef FN\n#endif\n',encoding='utf-8');objects=[]
for name in ('gui_event_queue','gui_event_input','gui_event_hardware','gui_lifecycle','gui_get_message'):
    obj=O/(name+'.o');r=subprocess.run(cc+['-include',str(forced),'-c',str(source_tree.sources(F/'src').file(name+'.c')),'-o',str(obj)],capture_output=True,text=True,env=env)
    (O/(name+'.log')).write_text(r.stdout+r.stderr,encoding='utf-8');assert r.returncode==0,(name,r.stderr)
    ordinary=args.build/'C'/(name+'.o');assert obj.read_bytes()==ordinary.read_bytes(),name+' real SDK object differs'
    objects.append({'name':name,'sha256':hashlib.sha256(obj.read_bytes()).hexdigest(),'actual_SDK_object_byte_equal':True})
report={'result':'PASS','actual_SDK_include':str(S),'positive_assertions':len(checks),'negative_checks':len(negative),'semantic_tests':results,'ordinary_objects':objects,'no_function_pointer_cast_used':True,'private_queue_record_not_claimed_nominal_SDK_alias':True}
(O/'validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report,indent=2))
