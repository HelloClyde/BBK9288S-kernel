"""Fault-inject cleanup, including real owned subprocesses; no device/NAND."""
from pathlib import Path
from types import SimpleNamespace
import ast, copy, hashlib, json, os, subprocess, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import oracle_module_ownership as ownership_module
import test_c_recovery as core
from guest_cleanup import cleanup_resources,finish_cleanup
from runtime_family_guest_scope import DedicatedFamilyGuests

CHILDREN=[]
RESULTS=[]
OWNER_CLASS=ownership_module.IsolatedModuleGuests


class Raw:
    def __init__(self,fail=False):self.sock=SimpleNamespace(close=self.close);self.fail=fail
    def close(self):
        if self.fail:raise OSError('injected socket close failure')


def registered(guests):
    owner=object.__new__(OWNER_CLASS)
    owner.token=object();owner.closed=False;owner.guests=tuple(guests)
    owner._registered_transports=tuple(g.remote for g in guests)
    for i,raw in enumerate(owner._registered_transports):
        ownership_module._OWNERS[raw]=ownership_module._Owner(owner.token,i,'','','','','','','','')
    return owner


class CleanupTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.folder=Path(self.tmp.name)
        self.guests=[];self.owners=[]

    def tearDown(self):
        for owner in self.owners:owner.close()
        for guest in self.guests:
            if guest.process.poll()is None:guest.process.kill()
            guest.process.wait(timeout=10)
            if not guest.log.closed:guest.log.close()
        self.tmp.cleanup()

    def child(self,fail=False):
        g=object.__new__(core.Guest)
        g.remote=Raw(fail);g.log=(self.folder/('child-'+str(len(self.guests))+'.log')).open('w')
        g.process=subprocess.Popen([sys.executable,'-c','import time; time.sleep(120)'],
            stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=g.log,
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        self.guests.append(g);CHILDREN.append(g.process)
        return g

    def owner(self,guests):
        owner=registered(guests);self.owners.append(owner);return owner

    def assert_disposed(self,guests,owner=None):
        self.assertTrue(all(g.process.poll()is not None and g.log.closed for g in guests))
        if owner:
            self.assertTrue(owner.closed)
            self.assertTrue(all(r not in ownership_module._OWNERS for r in owner._registered_transports))

    def test_revoke_uses_accepted_raw_identity_after_missing_cycle_and_replacement(self):
        for label in ('missing','cycle','replacement'):
            guests=[SimpleNamespace(remote=Raw())for _ in range(3)]
            owner=self.owner(guests)
            if label=='missing':guests[0].remote=None
            elif label=='cycle':guests[0].remote.remote=guests[0].remote
            else:guests[0].remote=Raw()
            owner.close();owner.close()
            self.assertTrue(owner.closed)
            self.assertTrue(all(r not in ownership_module._OWNERS for r in owner._registered_transports))
            RESULTS.append({'case':'revoke-'+label,'all_original_owner_keys_removed':True,'idempotent':True})

    def test_bad_remote_access_still_reaps_actual_owned_process_and_closes_log(self):
        guest=self.child();guest.remote=SimpleNamespace()
        with self.assertRaisesRegex(RuntimeError,'socket'):guest.close()
        self.assert_disposed([guest]);guest.close=lambda:None
        RESULTS.append({'case':'bad-remote-access','PID':guest.process.pid,'reaped':True,'log_closed':True})

    def test_socket_close_exception_still_reaps_actual_owned_process(self):
        guest=self.child(fail=True)
        with self.assertRaisesRegex(RuntimeError,'injected socket'):guest.close()
        self.assert_disposed([guest])
        RESULTS.append({'case':'socket-close-error','PID':guest.process.pid,'reaped':True,'log_closed':True})

    def test_cleanup_attempts_all_steps_and_keeps_primary_object(self):
        guests=[self.child(),self.child(fail=True),self.child()];owner=self.owner(guests)
        called=[]
        def owner_close():
            ownership_module.IsolatedModuleGuests.close(owner);called.append('ownership')
            raise OSError('injected ownership close failure after revoke')
        owner.close=owner_close
        def observer_close():called.append('observer');raise OSError('injected observer close failure')
        primary=ValueError('original exercise failure')
        errors=cleanup_resources(ownership=owner,handles=[SimpleNamespace(close=observer_close)],guests=guests)
        finish_cleanup(errors,primary)
        self.assertEqual([e['kind']for e in errors],['ownership','observer','guest'])
        self.assertEqual(called,['ownership','observer']);self.assert_disposed(guests,owner)
        self.assertIn('original exercise failure',str(primary))
        self.assertEqual(len(primary.__notes__),1)
        owner.close=lambda:None
        RESULTS.append({'case':'all-cleanup-steps-fail-independently','PIDs':[g.process.pid for g in guests],
            'all_reaped':True,'all_owner_keys_removed':True,'primary_object_kept':True,'errors':errors})

    def test_cleanup_without_primary_reports_failure_after_reaping_all(self):
        guests=[self.child(fail=True),self.child()]
        errors=cleanup_resources(guests=guests)
        with self.assertRaisesRegex(RuntimeError,'socket'):finish_cleanup(errors,None)
        self.assert_disposed(guests)
        RESULTS.append({'case':'cleanup-only-error','PIDs':[g.process.pid for g in guests],'all_reaped':True})

    def test_close_attribute_failure_does_not_prevent_later_cleanup(self):
        class Broken:
            @property
            def close(self):raise AttributeError('close attribute unavailable')
        calls=[]
        errors=cleanup_resources(ownership=Broken(),handles=[Broken()],
            guests=[SimpleNamespace(close=lambda:calls.append('guest'))])
        self.assertEqual([e['kind']for e in errors],['ownership','observer'])
        self.assertEqual(calls,['guest'])

    def test_exact_main_finally_preserves_primary_and_disposes_all_owned_children(self):
        # Execute the unchanged AST of main's final block, not a reimplementation.
        tree=ast.parse((Path(core.__file__).with_name('test_system_c.py')).read_text())
        main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main')
        final=main.body[-1]
        self.assertIsInstance(final,ast.Try)
        guests=[self.child(),self.child(fail=True),self.child()];owner=self.owner(guests)
        guests[0].remote=None
        owner.verify=lambda tables:(_ for _ in ()).throw(ValueError('injected identity verification failure'))
        def bad_owner_close():
            ownership_module.IsolatedModuleGuests.close(owner)
            raise OSError('injected owner cleanup failure after revoke')
        owner.close=bad_owner_close
        observer=SimpleNamespace(close=lambda:(_ for _ in ()).throw(OSError('injected observer cleanup failure')))
        primary=LookupError('main primary exercise failure')
        fragment=ast.Module(body=[ast.Try(body=[ast.Raise(exc=ast.Name(id='primary',ctx=ast.Load()),cause=None)],
            handlers=[],orelse=[],finalbody=copy.deepcopy(final.finalbody))],type_ignores=[])
        env={'primary':primary,'ownership':owner,'lookup':[],'out':self.folder,
             'timeout_handles':[observer],'guests':guests,'sys':sys,'json':json}
        try:exec(compile(ast.fix_missing_locations(fragment),'<exact-main-finally>','exec'),env)
        except BaseException as observed:self.assertIs(observed,primary)
        else:self.fail('primary exception was lost')
        self.assert_disposed(guests,owner);self.assertEqual(len(primary.__notes__),1)
        owner.close=lambda:None
        RESULTS.append({'case':'actual-main-finally-AST','PIDs':[g.process.pid for g in guests],
            'all_reaped':True,'all_owner_keys_removed':True,'primary_exception_identity_preserved':True})

    def test_dedicated_scope_primary_survives_observer_guest_and_wrapper_faults(self):
        binary=self.folder/'module.bin';binary.write_bytes(b'actual host fixture only')
        built=[];captured=[]
        def constructor(*args,**kwargs):g=self.child(fail=len(built)==1);built.append(g);return g
        def owner_factory(guests,*args,**kwargs):
            o=self.owner(guests);captured.append(o);return o
        observer=SimpleNamespace(close=lambda:(_ for _ in ()).throw(OSError('observer fault')))
        factory=DedicatedFamilyGuests(constructor,self.folder/'original',self.folder/'candidate',{},
            {'functions':[]},[{}, {}, {}],
            {'sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),'profile_sha256':'host-only'},
            binary,self.folder/'families',lambda *args:observer,primary={},primary_binary=binary)
        module=SimpleNamespace(REQUIRED_FRESH_HARDWARE_GUESTS=True,DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True)
        primary=IndexError('dedicated primary failure')
        with mock.patch.object(ownership_module,'IsolatedModuleGuests',side_effect=owner_factory):
            try:
                with factory('fault_test',module)as guests:
                    guests[0].remote=None
                    raise primary
            except BaseException as observed:self.assertIs(observed,primary)
            else:self.fail('primary exception was lost')
        self.assert_disposed(built,captured[0])
        report=json.loads((self.folder/'families/fault_test/dedicated-family-lifecycle.json').read_text())
        self.assertEqual(report['result'],'CLEANUP_FAILURE')
        RESULTS.append({'case':'actual-DedicatedFamilyGuests-context','PIDs':[g.process.pid for g in built],
            'all_reaped':True,'all_owner_keys_removed':True,'primary_exception_identity_preserved':True,
            'lifecycle_report':report})

    def test_partial_dedicated_constructor_failure_disposes_preceding_real_child(self):
        binary=self.folder/'module.bin';binary.write_bytes(b'host fixture')
        def constructor(*args,**kwargs):
            if self.guests:raise OSError('second guest construction failure')
            return self.child()
        factory=DedicatedFamilyGuests(constructor,self.folder/'o',self.folder/'c',{},
            {'functions':[]},[{},{},{}],{'sha256':hashlib.sha256(binary.read_bytes()).hexdigest()},binary,self.folder/'families')
        module=SimpleNamespace(REQUIRED_FRESH_HARDWARE_GUESTS=True,DISPOSE_HARDWARE_GUESTS_AFTER_FAMILY=True)
        with self.assertRaisesRegex(OSError,'second guest'):
            with factory('partial_test',module):self.fail('must not enter')
        self.assert_disposed(self.guests)
        RESULTS.append({'case':'partial-dedicated-construction','PID':self.guests[0].process.pid,'reaped':True})

    def test_real_qemu_connection_constructor_failure_reaps_and_closes_log(self):
        captured=[]
        class Tracked(core.Guest):
            def _connect(self,*args,**kwargs):captured.append(self);return super()._connect(*args,**kwargs)
        error=OSError('injected initial RSP connection failure')
        with mock.patch.object(core,'TestRemote',side_effect=error):
            try:Tracked(core.config.SOURCE,self.folder,'connect-failure')
            except BaseException as observed:self.assertIs(observed,error)
            else:self.fail('connection failure was lost')
        self.assertEqual(len(captured),1);self.assert_disposed(captured)
        CHILDREN.append(captured[0].process)
        RESULTS.append({'case':'actual-QEMU-constructor-connection-failure',
            'PID':captured[0].process.pid,'reaped':True,'log_closed':True,'original_exception_identity_preserved':True})

    def test_main_frontdoors_append_each_successful_constructor(self):
        for name in ('test_system_c.py','test_c_recovery.py'):
            tree=ast.parse(Path(core.__file__).with_name(name).read_text())
            main=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='main')
            self.assertFalse(any(isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='guests'for t in n.targets)
                and isinstance(n.value,ast.List)and any(isinstance(x,ast.Call)for x in n.value.elts)for n in ast.walk(main)))
            self.assertTrue(any(isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and n.func.attr=='append'
                and isinstance(n.func.value,ast.Name)and n.func.value.id=='guests'for n in ast.walk(main)))


if __name__=='__main__':
    runner=unittest.TextTestRunner(verbosity=2)
    result=runner.run(unittest.defaultTestLoader.loadTestsFromTestCase(CleanupTests))
    report={'result':'PASS'if result.wasSuccessful()else'FAIL','tests':result.testsRun,
        'failures':len(result.failures),'errors':len(result.errors),'skips':len(result.skipped),
        'fault_observations':RESULTS,'actual_subprocesses_created':len(CHILDREN),
        'all_owned_children_reaped':all(p.poll()is not None for p in CHILDREN),
        'remaining_registered_owner_keys':len(ownership_module._OWNERS),
        'NAND_opened':False,'physical_device':False}
    if os.environ.get('BBK_CLEANUP_REPORT'):
        Path(os.environ['BBK_CLEANUP_REPORT']).write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print(json.dumps(report,indent=2))
    sys.exit(0 if result.wasSuccessful()else 1)
