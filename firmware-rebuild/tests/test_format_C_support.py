"""Exact ordinary helper roles, factory identities, real AST and machine gates."""
from pathlib import Path
import copy,json,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
from legacy_sources import flat_sources
from typed_C_support import FORMAT,FORMAT_CORE,ordinary_C_support,ordinary_C_support_targets,validate_ordinary_C_support_C_types
from oracle_provider_aliases import original_provider_symbols,expand_provider_aliases,selected_C_provider_symbols
from c_type_introspection import parse_one,compiler_va_intrinsic

class FormatSupportTests(unittest.TestCase):
 def setUp(self):
  self.spec=json.loads((ROOT/'firmware-rebuild/profiles/system-c-recovery-9288s.json').read_text())
 def test_exact_role_does_not_add_original_entry(self):
  before=copy.deepcopy(self.spec['functions'])
  rows=ordinary_C_support(self.spec);self.assertEqual(rows[FORMAT['name']],FORMAT)
  self.assertNotIn(FORMAT['name'],{f['name']for f in self.spec['functions']})
  self.assertEqual(self.spec['functions'],before,'support-role validation must not add or mutate original entries')
  self.assertEqual(set(rows),{'native_time_settings_API','native_rtc_read_calendar_words','native_format_sprintf_words','native_usb_BlockReadCAdapter','native_usb_BlockWriteCAdapter'})
 def test_only_named_variadic_role_can_target_shared_core(self):
  targets=ordinary_C_support_targets(self.spec)
  self.assertEqual(targets[FORMAT['name']],{FORMAT_CORE})
  self.assertEqual(targets['native_time_settings_API'],{'native_time_settings'})
  self.assertEqual(targets['native_rtc_read_calendar_words'],{'native_rtc_GetCurrDateTime'})
  self.assertEqual(targets['native_usb_BlockReadCAdapter'],{'native_fs_block_read'})
  self.assertEqual(targets['native_usb_BlockWriteCAdapter'],{'native_fs_block_write'})
 def test_wrong_role_schema_or_duplicate_is_rejected(self):
  for mutate in [lambda r:r.update(role='slot_specific_API_adapter'),lambda r:r.update(owner=FORMAT_CORE),lambda r:r.update(source='runtime_format_float.c'),lambda r:r.update(allow_any_target=True)]:
   p=copy.deepcopy(self.spec);mutate(next(r for r in p['C_support']if r['name']==FORMAT['name']))
   with self.assertRaises(ValueError):ordinary_C_support(p)
  p=copy.deepcopy(self.spec);p['C_support'].append(dict(FORMAT))
  with self.assertRaises(ValueError):ordinary_C_support(p)
 def test_helper_cannot_be_original_import_or_binding(self):
  for namespace in ['imports','bindings']:
   p=copy.deepcopy(self.spec);p[namespace][FORMAT['name']]='0x20962b4'
   with self.assertRaises(ValueError):ordinary_C_support(p)
  p=copy.deepcopy(self.spec);p['functions'].append({'name':FORMAT['name'],'source':'runtime_format.c','start':'0x20962b4','end':'0x20962e6'})
  with self.assertRaises(ValueError):ordinary_C_support(p)
 def test_wrong_primary_or_core_address_source_is_rejected(self):
  for name in [FORMAT['owner'],FORMAT_CORE]:
   for field,value in [('start','0x20962b6'),('source','runtime_format_float.c')]:
    p=copy.deepcopy(self.spec);next(f for f in p['functions']if f['name']==name)[field]=value
    with self.assertRaises(ValueError):ordinary_C_support(p)
 def test_factory_projection_is_primary_not_shared_core(self):
  rows=original_provider_symbols(self.spec)
  self.assertEqual(rows[FORMAT['name']],0x20962b4);self.assertNotEqual(rows[FORMAT['name']],rows[FORMAT_CORE])
  aliases=expand_provider_aliases(self.spec,rows)
  for name in ('settings_backend_sprintf','time_backend_format','resource_backend_format'):self.assertNotIn(name,aliases)
  self.assertEqual(aliases[FORMAT['owner']],0x20962b4)
  self.assertEqual(aliases[FORMAT['name']],0x20962b4)
 def test_actual_C_helpers_and_aliases_keep_distinct_addresses(self):
  rows=original_provider_symbols(self.spec);rows[FORMAT['name']]=0x23ee000;rows[FORMAT['owner']]=0x23bd000;rows[FORMAT_CORE]=0x23bd100
  result=expand_provider_aliases(self.spec,rows)
  for name in ('settings_backend_sprintf','time_backend_format','resource_backend_format'):self.assertNotIn(name,result)
  self.assertEqual(result[FORMAT['name']],0x23ee000)
  self.assertEqual(result[FORMAT['owner']],0x23bd000)
  self.assertEqual(result[FORMAT_CORE],0x23bd100)
 def actual_types(self,helper='unsigned a,unsigned b,...',primary='char *a,const char *b,...',core='unsigned m,void *d,const char *f,const unsigned *p',body=None,attribute=''):
  source='int native_format_core('+core+'){return 0;}\n'
  source+='int native_runtime_sprintf('+primary+'){return native_format_core(0,0,0,0);}\n'
  source+=attribute+' int native_format_sprintf_words('+helper+'){'+(body or'return native_format_core(0,0,0,0);')+'}\n'
  with tempfile.TemporaryDirectory(prefix='C1035-actual-helper-types-')as folder:
   p=Path(folder);file=p/'runtime_format.c';file.write_text(source);cache=p/'ast';cache.mkdir()
   row=parse_one(file,cache,False);defs={d['name']:d for d in row['declarations']if d['definition']}
   usb=parse_one(flat_sources(ROOT/'firmware-rebuild/src')/'fs_block_dispatch.c',cache,False)
   defs.update({d['name']:d for d in usb['declarations']if d['definition']})
   return validate_ordinary_C_support_C_types(self.spec,defs,[row,usb])
 def test_actual_compiler_accepts_distinct_expected_types(self):
  result=self.actual_types()
  self.assertEqual(len(result),7)
  self.assertEqual({r['name']for r in result},{FORMAT['name'],FORMAT['owner'],FORMAT_CORE,
     'native_usb_BlockReadCAdapter','native_fs_block_read','native_usb_BlockWriteCAdapter','native_fs_block_write'})
 def test_actual_compiler_rejects_equal_width_wrong_types(self):
  for kw in [{'helper':'char *a,const char *b,...'},{'helper':'unsigned a,...'},{'primary':'unsigned a,unsigned b,...'},{'core':'unsigned m,unsigned d,const char *f,const unsigned *p'}]:
   with self.assertRaises(ValueError):self.actual_types(**kw)
 def test_actual_AST_rejects_asm_or_wrong_C_implementation_target(self):
  for kw in [{'body':'__asm__ volatile("nop");return native_format_core(0,0,0,0);'},{'body':'return native_runtime_sprintf(0,0);'}]:
   with self.assertRaises(ValueError):self.actual_types(**kw)
 def test_only_exact_implicit_builtin_va_declarations_are_internal(self):
  row={'kind':'FunctionDecl','name':'__builtin_va_start','isImplicit':True,'inner':[{'kind':'BuiltinAttr'}]}
  self.assertTrue(compiler_va_intrinsic(row))
  for update in [{'name':'__builtin_other'},{'name':'native_runtime_sprintf'},{'isImplicit':False},{'inner':[]}]:
   self.assertFalse(compiler_va_intrinsic(dict(row,**update)))
 def test_actual_stdarg_intrinsics_do_not_erase_public_C_contracts(self):
  with tempfile.TemporaryDirectory(prefix='C1035-real-stdarg-type-')as folder:
   p=Path(folder);source=p/'real.c';source.write_text('#include <stdarg.h>\nint __builtin_user_va_start(unsigned x){return x;}\nint real(char *d,const char *f,...){va_list a;va_start(a,f);int n=va_arg(a,int);va_end(a);return n;}\n');cache=p/'ast';cache.mkdir()
   parsed=parse_one(source,cache,False)
   ordinary=next(d for d in parsed['declarations']if d['name']=='real')
   self.assertEqual(ordinary['signature']['parameters'],['char *','const char *']);self.assertTrue(ordinary['signature']['variadic'])
   self.assertEqual({r['name']for r in parsed['compiler_implicit_intrinsics']},{'__builtin_va_start','__builtin_va_end'})
   self.assertTrue(any(r['callee']=='__builtin_va_start'for r in parsed['function_references']))
   user=next(d for d in parsed['declarations']if d['name']=='__builtin_user_va_start')
   self.assertEqual(user['signature']['parameters'],['unsigned int']);self.assertTrue(user['definition'])

if __name__=='__main__':unittest.main()
