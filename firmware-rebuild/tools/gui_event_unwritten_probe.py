"""Factory-only public consequences of untouched event.action/message.id."""
from pathlib import Path
import hashlib,json,struct
from test_c_recovery import config,STACK
from test_system_c import OracleGuest
from oracle_provider_aliases import original_provider_symbols,expand_provider_aliases
from gui_combo_edit_scope import _Guest
from gui_event_tail_probe import CollectObserver
from gui_event_cases import initialize,OUTPUT,U,W
F=Path(__file__).resolve().parents[1]

def run():
 out=F/'build/event-factory-unwritten-action-message-probe';out.mkdir(exist_ok=False)
 spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text(encoding='utf8'))
 n=expand_provider_aliases(spec,original_provider_symbols(spec));guest=OracleGuest(config.SOURCE,out,'factory-unwritten')
 remote=CollectObserver(guest.remote);g=_Guest(guest,remote)
 g.void_entries={n[f['name']]for f in spec['functions']if f['return']=='void'};rows=[]
 try:
  for changed in(False,True):
   for action in(0,1,2):
    initialize(g,n,spec,0)
    assert g.run(n['native_gui_internal_InitQueue'],[0x2293138,16])[0]==1
    window=g.run(n['native_runtime_calloc'],[256,1])[0]
    remote.write(0x22931dc,W(window))
    remote.write(0x226816d,bytes([int(changed)]));remote.write(0x2293375,b'\0')
    # Only prior caller-stack contents, before the normal call. The exact
    # positions are independently confirmed by the entry observer below.
    remote.write(STACK-60,W(action));remote.write(STACK-40,W(0x777))
    before=len(remote.events);g.run(n['native_gui_event_Convert'],[0x2293138,2])
    assert len(remote.events)==before+1;seen=remote.events[-1]
    assert seen['output']==hex(STACK-72)and int(seen['all7_input_words'][3],0)==action
    assert U(remote,0x2293138+28)==1
    result=g.run(n['native_gui_GetMessage'],[OUTPUT,0]);assert result[0]==1 and result[1]==[]
    message=list(struct.unpack('<7I',remote.read(OUTPUT,28)))
    expected=0x10 if changed or action==1 else 0x12 if action==2 else 0x777
    assert message[1]==expected,(changed,action,message)
    rows.append({'keyboard_transition':changed,'prior_event_action_word':action,'prior_message_id_word':0x777,
      'entry_observer':seen,'cached_all7_words':list(struct.unpack('<7I',remote.read(0x23806ac,28))),
      'public_GetMessage_result':result,'public_all7_words':message,'all21_registers_after_consumer':remote.regs()})
  report={'result':'PASS_FACTORY_UNWRITTEN_ACTION_MESSAGE_PUBLIC_OBSERVATIONS','factory_observations':len(rows),
   'ordinary_threeway_records':0,'records':rows,'source_sha256':hashlib.sha256(config.SOURCE.read_bytes()).hexdigest(),
   'active_frame_PC_or_registers_written_by_observer':False,
   'normal_changed_key_overwrites_action_and_message_id':True,
   'unchanged_key_flag_exposes_prior_action_and_message_id_to_public_message':True,
   'C_deterministic_initialization_is_an_observable_correction_not_padding':True}
  (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(report['result'],len(rows))
 finally:remote.cleanup();guest.close()

if __name__=='__main__':run()
