"""Actual InitGUI producer -> SDK idle callback -> public GetMessage -> teardown."""
from pathlib import Path
import gzip,hashlib,json,struct
from gui_combo_edit_scope import _Remote
from gui_event_cases import initialize,prepare_flag,snapshot,OUTPUT,U,W

class EntryObserver(_Remote):
    def __init__(self,remote,entries):
        super().__init__(remote,set());self.entries=entries;self.events=[]
        for address in entries:assert self.command(f'Z0,{address:x},2')=='OK'
    def command(self,command):
        if command!='c':return super().command(command)
        while True:
            reply=super().command('c');assert reply.startswith(('T05','S05'))
            registers=self.regs();pc=registers[16]
            if pc not in self.entries:return reply
            self.events.append({'provider':self.entries[pc],'PC':hex(pc),'all21_registers':registers})
            assert super().command(f'z0,{pc:x},2')=='OK'
            assert super().command('s').startswith(('T05','S05'))
            assert super().command(f'Z0,{pc:x},2')=='OK'

def exercise(guests,lookup,out,spec):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);values=[];traces=[]
    for i,g in enumerate(guests):
        n=lookup[i];initialize(g,n,spec,i,driver=False)
        assert g.run(n['native_gui_InitGUI'],[])[0]==0
        assert U(g.remote,0x2293144)==n['native_gui_lifecycle_AcquireEvents']
        # Explicit application metadata writes, as in GUI58's ordinary
        # teardown domain. Original default unwritten class+28 is retained.
        (out/('factory-class-tail-startup-'+str(i)+'.json')).write_text(json.dumps(snapshot(g,n,spec),indent=2)+'\n')
        count=0
        for bucket in range(26):
            node=U(g.remote,0x2292520+4*bucket)
            while node:
                g.remote.write(OUTPUT,W(node,16,0,0,0,0xa1100000+count))
                assert g.run(n['native_gui_SetWindowClassInfo'],[OUTPUT])[0]==1
                count+=1;node=U(g.remote,node+36)
        assert count==12
        snapshot(g,n,spec) # exact live class callback producer identities
        prepare_flag(g,n,spec,0x100)
        names=['native_gui_lifecycle_AcquireEvents','native_gui_ial_WaitEvent',
               'native_gui_event_PollTimer','native_gui_event_Convert','native_gui_event_Collect']
        original_remote=g.remote;observer=EntryObserver(original_remote,{n[name]:name for name in names})
        try:
            g.remote=observer
            result=g.run(n['native_gui_GetMessage'],[OUTPUT,0])
        finally:
            g.remote=original_remote;observer.cleanup()
        message=list(struct.unpack('<7I',g.remote.read(OUTPUT,28)))
        (out/('consumer-return-'+str(i)+'.json')).write_text(json.dumps({
            'result':result,'public_all7_words':message,'events':observer.events,
            'all21_registers':g.remote.regs(),'queue':g.remote.read(0x2293138,164).hex(),
            'tick':U(g.remote,0x2293718),'repeat_deadline':U(g.remote,0x229338c)},indent=2)+'\n')
        assert result[0]==1 and result[1]==[] and message[1]==0x144
        sequence=[e['provider']for e in observer.events]
        assert sequence==names,sequence
        assert U(g.remote,0x2293718)==10
        g.run(n['native_gui_TerminateGUI'],[])
        values.append({'result':result,'public_message_all7_words':message,'actual_callback_sequence':sequence,'memory':snapshot(g,n,spec)})
        traces.append({'implementation':i,'events':observer.events,'callback_field':hex(n['native_gui_lifecycle_AcquireEvents'])})
    (out/'actual-callback-instruction-observations.json').write_text(json.dumps(traces,indent=2)+'\n')
    if values[1:]!=[values[0],values[0]]:
        (out/'first-difference.json').write_text(json.dumps(values,indent=2)+'\n')
        raise AssertionError('actual InitGUI -> GetMessage callback consumer differs')
    row={'function':'native_gui_GetMessage','label':'actual-SDK-idle-producer-timer-consumer-and-full-teardown',
         'values':values[0],'digest':hashlib.sha256(json.dumps(values[0],sort_keys=True).encode()).hexdigest()}
    return {'result':'PASS','cases':[row],'case_count':1,'function_calls':1,'per_function':{'native_gui_GetMessage':1},
            'read_only_actual_callback_entry_observations':15,'PC_register_or_frame_written_after_normal_call_setup':False}
