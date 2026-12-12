"""Host-only strict provider/metadata/lease guards for portable FileDialog25."""
import collections
from pathlib import Path
import sys,unittest
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import test_runtime_file_dialog as F


def maps():
    return [{n:0x2100000+i*0x100000+k*8 for k,n in enumerate(F.REQUIRED_C_PROVIDERS)}for i in range(3)]


class Remote:
    def __init__(self):self.active=collections.Counter({0x27ff040:1,0x2001110:2})
    def command(self,packet):
        kind,at,width=packet.split(',');at=int(at,16);assert width=='2'
        if kind=='Z0':self.active[at]+=1
        elif kind=='z0':
            assert self.active[at]>0;self.active[at]-=1
            if not self.active[at]:del self.active[at]
        else:raise AssertionError(packet)
        return 'OK'


class Contracts(unittest.TestCase):
    def test_fixed_subject_and_void_metadata(self):
        self.assertEqual(len(F.FAMILY_FUNCTIONS),25)
        self.assertEqual(set(F.REQUIRED_SUBJECT_COVERAGE),set(F.FAMILY_FUNCTIONS))
        self.assertEqual(set(F.VOID_CONTRACTS),{'native_gui_FDlg_MemFree','native_gui_FileDlgInit'})
        self.assertEqual(sum(v['cases']for v in F.EXPECTED_COUNTS.values()),269)
        self.assertEqual(sum(v['function_calls']for v in F.EXPECTED_COUNTS.values()),310)
    def test_valid_three_provider_maps(self):F.validate_inputs([object()]*3,maps())
    def test_missing_provider_is_rejected(self):
        for name in F.REQUIRED_C_PROVIDERS:
            lookup=maps();del lookup[2][name]
            with self.assertRaisesRegex(ValueError,'missing actual'):F.validate_inputs([object()]*3,lookup)
    def test_factory_alias_is_rejected(self):
        for name in F.FAMILY_FUNCTIONS:
            lookup=maps();lookup[1][name]=lookup[0][name]
            with self.assertRaisesRegex(ValueError,'factory alias'):F.validate_inputs([object()]*3,lookup)
    def test_recovered_backend_cannot_be_stubbed(self):
        lookup=maps();lookup[1]['new_typed_provider']=0x2029fa4
        with self.assertRaisesRegex(ValueError,'external fixture now replaces'):F.validate_inputs([object()]*3,lookup)
    def check_lease(self,fail):
        guests=[SimpleNamespace(remote=Remote(),void_entries={1234},metadata=object())for _ in range(3)]
        before=[(g.void_entries,set(g.void_entries),dict(g.remote.active),g.metadata)for g in guests]
        try:
            with F.path_subject_lease(guests,maps()):
                for g,row in zip(guests,maps()):self.assertTrue({row[n]for n in F.VOID_CONTRACTS}<=g.void_entries)
                if fail:raise RuntimeError('subject failure')
        except RuntimeError as error:
            self.assertTrue(fail);self.assertEqual(str(error),'subject failure')
        for g,(identity,contents,breakpoints,metadata)in zip(guests,before):
            self.assertIs(g.void_entries,identity);self.assertEqual(g.void_entries,contents)
            self.assertEqual(dict(g.remote.active),breakpoints);self.assertIs(g.metadata,metadata)
    def test_lease_restores_exact_caller_state(self):self.check_lease(False)
    def test_lease_restores_on_subject_exception(self):self.check_lease(True)
    def test_portable_sources_have_no_private_import_layout(self):
        folder=Path(F.__file__).parent
        for name in('test_runtime_file_dialog.py','file_dialog_scenarios.py','file_dialog_oracle.py','file_dialog_extra_scenarios.py'):
            source=(folder/name).read_text()
            for forbidden in('workspace.json','AppData','next-file-dialog','sys.path','OracleGuest(','subprocess.'):
                self.assertNotIn(forbidden,source,(name,forbidden))


if __name__=='__main__':unittest.main()
