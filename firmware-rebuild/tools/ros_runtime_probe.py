"""Build the test-only real-alarm/GUI-wait coordinator; never part of firmware."""
from pathlib import Path
import json,subprocess,sys
from test_c_recovery import ROOT, config
from test_ros_wait import WAKE_PROBE as ADDRESS, WAKE_MARK as STATE
from c33_link_relocations import repair
from c33_assembly import symbols as elf_symbols,sha
STATE_WORDS=92

def build(directory,names):
 d=Path(directory);d.mkdir(parents=True,exist_ok=True);source=ROOT/'firmware-rebuild/tests/fixtures/coordinated_wakeup_probe.c';obj=d/'coordinated.o';elf=d/'coordinated.elf';binary=d/'coordinated.bin';script=d/'coordinated.ld';tc=config.TOOLCHAIN
 subprocess.run([str(tc/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-fno-stack-protector','-c',str(source),'-o',str(obj)],check=True)
 bindings={'probe_def_alm':names['native_ros_def_alm'],'probe_tslp_tsk':names['native_ros_tslp_tsk'],'probe_wup_tsk':names['native_ros_wup_tsk'],'probe_rel_wai':names['native_ros_rel_wai'],'probe_twai_sem':names['native_ros_twai_sem'],'probe_ret_tmr':names['native_ros_ret_tmr'],'probe_state':STATE,'probe_tick':names['native_system_tick'],'probe_current':names['native_current_tcb'],'probe_task_base':names['native_tcb_base']}
 script.write_text('ENTRY(coordinated_arm_and_sleep)\nSECTIONS { . = '+hex(ADDRESS)+'; .probe : { *(.probe_callback) *(.probe_call) *(.probe_body) *(.text*) *(.rodata*) } /DISCARD/ : { *(.comment*) *(.note*) *(.llvm_addrsig) } }\n'+'\n'.join(n+' = '+hex(a)+';'for n,a in bindings.items())+'\n')
 subprocess.run([str(tc/'ld.lld.exe'),'--emit-relocs','-T',str(script),str(obj),'-o',str(elf)],check=True);repair(elf);subprocess.run([str(tc/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True);found=elf_symbols(elf,tc/'llvm-readelf.exe')
 report={'source_sha256':sha(source),'binary_sha256':sha(binary),'probe_address':hex(ADDRESS),'arm_sleep_entry':hex(found['coordinated_arm_and_sleep']),'callback_entry':hex(found['coordinated_wake_callback']),'bindings':{n:hex(a)for n,a in bindings.items()},'state_address':hex(STATE),'state_words':STATE_WORDS,'part_of_firmware':False,'kernel_or_ROS_state_fixtures':False,'coordination':'one GUI task C call arms actual alarm and enters actual wait','wait_modes':{'0':'tslp / wait flag1 / wup return0','1':'twai_sem(8,timeout) / wait flag0x20 / rel_wai return-86'},'mode_state_word':24,'rearm':'only current==target, target not waiting, phase pre-sleep; alternate unused native alarm node; max8 attempts; -63 never accepted'}
 (d/'coordinated-probe.json').write_text(json.dumps(report,indent=2)+'\n');return binary,found['coordinated_arm_and_sleep'],report
