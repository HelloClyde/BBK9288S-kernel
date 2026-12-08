"""Release tags must reach the binary and work without Git in source ZIPs."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
from firmware_version import resolve_version


class FirmwareVersionTests(unittest.TestCase):
    def test_github_tag_is_authoritative_without_version_file(self):
        for env in ({'GITHUB_REF':'refs/tags/v1.2.3-beta.4'},
                    {'GITHUB_REF_TYPE':'tag','GITHUB_REF_NAME':'v1.2.3-beta.4'}):
            result=resolve_version(Path('missing-source-root'),env)
            self.assertEqual(result,{'tag':'v1.2.3-beta.4','version':'1.2.3-beta.4','source':'github-tag'})

    def test_offline_and_branch_builds_use_pinned_version(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'VERSION').write_text('0.2.0-alpha.16\n',encoding='ascii')
            for env in ({},{'GITHUB_REF':'refs/heads/main','GITHUB_REF_NAME':'main'}):
                self.assertEqual(resolve_version(root,env)['tag'],'v0.2.0-alpha.16')
            self.assertEqual(resolve_version(root,{'GITHUB_REF':'refs/tags/v2.0.0'})['tag'],'v2.0.0')

    def test_malformed_or_unsafe_tags_fail_before_compilation(self):
        for tag in ('','1.2.3','v01.2.3','v1.2.3-01','v1.2.3-a..b','v1.2.3\n',
                    'v1.2.3"','v1.2.3/other','v1.2.3-'+'a'*64,'v1.2'):
            with self.subTest(tag=tag),self.assertRaises(ValueError):
                resolve_version(Path('missing'),{'GITHUB_REF':'refs/tags/'+tag})

    def test_semver_metadata_and_nonnumeric_prereleases(self):
        for tag in ('v1.0.0','v1.2.3-rc.1+build.42','v1.2.3-0.a-01'):
            self.assertEqual(resolve_version(environ={'GITHUB_REF':'refs/tags/'+tag})['tag'],tag)
