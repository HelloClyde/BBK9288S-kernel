"""A failed snapshot promotion must preserve the last accepted package."""
from pathlib import Path
import json,sys,tempfile,unittest
from unittest import mock

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from package_stage4 import promote_package

class PromotionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.base=Path(self.tmp.name)
        self.repo=self.base/'publish'/'firmware';self.repo.mkdir(parents=True)
        self.stage=self.repo/'firmware-rebuild'/'build'/'pending'/'9288S-System-C-progress'
        self.stage.mkdir(parents=True)
        self.published=self.base/'local'/'9288S-System-C-progress'
        self.published.mkdir(parents=True)
        for path,word in ((self.stage,'new'),(self.published,'old')):
            (path/'payload').write_text(word,encoding='utf-8')
            (path/'CURRENT-VALIDATION-STATUS.json').write_text(json.dumps({
                'result':'PASS_DEVELOPMENT_SNAPSHOT','kernel_sha256':word*16}),encoding='utf-8')

    def test_explicit_repository_promotes_and_preserves_previous(self):
        backup=promote_package(self.stage,self.published,self.repo)
        self.assertEqual((self.published/'payload').read_text(),'new')
        self.assertEqual((backup/'payload').read_text(),'old')
        self.assertEqual(backup.parent,self.published.parent)
        self.assertFalse(self.stage.exists())

    def test_replace_failure_rolls_back_previous(self):
        from package_stage4 import os
        real=os.replace
        def replace(src,dst):
            if Path(src)==self.stage:raise OSError('injected publication failure')
            return real(src,dst)
        with mock.patch('package_stage4.os.replace',side_effect=replace):
            with self.assertRaisesRegex(OSError,'injected'):promote_package(self.stage,self.published,self.repo)
        self.assertEqual((self.published/'payload').read_text(),'old')
        self.assertEqual((self.stage/'payload').read_text(),'new')

    def test_foreign_staging_directory_rejected_before_move(self):
        foreign=self.base/'foreign';foreign.mkdir()
        with self.assertRaises(AssertionError):promote_package(foreign,self.published,self.repo)
        self.assertEqual((self.published/'payload').read_text(),'old')

    def test_wrong_publication_target_rejected_before_move(self):
        with self.assertRaises(AssertionError):promote_package(self.stage,self.base/'other',self.repo)
        self.assertEqual((self.published/'payload').read_text(),'old')

    def test_unvalidated_staging_rejected_before_move(self):
        (self.stage/'CURRENT-VALIDATION-STATUS.json').write_text('{"result":"FAIL"}',encoding='utf-8')
        with self.assertRaises(AssertionError):promote_package(self.stage,self.published,self.repo)
        self.assertEqual((self.published/'payload').read_text(),'old')

if __name__=='__main__':unittest.main()
