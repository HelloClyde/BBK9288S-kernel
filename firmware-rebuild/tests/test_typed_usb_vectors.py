"""Exact factory-vector provenance and hardware-ABI guards, separate from CALL."""
from pathlib import Path
import copy,gzip,json,struct,sys,unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'firmware-rebuild/tools'))
from native_flow import Image
from build_system_c import config
from typed_rom_callbacks import _USB_standard_proof,_raster_typed_field_proof,catalog as callbacks_catalog,validated_callback_slots
from typed_usb_vectors import catalog,validated_vector_slots,audit_cpu_entry,validate_vector_module

class TypedUSBVectorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.body=config.SOURCE.read_bytes()[64:];cls.base=0x2000000;cls.data=catalog()
        path=ROOT/'firmware-rebuild/build/system-linked/native/opcode-map.json.gz'
        if not path.exists():raise unittest.SkipTest('run build_system_c.py to qualify opcodes first')
        with gzip.open(path,'rt')as stream:cls.op=json.load(stream)['entries']
        cls.memory=Image(cls.body,cls.base,0x2000e54,0x2099016,cls.op)
        cls.spec={'source_sha256':cls.data['source_sha256'],'functions':[],'ROM_interrupt_vector_slots':[]}
        for row in cls.data['slots']:
            cls.spec['functions']+=[{'name':row['provider'],'start':row['original_target'],'end':row['provider_end'],'return':'context_transfer',
                'cpu_boundary':{'kind':'usb_irq_register_frame','body_provider':row['body_provider']}},
                {'name':row['body_provider'],'start':row['body_original_target'],'end':row['body_original_end'],'return':'void'}]
            cls.spec['ROM_interrupt_vector_slots'].append({k:row[k]for k in ['address','original_target','provider','kind']})
    def slots(self,spec=None):return validated_vector_slots(self.body,self.base,self.spec if spec is None else spec,self.memory)
    def test_exact_architecture_positions_and_hardware_ABI(self):
        slots=self.slots();self.assertEqual(set(slots),{0x2000064,0x2000168})
        self.assertEqual([slots[a]['vector_number']for a in sorted(slots)],[25,90])
        for at,row in slots.items():
            self.assertFalse(row['ordinary_CALL_ABI']);self.assertEqual(at-self.base,row['vector_number']*4)
            self.assertEqual(row['CPU_contract']['hardware_frame_bytes'],8)
            self.assertEqual(row['CPU_contract']['register_save_bytes'],72)
    def test_missing_duplicate_unknown_and_wrong_selector_rejected(self):
        for mutation in ['missing','duplicate','unknown','target','provider','kind']:
            spec=copy.deepcopy(self.spec);row=spec['ROM_interrupt_vector_slots'][0]
            if mutation=='missing':spec['ROM_interrupt_vector_slots'].pop(0)
            elif mutation=='duplicate':spec['ROM_interrupt_vector_slots'].append(copy.deepcopy(row))
            elif mutation=='unknown':row['address']='0x2000068'
            elif mutation=='target':row['original_target']='0x2083958'
            elif mutation=='provider':row['provider']='native_usb_timer0_irq'
            else:row['kind']='normal_CALL_callback'
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):self.slots(spec)
    def test_entry_and_existing_C_body_contract_cannot_be_substituted(self):
        for mutation in ['return','range','CPUkind','body','bodyrange','bodyCPU','missingbody']:
            spec=copy.deepcopy(self.spec);entry,body=spec['functions'][:2]
            if mutation=='return':entry['return']='void'
            elif mutation=='range':entry['end']='0x2083970'
            elif mutation=='CPUkind':entry['cpu_boundary']['kind']='service_reti'
            elif mutation=='body':entry['cpu_boundary']['body_provider']='native_usb_collect_irq'
            elif mutation=='bodyrange':body['end']='0x2085c32'
            elif mutation=='bodyCPU':body['cpu_boundary']={'kind':'usb_irq_register_frame'}
            else:spec['functions'].remove(body)
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):self.slots(spec)
    def test_original_full_bytes_and_actual_Image_are_required(self):
        changed=bytearray(self.body);changed[0x64]^=1
        with self.assertRaises(ValueError):validated_vector_slots(bytes(changed),self.base,self.spec,self.memory)
        with self.assertRaises(ValueError):validated_vector_slots(self.body,self.base,self.spec,None)
        self.assertEqual(validated_vector_slots(self.body,self.base,{'source_sha256':self.data['source_sha256'],'functions':[]},None),{})
    def test_IRQ_and_Task_exact_call_encoding_and_RET_tail(self):
        for kind,prefix in [('usb_irq_register_frame',[]),('usb_task_register_frame',[0x200,0xa400,0x7500,0xa000,0x240])]:
            start=0x2700000;call_at=start+2*(len(prefix)+4);pc=call_at+4;body=start+0x100;delta=body-pc
            words=prefix+[0x20f,0xa420,0xa431,0x201,0xc000|((delta>>19)&8191),0xc000|((delta>>9)&8191),0x1c00|((delta>>1)&255),0x241,0xa013,0xa002,0x24f,0x4c0]
            raw=struct.pack('<'+'H'*len(words),*words);memory=Image(raw,start,start,start+len(raw),self.op)
            proof=audit_cpu_entry(memory,start,start+len(raw),kind,body);self.assertEqual(proof['bytes'],34 if prefix else 24)
            for offset in range(0,len(raw),2):
                changed=bytearray(raw);changed[offset]^=1;mutant=Image(bytes(changed),start,start,start+len(raw),self.op)
                with self.subTest(kind=kind,offset=offset),self.assertRaises(ValueError):audit_cpu_entry(mutant,start,start+len(raw),kind,body)
            for target in [body+2,0x2085bee]:
                with self.assertRaises(ValueError):audit_cpu_entry(memory,start,start+len(raw),kind,target)
    def test_standard_two_read_stability_limit_and_raster_offsets(self):
        data=callbacks_catalog();standard=data['USB_standard_consumers'][0];proof=_USB_standard_proof(self.memory,standard)
        self.assertFalse(proof['unconditional_asynchronous_boundedness_proven'])
        self.assertEqual(proof['boundedness_assumption']['counterexample']['second_dispatch_byte'],13)
        claimed=copy.deepcopy(standard);claimed['boundedness_assumption']['unconditional_asynchronous_boundedness_proven']=True
        with self.assertRaises(ValueError):_USB_standard_proof(self.memory,claimed)
        raster=[r for r in data['slots']if 'typed_field'in r]
        expected={
            0x2252740:('native_fb2_driver_drawing_prefix','draw_hline',36,116),
            0x225274c:('native_fb2_driver_drawing_prefix','draw_vline',48,128),
            0x2252910:('native_gc_drawing_template_prefix','fill_rect',104,104),
            0x2252758:('native_fb2_driver_drawing_prefix','blit',60,140),
            0x2252768:('native_fb2_driver_drawing_prefix','copy_box',76,156),
            0x225275c:('native_fb2_driver_drawing_prefix','put_box',64,144),
            0x2252764:('native_fb2_driver_drawing_prefix','put_box_mask',72,152)}
        self.assertEqual({int(r['address'],16):(r['typed_field']['record'],r['typed_field']['field'],r['typed_field']['offset'],r['typed_field']['GC_method_offset'])for r in raster},expected)
        copy_fields={int(r['address'],16):r['typed_field']for r in raster if int(r['address'],16)in(0x2252758,0x2252768)}
        self.assertEqual({at:(r['producer_load'],r['producer_store'],r['consumer'],r['consumer_load'],r['consumer_call'])for at,r in copy_fields.items()},
            {0x2252758:('0x201a600','0x201a604','0x2019c7c','0x2019ea0','0x2019ea4'),
             0x2252768:('0x201a620','0x201a624','0x2019a74','0x2019c70','0x2019c74')})
        for row in raster:
            self.assertEqual(int(row['address'],16)-0x225270c,int(row['initialized_RAM_address'],16)-0x2380000)
            _raster_typed_field_proof(self.memory,data,row)
            wrong=copy.deepcopy(row);wrong['typed_field']['offset']+=4
            with self.assertRaises(ValueError):_raster_typed_field_proof(self.memory,data,wrong)
    def assert_C_vector_owners(self,spec,vectors,assembled,reported,fixed,binary,module):
        rows=[r for key,records in spec.items()if key.startswith('ROM_')and key.endswith('_vector_slots')
              for r in records]
        self.assertEqual(len(rows),98)
        by_address={int(r['address'],16):r['provider']for r in rows}
        self.assertEqual(len(by_address),98)
        self.assertEqual(assembled,[])
        self.assertEqual(reported,98)
        self.assertEqual(len(vectors),98)
        self.assertEqual({int(r['address'],16):r['provider']for r in vectors},by_address)
        self.assertTrue(all(r['C_source']=='prefix_storage.c'and r['ordinary_CALL_ABI']is False for r in vectors))
        self.assertEqual((fixed['live_objects'],fixed['live_bytes'],fixed['hardware_irqs']),(10,412,98))
        self.assertEqual(fixed['assembly_payload_bytes'],0)
        self.assertEqual(len(fixed['live_words']),103)
        for r in rows:
            at=int(r['address'],16)
            self.assertEqual(struct.unpack_from('<I',self.body,at-self.base)[0],int(r['original_target'],16))
            self.assertEqual(struct.unpack_from('<I',binary,64+at-self.base)[0],int(module['symbols'][r['provider']],16))

    def test_actual_build_vector_words_and_C_symbols(self):
        out=ROOT/'firmware-rebuild/build/system-linked';spec=json.loads((ROOT/'firmware-rebuild/profiles/system-c-recovery-9288s.json').read_text())
        report=json.loads((out/'system-C-build-validation.json').read_text());slots=self.slots(spec)
        binary=(out/'kernel-system-C.bin').read_bytes();module=json.loads((out/'C/C-probe.json').read_text())
        self.assertEqual(set(slots),{0x2000064,0x2000168})
        self.assertEqual((out/'prefix.s').read_bytes(),b'')
        self.assert_C_vector_owners(spec,report['typed_ROM_interrupt_vector_C_symbol_references'],
            report['typed_ROM_interrupt_vector_assembly_symbol_references'],
            report['typed_ROM_interrupt_vector_slots'],report['fixed_prefix_storage'],binary,module)
        for at,row in slots.items():
            self.assertEqual(struct.unpack_from('<I',binary,64+at-self.base)[0],int(module['symbols'][row['interrupt_provider']],16))
        self.assertEqual(len(validate_vector_module(spec,slots,out/'C',module,self.op)),len(slots))
        self.assertEqual(struct.unpack_from('<I',binary,64+0x217c90c-self.base)[0],0x20384c0)

if __name__=='__main__':unittest.main()
