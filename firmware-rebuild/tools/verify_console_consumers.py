"""Run the unchanged real-font GUI consumers and verify console lease restoration."""
from pathlib import Path
import argparse,json,hashlib,gzip,importlib
from test_system_c import OracleGuest
from test_c_recovery import ROOT,STOP,config
from oracle_provider_aliases import original_provider_symbols,selected_C_provider_symbols,expand_provider_aliases
from fs_stream_oracle_common import REQUIRED_GUEST_QEMU_ARGS
from console_state import CONSOLE_RANGES
def run(moved_folder,out,groups=None):
    F=ROOT/'firmware-rebuild';out=Path(out);out.mkdir(parents=True,exist_ok=True);moved_folder=Path(moved_folder)
    spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text());main=json.loads((F/'build/system-linked/C/C-probe.json').read_text());moved=json.loads((moved_folder/'C-probe.json').read_text())
    tables=[original_provider_symbols(spec),*[selected_C_provider_symbols(spec,{**m['symbols'],**m['CPU_labels'],**m['C_support']})for m in [main,moved]]];tables=[expand_provider_aliases(spec,n)for n in tables]
    results=[]
    for label,module_name,entry in [('Time','test_runtime_time_settings','exercise_gui'),('Settings','test_runtime_system_settings','exercise_gui'),('Resource','test_runtime_resource_manager','exercise')]:
        if groups and label not in groups:continue
        folder=out/label;folder.mkdir(exist_ok=True);guests=[];before=[]
        try:
            for i,image in enumerate([config.SOURCE,F/'build/system-linked/kernel-system-C.bin',config.SOURCE]):
                g=OracleGuest(image,folder,str(i),qemu_args=(*REQUIRED_GUEST_QEMU_ARGS,'-cpu','c33l05,exit-on-halt=off'));guests.append(g)
                g.void_entries={tables[i][f['name']]for f in spec['functions']if f['return']=='void'};g.desktop_entry=tables[i]['native_gui_desktop_proc']
                m=[None,main,moved][i]
                for key in ['text_rendering_inputs','draw_text_inputs','font_lifecycle_inputs']:setattr(g,key,{'profile':spec,'module':m,'breakpoints':{STOP}})
                for key in ['fillbox_inputs','bitmap_inputs','move_bitblt_inputs','hardware_copy_inputs']:setattr(g,key,{'profile':spec,'module':m})
                g.hw_copy_inputs={'existing_breakpoints':frozenset({STOP})}
                before.append([(a,g.remote.read(a,n))for a,n in CONSOLE_RANGES])
            guests[2].remote.write(int(moved['address'],16),(moved_folder/'C-probe.bin').read_bytes())
            result=getattr(importlib.import_module(module_name),entry)(guests,tables,folder)
            for g,regions in zip(guests,before):
                for a,data in regions:assert g.remote.read(a,len(data))==data,('console caller lease leaked',label,hex(a))
            for i,m in [(1,main),(2,moved)]:assert hashlib.sha256(guests[i].remote.read(int(m['address'],16),m['bytes'])).hexdigest()==m['sha256']
            with gzip.open(folder/'actual-cases.json.gz','wt',encoding='utf8')as f:json.dump(result,f)
            results.append({'family':label,'result':result['result'],'case_records':len(result['cases']),'logical_calls':result['function_calls'],'all_three_exact_console_ranges_restored':True})
            print('GUI console consumer PASS',results[-1],flush=True)
        finally:
            for g in guests:g.close()
    report={'result':'PASS_TRUE_FONT_INIT_CONSOLE_GUI_CONSUMERS','groups':results,'records':sum(r['case_records']for r in results),'NAND_opened':False,'physical_device':False}
    (out/'VALIDATION.json').write_bytes((json.dumps(report,indent=2)+'\n').encode());return report
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--moved',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--group',action='append');a=p.parse_args();run(a.moved,a.out,set(a.group or[]))
