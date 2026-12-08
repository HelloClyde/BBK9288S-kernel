"""Check executable relocation and reserved-memory/KNL invariants."""
import hashlib
import json
import re
from pathlib import Path
import struct
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import build_sd_candidate as sd
import patch_firmware as fw
import config
from verify_bootstrap_alignment import check_bootstrap,AlignmentFault


class CandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path=sd.BUILD_DIR/(sd.CANDIDATE_NAME+'.bin')
        if not cls.path.is_file():raise unittest.SkipTest('build SD candidate first')
        cls.image=cls.path.read_bytes()
        cls.original=(config.SOURCE).read_bytes()
        cls.meta=json.loads(cls.path.with_suffix('.json').read_text())
        cls.syms={k:int(v,16)for k,v in cls.meta['symbols'].items()}
        cls.payload=cls.image[len(cls.original):len(cls.original)+sd.RESERVE]

    def test_knl_bootstrap_and_heap_boundary(self):
        fw.validate_knl(self.image)
        self.assertEqual(hashlib.sha256(self.image).hexdigest(),self.meta['output_sha256'])
        entry=struct.unpack_from('<I',self.image,64)[0]
        self.assertEqual(entry,struct.unpack_from('<I',self.original,64)[0])
        reset_off=entry-sd.BASE+64
        stage1=sd.BASE+len(self.original)-64+sd.RESERVE
        self.assertEqual(self.image[reset_off:reset_off+8],fw.load(4,stage1)+fw.words(0x0684))
        self.assertEqual(sd.image_part(self.image,0x2008576,0x200857c),fw.load(6,sd.EXT+sd.RESERVE-1))
        self.assertEqual(len(self.payload),sd.RESERVE)
        self.assertEqual(self.payload[sd.STATE-sd.EXT:sd.STATE-sd.EXT+556],bytes(556))
        bridge=(self.path.parent/'bridge.bin').read_bytes()
        self.assertLess(len(bridge),sd.FS_NEW-sd.EXT)
        self.assertEqual(self.payload[:len(bridge)],bridge)

    def test_debug_module_extent_and_builtin_entry(self):
        self.assertEqual(struct.unpack_from('<I',self.original,0x1e8cbc+64)[0],0x2043408)
        self.assertEqual(struct.unpack_from('<I',self.image,0x1e8cbc+64)[0],self.syms['usb_mode_menu'])
        self.assertGreaterEqual(self.syms['usb_mode_menu'],sd.DEBUG_BASE)
        self.assertLessEqual(self.syms['debug_end'],sd.BOOT2)
        self.assertGreaterEqual(self.syms['d88_input_touch'],sd.INPUT_BASE)
        self.assertLessEqual(self.syms['input_end'],sd.SD_NEW)
        raw=(self.path.parent/'input.bin').read_bytes()
        self.assertEqual(self.payload[sd.INPUT_BASE-sd.EXT:sd.INPUT_BASE-sd.EXT+len(raw)],raw)
        self.assertLessEqual(sd.POWER_IRAM_NEW+sd.POWER_IRAM_END-0x1400,sd.INPUT_BASE)
        self.assertEqual(sd.image_part(self.image,0x20000a8,0x20000ac),struct.pack('<I',0x200947a))

    def test_debug_guards_match_pinned_native_instructions(self):
        profile=(ROOT/'src/debug/debug_profile.h').read_text()
        for address,size,raw in re.findall(r'\{(0x[0-9a-f]+)u,(\d+)u,\{([^}]+)\}\}',profile):
            actual=bytes(int(x,16)for x in raw.split(','))
            self.assertEqual(len(actual),int(size))
            self.assertEqual(sd.image_part(self.original,int(address,16),int(address,16)+len(actual)),actual)
        delay=(ROOT/'src/debug/usb_delay.c').read_text()
        for name,address in (('delay_signature',0x20934be),('clock_signature',0x20950ec),('irq_signature',0x203f780)):
            raw=re.search(name+r'\[\d+\]=\{([^}]+)\}',delay).group(1)
            actual=bytes(int(x,16)for x in raw.split(','))
            self.assertEqual(sd.image_part(self.original,address,address+len(actual)),actual)

    def test_builtin_launch_records_match_their_labels_and_keep_time_setup(self):
        for index,title,old,new in (
            (15,'资源管理',0x206e018,self.syms['resource_manager']),
            (16,'时间设置',0x206b0fa,0x206b0fa),
            (17,'USB',0x2043408,self.syms['usb_mode_menu'])):
            record=0x21e75e0+index*0x158
            self.assertEqual(sd.image_part(self.original,record+0x134,record+0x158).split(b'\0')[0],title.encode('gbk'))
            self.assertEqual(struct.unpack('<I',sd.image_part(self.original,record+4,record+8))[0],old)
            self.assertEqual(struct.unpack('<I',sd.image_part(self.image,record+4,record+8))[0],new)
        self.assertEqual(sd.image_part(self.image,0x2000a5c,0x2000a60),struct.pack('<I',0x206b0fa))
        self.assertFalse(any(int(old,16)==0x206b0fa for _,old,_ in self.meta['api_calls']))

    def test_all_exported_file_slots_and_gui(self):
        actual=struct.unpack_from('<30I',self.image,0x2ac+64)
        self.assertEqual(actual,tuple(self.syms[f'fs_{i}']for i in range(30)))
        self.assertEqual(struct.unpack_from('<I',self.image,0x324+0x5c0+64)[0],self.syms['gui_file_dialog'])
        # Original A engine stays byte-for-byte intact.
        self.assertEqual(sd.image_part(self.original,sd.FS_START,sd.FS_END),
                         sd.image_part(self.image,sd.FS_START,sd.FS_END))

    def test_system_info_uses_short_title_and_relocated_version_body(self):
        for site,target,register in ((0x20600a8,0x221793c,4),
                                     (0x2060240,self.syms['system_info_text'],9)):
            self.assertEqual(sd.image_part(self.image,site,site+6),
                             sd.encode_imm(0x22f0|register,target,13))
        tag=self.meta['release_tag'].encode('ascii')+b'\0'
        start=self.syms['system_info_tag']-sd.EXT
        self.assertEqual(self.payload[start:start+len(tag)],tag)
        self.assertEqual(self.meta['firmware_version'],self.meta['release_tag'][1:])
        # Only the version subpage changes: the settings launcher and native
        # formatting routine remain intact, and the buffer fits the reserve.
        self.assertEqual(sd.image_part(self.image,0x21e875c,0x21e8760),sd.image_part(self.original,0x21e875c,0x21e8760))
        self.assertLessEqual(self.syms['system_info_text']+self.meta['system_info']['text_capacity'],sd.EXT+sd.RESERVE)

    def test_tools_add_task_manager_and_preserve_every_existing_tool(self):
        table=self.syms['task_tools_records']
        records=self.payload[table-sd.EXT:table-sd.EXT+7*344]
        self.assertEqual(records[:6*344],
                         sd.image_part(self.image,0x21e8758,0x21e8758+6*344))
        self.assertEqual(struct.unpack_from('<I',records,6*344+4)[0],self.syms['task_manager'])
        self.assertEqual(records[6*344+308:7*344].split(b'\0')[0],'任务管理'.encode('gbk'))
        self.assertEqual(self.meta['task_manager']['tools_count'],7)
        self.assertEqual(sd.image_part(self.image,0x203fa2c,0x203fa32),sd.encode_imm(0x22f3,table,13))
        self.assertEqual(sd.image_part(self.image,0x2252fdc,0x2252fe0),struct.pack('<I',table))
        self.assertEqual(sd.image_part(self.image,0x21e8f68,0x21e8f68+64),sd.image_part(self.original,0x21e8f68,0x21e8f68+64))

    def test_original_system_settings_extend_native_controls(self):
        self.assertTrue(self.meta['runtime_settings']['native_controls'])
        self.assertEqual(self.meta['runtime_settings']['settings_indices'],[11,12,13,14])
        self.assertEqual(self.meta['runtime_settings']['native_settings_count'],15)
        self.assertEqual(sd.image_part(self.image,0x205faa4,0x205faaa),
                         sd.encode_imm(0x22f4,self.syms['system_settings_proc'],13))
        expected=sd.call(0x205fa1e,self.syms['system_settings_dispatch'])
        expected=expected[:4]+sd.words(struct.unpack_from('<H',expected,4)[0]|0x100)
        self.assertEqual(sd.image_part(self.image,0x205fa1e,0x205fa24),expected)
        # Preserve the delayed argument setup and original settings entry.
        self.assertEqual(sd.image_part(self.image,0x205fa24,0x205fa26),
                         sd.image_part(self.original,0x205fa24,0x205fa26))
        self.assertEqual(sd.image_part(self.image,0x205fae6,0x205fb48),
                         sd.image_part(self.original,0x205fae6,0x205fb48))

    def test_bootstrap_memory_access_alignment_and_extent(self):
        report=check_bootstrap(self.image,self.original)
        self.assertEqual(report['result'],'pass')
        self.assertEqual(report['reset_alignment_mod4'],2)

    def test_bootstrap_checker_catches_reported_fault(self):
        # Reintroduce the old 32-bit restore instruction at the address shown
        # on the physical device; QEMU alone did not reject this instruction.
        corrupted=bytearray(self.image)
        offset=len(self.original)+sd.BOOT2-sd.EXT+0x20
        self.assertEqual(corrupted[offset:offset+2],fw.words(0x3904))
        corrupted[offset:offset+2]=fw.words(0x3d04)
        with self.assertRaises(AlignmentFault)as caught:
            check_bootstrap(corrupted,self.original)
        self.assertEqual(caught.exception.pc,0x0241f020)
        self.assertEqual(caught.exception.address,0x0200468a)

    def test_cloned_fat_external_dependencies(self):
        redirects={0x20803f6:self.syms['b_raw_init'],0x2081e62:self.syms['b_raw_read'],
                   0x2081ec0:self.syms['b_raw_write']}
        count=0
        raw=sd.image_part(self.original,sd.FS_START,sd.FS_END)
        cloned=self.payload[sd.FS_NEW-sd.EXT:sd.FS_NEW-sd.EXT+len(raw)]
        parsed={off:(w,ext)for _,off,w,ext in sd.instructions(cloned)}
        for _,off,w,ext in sd.instructions(raw):
            if not sd.is_relative(w):continue
            old=sd.FS_START+off+sd.relative(w,ext)
            cw,ce=parsed[off];actual=sd.FS_NEW+off+sd.relative(cw,ce)
            expected=sd.FS_NEW+old-sd.FS_START if sd.FS_START<=old<sd.FS_END else redirects.get(old,old)
            self.assertEqual(actual,expected,hex(sd.FS_START+off))
            count+=old in redirects
        self.assertGreater(count,20)

    def test_sd_has_no_donor_ram_or_dma_dependencies(self):
        audit=self.meta['sd_relocations']
        self.assertTrue(any(int(old,16)==0x208f330 and int(new,16)==self.syms['pio_read']for _,old,new in audit))
        self.assertTrue(any(int(old,16)==0x208f29c and int(new,16)==self.syms['pio_write']for _,old,new in audit))
        donor=config.DONOR
        if not donor.is_file():self.skipTest('local donor unavailable')
        raw=sd.image_part(donor.read_bytes(),sd.SD_START,sd.SD_END)
        clone=self.payload[sd.SD_NEW-sd.EXT:sd.SD_NEW-sd.EXT+len(raw)]
        for _,off,w,ext in sd.instructions(clone):
            if sd.is_relative(w):
                dest=sd.SD_NEW+off+sd.relative(w,ext)
                self.assertTrue(sd.SD_NEW<=dest<sd.SD_NEW+len(raw) or
                                dest in (self.syms['pio_read'],self.syms['pio_write'],0x2093e74),hex(dest))
            immediate=sd.immediate(w,ext)
            if immediate:
                value,_=immediate
                self.assertFalse(0x2000000<=value<0x2400000,hex(value))

    def test_builder_refuses_input_overwrite_before_writing(self):
        p=Path('somewhere')/(sd.CANDIDATE_NAME+'.bin')
        with self.assertRaisesRegex(ValueError,'overwrite an input'):
            sd.build(p,Path('missing-donor.bin'),Path('missing-tools'),p.parent)

    def test_usb_hooks_and_native_endpoint_dma(self):
        hooks={int(k,16):v for k,v in self.meta['usb_hooks'].items()}
        seen=set()
        for start,off,w,ext in sd.instructions(self.original[64:0x9a000+64]):
            if not 0x1c00<=w<=0x1dff:continue
            target=sd.BASE+off+sd.relative(w,ext)
            if target not in hooks:continue
            raw=self.image[64+start:64+off+2]
            _,final,cw,ce=list(sd.instructions(raw))[0]
            actual=sd.BASE+start+final+sd.relative(cw,ce)
            self.assertEqual(actual,self.syms[hooks[target]],hex(sd.BASE+off))
            seen.add(target)
        self.assertEqual(seen,set(hooks))
        self.assertEqual(sd.image_part(self.image,0x2085a68,0x2085bee),
                         sd.image_part(self.original,0x2085a68,0x2085bee))


if __name__=='__main__':unittest.main()
