"""Reject algorithm changes disguised as the three C578 record annotations."""
from pathlib import Path
import copy,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
import oracle_shadow_record_reuse as reuse

class ShadowRecordReuseTests(unittest.TestCase):
    def test_adapter_allows_only_one_exact_post_result_subject_annotation(self):
        before="def _run(result):\n result=shadow.exercise()\n return result\n"
        after=reuse.TAG+"\ndef _run(result):\n result=shadow.exercise()\n _shadow_metadata(result)\n return result\n"
        reuse.adapter_metadata_only(before,after)
        for bad in [after.replace('shadow.exercise()','fake.exercise()'),
            after.replace('native_gui_fb2_DrawPixel','native_gui_other'),
            after.replace(' return result',' _shadow_metadata(result)\n return result'),
            after.replace(' return result',' result[\'digest\']=\'other\'\n return result')]:
            with self.subTest(change=bad),self.assertRaises(ValueError):reuse.adapter_metadata_only(before,bad)

    def test_annotation_preserves_digests_order_values_and_original_records(self):
        rows=[{'label':str(i),'changed_value':i,'digest':'hash'+str(i)}for i in range(3)]
        original=copy.deepcopy(rows);result=reuse.annotated_records(rows)
        self.assertEqual(rows,original)
        self.assertEqual([{k:v for k,v in row.items()if k!='function'}for row in result],original)
        self.assertTrue(all(row['function']=='native_gui_fb2_DrawPixel'for row in result))
        with self.assertRaises(ValueError):reuse.annotated_records(rows[:2])

    def test_other_oracles_firmware_profiles_fixtures_and_removed_inputs_rejected(self):
        for name in ['firmware-rebuild/src/a.c','firmware-rebuild/src/a.h','firmware-rebuild/profiles/a.json',
            'firmware-rebuild/tools/test_system_c.py','firmware-rebuild/tools/gui_pixel_shadow_oracle.py',
            'firmware-rebuild/tests/fixtures/a.c','firmware-rebuild/tools/config.py','dependencies.lock.json']:
            with self.subTest(name=name),self.assertRaises(ValueError):
                reuse.compare_manifests({name:{'sha256':'old'}},{name:{'sha256':'new'}},ROOT,ROOT)
            with self.assertRaises(ValueError):reuse.compare_manifests({name:{'sha256':'old'}},{},ROOT,ROOT)

    def test_mapping_annotation_keeps_all_actual_values_digests_and_batch_counts(self):
        rows=[{'function':name,'first':first,'count':4096,'values':'exact-payload','digest':str(first)}
            for name in ['native_fs_oem_to_ucs','native_fs_ucs_to_oem']for first in range(0,65536,4096)]
        saved=copy.deepcopy(rows);tagged=reuse.annotated_mapping_records(rows)
        self.assertEqual(rows,saved)
        self.assertEqual([{k:v for k,v in r.items()if k!='label'}for r in tagged],saved)
        self.assertEqual(len({r['label']for r in tagged}),32)
        with self.assertRaises(ValueError):reuse.annotated_mapping_records(rows[:31])
        bad=copy.deepcopy(rows);bad[0]['count']=1
        with self.assertRaises(ValueError):reuse.annotated_mapping_records(bad)

    def test_mapping_source_change_can_only_add_the_post_result_label(self):
        before='def _run_component(chunks):\n return chunks\n'
        after=reuse.MAPPING_TAG+'\ndef _run_component(chunks):\n _mapping_metadata(chunks)\n return chunks\n'
        reuse.mapping_metadata_only(before,after)
        with self.assertRaises(ValueError):reuse.mapping_metadata_only(before,after.replace("record['count']","record['digest']"))

if __name__=='__main__':unittest.main()
