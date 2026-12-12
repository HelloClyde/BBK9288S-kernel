"""Small adversarial reuse manifests; no package, compiler or QEMU run."""
from pathlib import Path
import copy,hashlib,json,stat,subprocess,sys,tempfile,types,unittest,warnings,zipfile
from unittest import mock
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
import oracle_reuse as reuse
from package_stage4 import run_unittests

class OracleReuseTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.base=Path(self.temp.name)
        self.old=self.base/'old';self.new=self.base/'new';self.old.mkdir();self.new.mkdir()
    def put(self,root,name,data):
        p=root/name;p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(data if isinstance(data,bytes)else data.encode());return p
    def jput(self,root,name,value):return self.put(root,name,json.dumps(value))
    def manifest(self,root,files):
        return {n:{'sha256':reuse.sha(root/n),'bytes':(root/n).stat().st_size}for n in files}
    def archive(self,root,files,name):
        path=self.base/name
        with zipfile.ZipFile(path,'w')as z:
            for n in files:z.writestr('source/'+n,(root/n).read_bytes())
        return path
    def test_only_exact_coordinator_unit_fix_and_fixed_helper_doc_paths_allowed(self):
        files={reuse.COORDINATOR:'old',reuse.UNIT:reuse.OLD_ASSERT+'\n',reuse.DOC:'old docs',
            'firmware-rebuild/src/one.c':'int one;','dependencies.lock.json':'fixed'}
        for n,v in files.items():self.put(self.old,n,v);self.put(self.new,n,v)
        self.put(self.new,reuse.COORDINATOR,'new');self.put(self.new,reuse.HELPER,'helper')
        self.put(self.new,reuse.REUSE_UNIT,'ordinary unit');self.put(self.new,reuse.DOC,'neutral docs')
        self.put(self.new,reuse.UNIT,reuse.NEW_ASSERT+'\n')
        old=self.manifest(self.old,files);new=self.manifest(self.new,{*files,reuse.HELPER,reuse.REUSE_UNIT})
        changes=reuse.compare_manifests(old,new,self.old,self.new)
        self.assertEqual({r['path']for r in changes},reuse.ALLOWED)
        self.put(self.new,reuse.UNIT,reuse.NEW_ASSERT+'\n# another unrelated change\n')
        with self.assertRaisesRegex(ValueError,'exceed exact'):reuse.compare_manifests(old,self.manifest(self.new,new),self.old,self.new)
    def test_firmware_headers_profiles_oracles_fixtures_and_dependency_changes_rejected(self):
        names=['firmware-rebuild/src/a.c','firmware-rebuild/src/a.h','firmware-rebuild/profiles/a.json',
            'firmware-rebuild/tools/test_system_c.py','firmware-rebuild/tools/unknown_helper.py',
            'firmware-rebuild/tests/fixtures/a.c','firmware-rebuild/tests/fixtures/a.md',
            'firmware-rebuild/tools/config.py','dependencies.lock.json','firmware-rebuild/other.md','firmware-rebuild/tests/test_other.py']
        for n in names:self.put(self.old,n,'old');self.put(self.new,n,'new')
        for n in names:
            with self.subTest(path=n),self.assertRaisesRegex(ValueError,'changed protected'):
                reuse.compare_manifests(self.manifest(self.old,[n]),self.manifest(self.new,[n]),self.old,self.new)
        with self.assertRaises(ValueError):reuse.compare_manifests(self.manifest(self.old,[names[0]]),{},self.old,self.new)
    def test_each_old_archive_member_must_match_reference_and_no_shadow_tools(self):
        n='firmware-rebuild/tools/test_system_c.py';self.put(self.old,n,'actual oracle')
        archive=self.archive(self.old,[n],'old.zip');manifest=reuse.archive_manifest(archive)
        reuse.verify_source(self.old,manifest)
        self.put(self.old,n,'tampered oracle')
        with self.assertRaisesRegex(ValueError,'differs from source'):reuse.verify_source(self.old,manifest)
        self.put(self.old,n,'actual oracle');self.put(self.old,'firmware-rebuild/tools/shadow.py','unarchived')
        with self.assertRaisesRegex(ValueError,'unarchived protected'):reuse.verify_source(self.old,manifest)
    def test_duplicate_traversal_case_collision_and_symlink_ZIP_members_rejected(self):
        for names in [['source/../escape'],['/source/a'],['source/a','source/a'],['source/A','source/a'],['source\\a'],['source/a:b']]:
            p=self.base/'bad.zip'
            with warnings.catch_warnings():
                warnings.simplefilter('ignore')
                with zipfile.ZipFile(p,'w')as z:
                    for n in names:
                        info=zipfile.ZipInfo(n);info.filename=n # preserve a raw backslash on Windows
                        z.writestr(info,b'x')
            with self.subTest(names=names),self.assertRaises(ValueError):reuse.archive_manifest(p)
        p=self.base/'link.zip'
        with zipfile.ZipFile(p,'w')as z:
            item=zipfile.ZipInfo('source/a');item.external_attr=(stat.S_IFLNK|0o777)<<16;z.writestr(item,b'elsewhere')
        with self.assertRaisesRegex(ValueError,'non-file'):reuse.archive_manifest(p)
    def fixture_identity(self):
        profile={'functions':[{'name':'provider'}]};maps={}
        for root in [self.old,self.new]:
            self.jput(root,'firmware-rebuild/profiles/system-c-recovery-9288s.json',profile)
            for n,v in [('a.c','C source'),('a.h','header'),('native_runtime_table.c','data')]:self.put(root,'firmware-rebuild/src/'+n,v)
            maps={'C_sources_sha256':{'a.c':reuse.sha(root/'firmware-rebuild/src/a.c')},'C_headers_sha256':{'a.h':reuse.sha(root/'firmware-rebuild/src/a.h')},
                'C_data_sources_sha256':{'native_runtime_table.c':reuse.sha(root/'firmware-rebuild/src/native_runtime_table.c')}}
            linked='firmware-rebuild/build/system-linked';self.put(root,linked+'/kernel-system-C.bin',b'kernel')
            kernel=reuse.sha(root/linked/'kernel-system-C.bin');ph=reuse.sha(root/'firmware-rebuild/profiles/system-c-recovery-9288s.json')
            self.jput(root,linked+'/system-C-build-validation.json',{'result':'PASS','output_sha256':kernel,'C_profile_sha256':ph,**maps})
            self.jput(root,linked+'/kernel-system-C.json',{'output_sha256':kernel,'symbols':{'provider':'0x2396000'}})
            for folder,address,payload in [(linked+'/C',0x2396000,b'linked'),('firmware-rebuild/build/system-c-validation/moved',0x2700000,b'moved')]:
                self.put(root,folder+'/C-probe.bin',payload)
                self.jput(root,folder+'/C-probe.json',{'result':'PASS','sha256':reuse.sha(root/folder/'C-probe.bin'),'profile_sha256':ph,
                    'bytes':len(payload),'address':hex(address),'symbols':{'provider':hex(address)},'C_bodies':{},'CPU_labels':{}})
        return {'result':'PASS','cases':reuse.CASES,'C_functions_verified':1,'per_function':{'provider':1},'original_linked_and_moved_C_equal':True,
            'callee_saved_registers_and_SP_preserved':True,'C_kernel_sha256':kernel,'profile_sha256':ph,**maps}
    def test_proof_hashes_kernel_linked_and_new_moved_bytes_and_symbols_are_mandatory(self):
        proof=self.fixture_identity();reuse.build_identity(self.old,self.new,proof)
        for key in ['C_sources_sha256','C_headers_sha256','C_data_sources_sha256','profile_sha256','C_kernel_sha256','cases']:
            bad=copy.deepcopy(proof);bad[key]='different'
            with self.subTest(field=key),self.assertRaises(ValueError):reuse.build_identity(self.old,self.new,bad)
        for relative in ['system-linked/kernel-system-C.bin','system-linked/C/C-probe.bin','system-c-validation/moved/C-probe.bin']:
            p=self.new/'firmware-rebuild/build'/relative;original=p.read_bytes();p.write_bytes(b'X'+original[1:])
            with self.subTest(binary=relative),self.assertRaises(ValueError):reuse.build_identity(self.old,self.new,proof)
            p.write_bytes(original)
        for relative in ['system-linked/kernel-system-C.json','system-linked/C/C-probe.json','system-c-validation/moved/C-probe.json']:
            p=self.new/'firmware-rebuild/build'/relative;raw=p.read_bytes();data=json.loads(raw);data['symbols']['provider']='0x2098000';p.write_text(json.dumps(data))
            with self.subTest(metadata=relative),self.assertRaises(ValueError):reuse.build_identity(self.old,self.new,proof)
            p.write_bytes(raw)
    def test_recorded_actual_and_fresh_tool_pins_must_all_match(self):
        source=self.put(self.base,'original.bin',b'original');pins={'qemu':'q','clang':'c','objcopy':'o','readelf':'r','recipe':'a','decoder_recipe':'d'}
        for root in [self.old,self.new]:
            self.put(root,'dependencies.lock.json','lock')
            for folder in ['baseline','system-linked/native']:self.jput(root,'firmware-rebuild/build/'+folder+'/opcode-validation.json',{'all_65536_encodings_byte_exact':True,'tools':pins})
            self.jput(root,'firmware-rebuild/build/baseline/rebuild-validation.json',{'result':'PASS','byte_identical':True,'input_sha256':reuse.sha(source),'output_sha256':reuse.sha(source)})
        config=types.SimpleNamespace(SOURCE=source)
        with mock.patch.object(reuse,'actual_tools',return_value=pins):reuse.dependency_pins(self.old,self.new,config,True)
        with mock.patch.object(reuse,'actual_tools',return_value={**pins,'qemu':'changed'}),self.assertRaisesRegex(ValueError,'pins changed'):
            reuse.dependency_pins(self.old,self.new,config,True)
        self.jput(self.new,'firmware-rebuild/build/baseline/opcode-validation.json',{'all_65536_encodings_byte_exact':True,'tools':{**pins,'clang':'changed'}})
        with mock.patch.object(reuse,'actual_tools',return_value=pins),self.assertRaisesRegex(ValueError,'fresh opcode pins'):
            reuse.dependency_pins(self.old,self.new,config,True)
    def test_unittest_output_is_saved_before_failure_is_raised(self):
        log=self.base/'fresh-source-unittest.log';result=subprocess.CompletedProcess(['unit'],1,stdout=b'FAILED (failures=1)\n')
        with mock.patch('package_stage4.subprocess.run',return_value=result),self.assertRaises(subprocess.CalledProcessError):run_unittests(self.new,{},log)
        self.assertEqual(log.read_bytes(),result.stdout)

if __name__=='__main__':unittest.main()
