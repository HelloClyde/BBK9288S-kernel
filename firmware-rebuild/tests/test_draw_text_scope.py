"""Admission checks for the Draw13 actual C closure, never fixture substitution."""
from pathlib import Path
from types import SimpleNamespace
import copy,json,sys,unittest
FW=Path(__file__).resolve().parents[1];sys.path.insert(0,str(FW/'tools'))
from test_c_recovery import STOP
from draw_text_scope import validate,REQUIRED_C_PROVIDERS
from draw_text_cases import NEW_DRAW_FUNCTIONS
from oracle_provider_aliases import original_provider_symbols,selected_C_provider_symbols,expand_provider_aliases

class DrawScopeGuards(unittest.TestCase):
    def setUp(self):
        self.spec=json.loads((FW/'profiles/system-c-recovery-9288s.json').read_text())
        self.modules=[None,json.loads((FW/'build/system-linked/C/C-probe.json').read_text()),json.loads((FW/'build/system-moved/C/C-probe.json').read_text())]
        raw=[original_provider_symbols(self.spec)]+[selected_C_provider_symbols(self.spec,{**m['symbols'],**m.get('C_support',{}),**m.get('CPU_labels',{})})for m in self.modules[1:]]
        self.lookup=[expand_provider_aliases(self.spec,r)for r in raw]
        self.guests=[SimpleNamespace(draw_text_inputs={'profile':self.spec,'module':m,'breakpoints':{STOP,STOP+64}})for m in self.modules]
    def test_actual_two_modules_and_original_are_admitted(self):
        self.assertEqual(len(validate(self.guests,self.lookup)),3)
        self.assertEqual(len(set(NEW_DRAW_FUNCTIONS)),13)
    def test_each_new_provider_cannot_be_factory_body_in_C_namespace(self):
        for i in (1,2):
            for name in NEW_DRAW_FUNCTIONS:
                with self.subTest(implementation=i,name=name):
                    look=copy.deepcopy(self.lookup);look[i][name]=look[0][name]
                    with self.assertRaises(ValueError):validate(self.guests,look)
    def test_each_new_provider_is_required_in_selected_profile(self):
        for name in NEW_DRAW_FUNCTIONS:
            with self.subTest(name=name):
                p=copy.deepcopy(self.spec);p['functions']=[f for f in p['functions']if f['name']!=name]
                old=self.guests[1].draw_text_inputs['profile'];self.guests[1].draw_text_inputs['profile']=p
                try:
                    with self.assertRaises(ValueError):validate(self.guests,self.lookup)
                finally:self.guests[1].draw_text_inputs['profile']=old
    def test_C_symbol_requires_actual_module_identity(self):
        for i in (1,2):
            for name in NEW_DRAW_FUNCTIONS:
                with self.subTest(implementation=i,name=name):
                    look=copy.deepcopy(self.lookup);look[i][name]+=2
                    with self.assertRaises(ValueError):validate(self.guests,look)
    def test_missing_or_extra_caller_context_is_rejected(self):
        for key in ('profile','module','breakpoints'):
            with self.subTest(key=key):
                d=self.guests[1].draw_text_inputs;old=d.pop(key)
                try:
                    with self.assertRaises(ValueError):validate(self.guests,self.lookup)
                finally:d[key]=old
        self.guests[1].draw_text_inputs['foreign']='not owned'
        with self.assertRaises(ValueError):validate(self.guests,self.lookup)
    def test_STOP_must_be_owned_for_every_implementation(self):
        for guest in self.guests:
            old=guest.draw_text_inputs['breakpoints'];guest.draw_text_inputs['breakpoints']={STOP+64}
            try:
                with self.assertRaises(ValueError):validate(self.guests,self.lookup)
            finally:guest.draw_text_inputs['breakpoints']=old
    def test_incomplete_font_field_inventory_is_rejected(self):
        p=copy.deepcopy(self.spec);p['ROM_font_operation_slots'].pop()
        self.guests[2].draw_text_inputs['profile']=p
        with self.assertRaises(ValueError):validate(self.guests,self.lookup)
    def test_module_extent_cannot_cover_saved_caller_RAM(self):
        m=copy.deepcopy(self.modules[2]);start=int(m['address'],16);m['bytes']=0x2700002-start
        self.guests[2].draw_text_inputs['module']=m
        with self.assertRaises(ValueError):validate(self.guests,self.lookup)
    def test_three_way_comparison_cannot_be_replaced_with_two_guests(self):
        with self.assertRaises(ValueError):validate(self.guests[:2],self.lookup[:2])

if __name__=='__main__':unittest.main()
