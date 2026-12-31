"""Actual factory/bad-Clang branch trace; no post-call PC/register writes."""
import source_tree
from pathlib import Path
import gzip,hashlib,json,shutil
from native_flow import Image
from test_c_recovery import config,STOP
from test_system_c import OracleGuest
from fs_stream_oracle_common import REQUIRED_GUEST_QEMU_ARGS
from oracle_provider_aliases import original_provider_symbols,selected_C_provider_symbols,expand_provider_aliases
from gui_combo_edit_scope import _Guest,_Remote
from gui_event_cases import initialize,QUEUE,EVENT,U,W

F=Path(__file__).resolve().parents[1]
BAD=F/'build/event-linked-v3'

class BranchObserver(_Remote):
    def __init__(self,remote,image,compare,steps):
        super().__init__(remote,{STOP});self.image=image;self.compare=compare;self.steps=steps;self.events=[]
        assert self.command(f'Z0,{compare:x},2')=='OK'
    def command(self,command):
        if command!='c':return super().command(command)
        while True:
            result=super().command('c');assert result.startswith(('T05','S05'))
            registers=self.regs()
            if registers[16]!=self.compare:return result
            assert super().command(f'z0,{self.compare:x},2')=='OK'
            for _ in range(self.steps):
                before=self.regs();pc=before[16];instruction=self.image.decode(pc)
                result=super().command('s');assert result.startswith(('T05','S05'))
                self.events.append({'PC':hex(pc),'decoded':instruction.text,'EXT':list(instruction.ext),
                                    'before_all21_registers':before,'after_all21_registers':self.regs()})

def run():
    out=F/'build/event-CCR-causal-probe';out.mkdir(parents=True,exist_ok=True)
    spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text('utf-8'))
    module=json.loads((BAD/'C/C-probe.json').read_text('utf-8'))
    assert hashlib.sha256((BAD/'kernel-system-C.bin').read_bytes()).hexdigest()=='6f26737f8eefb94f1bd9f35a5f0b1169b6f0e220ee586401198a54af62c3874b'
    assert module['sha256']=='5d3ddc71e477c4086aae95a24c5aef5d76a46db9b7305eb20d8b1b7c44498c9e'
    op=json.loads(gzip.decompress((BAD/'native/opcode-map.json.gz').read_bytes()))['entries']
    records=[]
    for index,kernel in enumerate([config.SOURCE,BAD/'kernel-system-C.bin']):
        names=expand_provider_aliases(spec,original_provider_symbols(spec)if index==0 else selected_C_provider_symbols(spec,{**module['symbols'],**module.get('CPU_labels',{}),**module.get('C_support',{})}))
        if index==0:raw=config.SOURCE.read_bytes()[64:];base=0x2000000;image=Image(raw,base,0x2000e54,0x2099016,op);compare=0x2037366;steps=3
        else:
            raw=(BAD/'C/C-probe.bin').read_bytes();base=int(module['address'],0);image=Image(raw,base,base,base+len(raw),op)
            compare=names['native_gui_event_Convert']+0x22;steps=4
            assert [image.decode(compare+x).text for x in (0,2,4,6)]==['cmp %r4, 0x0','ld.w %r1, %sp','add %r1, 0x4','jreq 212']
        guest=OracleGuest(kernel,out,'factory'if index==0 else'bad-linked',qemu_args=(*REQUIRED_GUEST_QEMU_ARGS,'-cpu','c33l05,exit-on-halt=off'))
        remote=BranchObserver(guest.remote,image,compare,steps);g=_Guest(guest,remote)
        g.void_entries={names[f['name']]for f in spec['functions']if f['return']=='void'}
        try:
            if index==1:assert hashlib.sha256(remote.read(base,len(raw))).hexdigest()==module['sha256']
            initialize(g,names,spec,index)
            assert g.run(names['native_gui_internal_InitQueue'],[QUEUE,4])[0]==1
            remote.write(0x2293718,W(10));remote.write(0x229338c,W(300))
            direct=g.run(names['native_gui_event_Collect'],[0,EVENT]);assert direct[0]==0
            result=g.run(names['native_gui_event_Convert'],[QUEUE,0])
            assert remote.events and remote.events[0]['before_all21_registers'][4]==0
            if index==1:
                cmp_row,load_row,add_row,branch_row=remote.events
                assert cmp_row['after_all21_registers'][4]==0 and branch_row['before_all21_registers'][4]==0
                assert cmp_row['after_all21_registers'][17]==load_row['after_all21_registers'][17]
                assert load_row['after_all21_registers'][17]!=add_row['after_all21_registers'][17]
                assert branch_row['after_all21_registers'][16]==compare+8
            records.append({'implementation':index,'kernel_sha256':hashlib.sha256(Path(kernel).read_bytes()).hexdigest(),
                            'isolated_Collect_return':direct,'Convert_return':result,'queue_write_index':U(remote,QUEUE+28),
                            'events':remote.events})
        finally:remote.cleanup();guest.close()
    assert [r['queue_write_index']for r in records]==[0,1]
    shutil.copyfile(source_tree.sources(F/'src').file('gui_event_queue.c'),out/'gui_event_queue-bad.c')
    shutil.copyfile(F/'profiles/system-c-recovery-9288s.json',out/'profile-bad.json')
    report={'result':'PASS_CAUSAL_BAD_COMPILER_COUNTEREXAMPLE','records':records,'ordinary_threeway_records':0,
            'normal_legal_input':{'flags':0,'tick':10,'repeat_deadline':300,'valid_allocated_queue_capacity':4},
            'PC_or_register_or_frame_written_after_normal_call_setup':False,
            'conclusion':'Collect returns0 in both; bad Convert CMP sets zero, subsequent address ADD changes CCR and JREQ falls through, enqueuing an unwanted timeout message'}
    (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(report['result'])
if __name__=='__main__':run()
