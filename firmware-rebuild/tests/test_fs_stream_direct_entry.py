"""Direct entry observation cannot substitute callbacks or dependency counts."""
from pathlib import Path
import struct,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from test_c_recovery import STACK
from fs_stream_creation_entries_oracle import DirectEntryTraceRemote,DIRECT_SUBJECTS
import test_runtime_fs_streams as frontdoor

class Remote:
    def __init__(self,pc):self.pc=pc;self.stepped=False;self.commands=[]
    def command(self,text):
        self.commands.append(text)
        if text=='s':self.stepped=True
        return 'T05'if text in ['c','s']else'OK'
    def regs(self):
        v=[0]*21;v[6:10]=[1,2,3,4];v[16]=self.pc+(2 if self.stepped else 0)
        v[18]=STACK-(16 if self.stepped else 0);return v
    def read(self,a,n):
        return struct.pack('<I',0x2762800)if(a,n)==(STACK+4,4)else bytes.fromhex('0302')
    def setregs(self,v):raise AssertionError('entry observer must not inject registers/PC')

class StreamDirectEntryTests(unittest.TestCase):
    def test_frontdoor_requires_all_actual_subjects_and_keeps_old_counts(self):
        self.assertEqual(frontdoor.REQUIRED_SUBJECT_COVERAGE,frontdoor.FAMILY_FUNCTIONS)
        self.assertTrue(set(DIRECT_SUBJECTS)<=set(frontdoor.REQUIRED_SUBJECT_COVERAGE))
        self.assertEqual(sum(frontdoor.EXPECTED_COUNTS[k]['cases']for k in ['exercise','exercise_read','exercise_fat','exercise_errors']),1057)
        self.assertEqual(frontdoor.EXPECTED_COUNTS['exercise_creation_entries'],{'cases':92,'function_calls':92})

    def test_only_explicit_direct_subject_armed_and_fifth_arg_comes_from_stack(self):
        remote=Remote(0x23ad562);tap=DirectEntryTraceRemote(remote)
        self.assertEqual(tap.command('c'),'T05');self.assertEqual(tap.trace,[])
        tap.observe_subject(0x23ad562,'native_fs_write_lfn_entries');tap.command('c');tap.close()
        self.assertEqual(tap.trace[0]['actual_arguments'],['0x1','0x2','0x3','0x4','0x2762800'])
        self.assertEqual(tap.trace[0]['actual_fifth_argument_from_caller_stack'],'0x2762800')
        self.assertEqual(remote.commands,['c','Z0,23ad562,2','c','z0,23ad562,2','s','c'])
        tap.observe_subject(0x23ad562,'native_fs_write_lfn_entries')
        self.assertEqual(len(remote.commands),6,'already observed subject should not add another breakpoint')

    def test_old_entry_negative_stop_is_not_consumed_and_pending_BP_unwinds(self):
        remote=Remote(0x207aed0);tap=DirectEntryTraceRemote(remote)
        tap.observe_subject(0x23ad562,'native_fs_write_lfn_entries')
        self.assertEqual(tap.command('c'),'T05');self.assertEqual(tap.trace,[])
        self.assertNotIn('s',remote.commands);tap.close();self.assertEqual(tap.active,{})
        self.assertEqual(remote.commands,['Z0,23ad562,2','c','z0,23ad562,2'])


if __name__=='__main__':unittest.main()
