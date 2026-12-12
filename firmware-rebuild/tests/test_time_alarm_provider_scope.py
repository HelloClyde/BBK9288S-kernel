"""Exact endpoint and component-scope guards; no firmware test records."""
from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from time_alarm_provider_scope import ALARM,ORIGINAL,bind_Time_component_Alarm

class TimeAlarmScopeTests(unittest.TestCase):
    def test_exact_component_endpoint_moves_without_mutating_other_handlers(self):
        callback=object();other=object();handlers={ORIGINAL:callback,123:other}
        allowed,rows=bind_Time_component_Alarm({ALARM:0x23c0000},handlers,1)
        self.assertEqual(allowed,{0x23c0000});self.assertIs(handlers[0x23c0000],callback)
        self.assertIs(handlers[123],other);self.assertNotIn(ORIGINAL,handlers)
        self.assertTrue(rows[0]['component_result_fixture'])
        self.assertFalse(rows[0]['real_Alarm_execution_claimed_here'])
    def test_historical_namespace_without_C_Alarm_is_unchanged(self):
        callback=object();handlers={ORIGINAL:callback}
        self.assertEqual(bind_Time_component_Alarm({},handlers,0),(set(),[]))
        self.assertIs(handlers[ORIGINAL],callback)
    def test_wrong_factory_and_stale_C_entry_are_rejected(self):
        for namespace,index in (({ALARM:0x23c0000},0),({ALARM:ORIGINAL},1),({ALARM:0},2)):
            with self.subTest(namespace=namespace,index=index),self.assertRaises(ValueError):
                bind_Time_component_Alarm(namespace,{ORIGINAL:object()},index)
    def test_missing_or_duplicate_fixture_cannot_be_rebound(self):
        for handlers in ({},{ORIGINAL:object(),0x23c0000:object()}):
            with self.assertRaises(ValueError):bind_Time_component_Alarm({ALARM:0x23c0000},handlers,1)
if __name__=='__main__':unittest.main()
