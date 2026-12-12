"""Factory event-tag prior-stack observations and actual public GetMessage."""
from pathlib import Path
import hashlib,json,struct
from test_c_recovery import config,STOP,STACK
from test_system_c import OracleGuest
from oracle_provider_aliases import original_provider_symbols,expand_provider_aliases
from gui_combo_edit_scope import _Guest,_Remote
from gui_event_cases import initialize,prepare_flag,EVENT,QUEUE,MESSAGE,INPUT,OUTPUT,U,W

F=Path(__file__).resolve().parents[1]

class CollectObserver(_Remote):
    def __init__(self,remote):
        super().__init__(remote,{STOP});self.events=[]
        assert self.command('Z0,2036c6c,2')=='OK'
    def command(self,command):
        if command!='c':return super().command(command)
        while True:
            reply=super().command('c');assert reply.startswith(('T05','S05'))
            regs=self.regs()
            if regs[16]!=0x2036c6c:return reply
            output=regs[7]
            self.events.append({'PC':hex(regs[16]),'flags':regs[6],
                                'output':hex(output),'all7_input_words':[hex(x)for x in struct.unpack('<7I',self.read(output,28))],
                                'all21_registers':regs})
            assert super().command('z0,2036c6c,2')=='OK'
            assert super().command('s').startswith(('T05','S05'))
            assert super().command('Z0,2036c6c,2')=='OK'

def run(time_word=False):
    out=F/('build/event-factory-time-word-probe'if time_word else'build/event-factory-tail-probe');out.mkdir(parents=True,exist_ok=True)
    spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text('utf-8'))
    names=expand_provider_aliases(spec,original_provider_symbols(spec))
    guest=OracleGuest(config.SOURCE,out,'factory-event-tail')
    remote=CollectObserver(guest.remote);g=_Guest(guest,remote)
    g.void_entries={names[f['name']]for f in spec['functions']if f['return']=='void'}
    records=[]
    try:
        for scene in ('keyboard-down','keyboard-up','mouse-down','mouse-move','timer','alarm','system8','system16'):
            for poison in (0,0x13579bdf,0x2468ace0):
                initialize(g,names,spec,0)
                assert g.run(names['native_gui_internal_InitQueue'],[0x2293138,16])[0]==1
                # A valid, allocated main-window prefix is the explicit active
                # gate input. This probe does not claim its ctor/dispatch chain.
                window=g.run(names['native_runtime_calloc'],[256,1])[0]
                assert window not in (0,0xffffffff)
                remote.write(window,struct.pack('<HH',1,0x11));remote.write(window+220,W(0x2293138))
                remote.write(0x22931dc,W(window))
                if scene.startswith('keyboard'):
                    down=scene.endswith('down')
                    remote.write(0x226816c+1,bytes([1 if down else 0]))
                    remote.write(0x2293374+1,bytes([0 if down else 1]));flags=2
                elif scene.startswith('mouse'):
                    g.run(names['native_gui_ial_UpdateMouse'],[])
                    remote.write(0x23806a4,W(4 if scene=='mouse-move'else 0));flags=1
                else:flags={'timer':0,'alarm':4,'system8':8,'system16':16}[scene]
                # Normal initial-call inputs only. Nothing changes the active
                # event frame after execution starts or the observer stops it.
                remote.write(STACK-48,W(0 if time_word else poison));remote.write(STACK-68,W(poison if time_word else 0))
                before=len(remote.events)
                result=g.run(names['native_gui_event_Convert'],[0x2293138,flags])
                assert len(remote.events)==before+1
                seen=remote.events[-1]
                assert seen['output']==hex(STACK-72)
                assert int(seen['all7_input_words'][1 if time_word else 6],0)==poison
                cached=remote.read(0x23806ac,28)
                assert U(remote,0x2293138+28)==1
                value,_=g.run(names['native_gui_GetMessage'],[OUTPUT,0]);assert value==1
                message=list(struct.unpack('<7I',remote.read(OUTPUT,28)))
                if scene.startswith('keyboard'):assert struct.unpack_from('<I',cached,4 if time_word else 24)[0]==poison
                if time_word and scene=='mouse-down':assert struct.unpack_from('<I',cached,4)[0]==poison
                if scene=='mouse-move':assert message[2]==(0 if time_word else poison)
                if scene=='mouse-down':assert message[2]==0x1000
                records.append({'scene':scene,'prior_caller_stack_input':{'event_word_offset':4 if time_word else 24,'value':hex(poison)},'entry_observer':seen,
                                'cached_all7_words':[hex(x)for x in struct.unpack('<7I',cached)],
                                'public_GetMessage_return':value,'public_all7_words':[hex(x)for x in message],
                                'normal_call_result':result})
        for scene in ('keyboard-down','keyboard-up'):
            group=[r for r in records if r['scene']==scene]
            assert len({tuple(r['public_all7_words'])for r in group})==1
        report={'result':'PASS_FACTORY_TAGGED_EVENT_STACK_OBSERVATIONS','ordinary_threeway_records':0,
                'factory_observations':len(records),'records':records,'source_sha256':hashlib.sha256(config.SOURCE.read_bytes()).hexdigest(),
                'observer_changes_PC_registers_or_active_frame':False,'prior_caller_stack_only_before_normal_call':True,
                'poisoned_event_word_offset':4 if time_word else 24,
                'keyboard_conclusion':'unwritten event+4/+24 copies to private cache but is absent from all7 public keyboard-message words',
                'mouse_move_conclusion':'same-button movement leaves event+24 unwritten and exposes full32 prior-stack value as public message.wParam',
                'not_an_ordinary_C_equivalence_case':True}
        (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        print(report['result'],len(records))
    finally:remote.cleanup();guest.close()

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--time-word',action='store_true')
    run(parser.parse_args().time_word)
