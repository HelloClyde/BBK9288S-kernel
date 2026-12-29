"""Exact backend routing and explicit component dependency contracts."""
from pathlib import Path
import copy,sys,tempfile,types,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from rtc_provider_scope import GET,SET,WORDS,C_RTC_provider_targets,bind_Time_component_RTC
from fs_stream_oracle_common import actual_RTC_bridges
class ProviderScopeTests(unittest.TestCase):
    def maps(self):
        return [{GET:g,SET:s,WORDS:w,'native_rtc_read_calendar':w}for g,s,w in ((0x2004f34,0x2004ec0,0x2004f34),(0x23b0000,0x23b0100,0x23c0000),(0x23d0000,0x23d0100,0x23e0000))]
    def test_real_C_RTC_branch_never_reads_or_rewrites_old_RTC_instructions(self):
        def forbidden(*args):raise AssertionError('dormant original code was touched')
        guests=[types.SimpleNamespace(remote=types.SimpleNamespace(read=forbidden,write=forbidden))for _ in range(3)]
        with tempfile.TemporaryDirectory()as out:
            with actual_RTC_bridges(guests,self.maps(),out)as rows:
                self.assertEqual(len(rows),2);self.assertTrue(all(r['native_instruction_patches']==0 for r in rows))
    def test_direct_calendar_adapter_and_malformed_projections(self):
        direct=self.maps()
        for row in direct:del row['native_rtc_read_calendar']
        self.assertEqual(C_RTC_provider_targets(direct),C_RTC_provider_targets(self.maps()))
        for kind in ('missing','collapsed','partial','original'):
            rows=copy.deepcopy(direct)
            if kind=='missing':del rows[1][WORDS]
            elif kind=='collapsed':rows[2][WORDS]=rows[2][GET]
            elif kind=='partial':rows[1]['native_rtc_read_calendar']=rows[1][WORDS]
            else:rows[0][WORDS]+=2
            with self.assertRaises(ValueError):C_RTC_provider_targets(rows)
    def test_partial_or_wrong_source_contract_is_rejected(self):
        for kind in ('missing','collapsed','stale'):
            rows=self.maps()
            if kind=='missing':rows[2].pop(GET)
            elif kind=='collapsed':rows[1][WORDS]=rows[1]['native_rtc_read_calendar']=rows[1][GET]
            else:rows[1]['native_rtc_read_calendar']=0x2004f34
            with self.assertRaises(ValueError):C_RTC_provider_targets(rows)
    def test_stock_namespace_keeps_existing_bridge_mode(self):self.assertIsNone(C_RTC_provider_targets([{}, {}, {}]))
    def test_Time_component_fixtures_rebind_only_two_explicit_dependencies(self):
        a,b,other=object(),object(),object();handlers={0x2004f34:a,0x2004ec0:b,0x2027574:other}
        mapping={GET:0x23b0000,SET:0x23b0100}
        allowed,receipt=bind_Time_component_RTC(mapping,handlers,1)
        self.assertEqual(allowed,set(mapping.values()));self.assertIs(handlers[mapping[GET]],a);self.assertIs(handlers[mapping[SET]],b)
        self.assertIs(handlers[0x2027574],other);self.assertEqual(len(handlers),3)
        self.assertTrue(all(r['component_result_fixture']and not r['real_RTC_execution_claimed_here']for r in receipt))
    def test_Time_partial_or_stale_C_endpoint_rejected(self):
        for mapping in ({GET:0x23b0000},{GET:0x2004f34,SET:0x2004ec0}):
            with self.assertRaises(ValueError):bind_Time_component_RTC(mapping,{0x2004f34:object(),0x2004ec0:object()},1)
if __name__=='__main__':unittest.main()
