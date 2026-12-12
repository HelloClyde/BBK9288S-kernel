"""Fail closed on Audio API positions; audit both whole-image relocations."""
from pathlib import Path
import copy,hashlib,json,struct
from messagebox_integration_harness import config,F
from typed_audio_api import validated_audio_API_slots,ROWS,RT_SHA
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    out=F/'build/audio-API-static';out.mkdir()
    spec=json.loads((F/'profiles/system-c-recovery-9288s.json').read_text());body=config.SOURCE.read_bytes()[64:]
    slots=validated_audio_API_slots(body,0x2000000,spec);assert len(slots)==3
    cases=[]
    for label in('missing','partial','duplicate','wrong-offset','wrong-target','wrong-provider','wrong-source','wrong-base','changed-body'):
        candidate=copy.deepcopy(spec);raw=body;base=0x2000000
        if label=='missing':candidate.pop('ROM_audio_API_slots')
        elif label=='partial':candidate['ROM_audio_API_slots'].pop()
        elif label=='duplicate':candidate['ROM_audio_API_slots'].append(copy.deepcopy(ROWS[0]))
        elif label=='wrong-offset':candidate['ROM_audio_API_slots'][0]['address']='0x2000240'
        elif label=='wrong-target':candidate['ROM_audio_API_slots'][0]['original_target']='0x20882a6'
        elif label=='wrong-provider':candidate['ROM_audio_API_slots'][0]['provider']='native_audio_GetStatus'
        elif label=='wrong-source':candidate['source_sha256']='0'*64
        elif label=='wrong-base':base+=4
        elif label=='changed-body':raw=body[:0x23c]+bytes([body[0x23c]^1])+body[0x23d:]
        try:validated_audio_API_slots(raw,base,candidate)
        except ValueError as error:cases.append(dict(label=label,result='REJECTED',error=str(error)))
        else:raise AssertionError(('malformed Audio catalog accepted',label))
    images=[]
    for folder,address in(('system-linked',0x2396000),('system-moved',0x2397000)):
        build=F/'build'/folder;kernel=build/'kernel-system-C.bin';module=json.loads((build/'C/C-probe.json').read_text());metadata=json.loads(kernel.with_suffix('.json').read_text());report=json.loads((build/'system-C-build-validation.json').read_text())
        assert sha(kernel)==metadata['output_sha256']==report['output_sha256'];assert int(module['address'],0)==address
        actual=kernel.read_bytes()[64:];assert struct.unpack_from('<I',actual,0x20c)[0]==0x2000234
        selected=[]
        for at,row in slots.items():
            target=int(module['symbols'][row['provider']],0);assert struct.unpack_from('<I',actual,at-0x2000000)[0]==target
            proof=next(p for p in report['ROM_pointer_provenance']if int(p['address'],0)==at)
            assert all(proof[k]==v for k,v in row.items())
            selected.append(dict(address=hex(at),provider=row['provider'],actual_target=hex(target),SDK_member=row['native_consumer_proof']['SDK_member']))
        images.append(dict(folder=folder,kernel_sha256=sha(kernel),module_sha256=module['sha256'],C_address=hex(address),root='0x200020c',table='0x2000234',slots=selected))
    report=dict(result='PASS_AUDIO_API_CATALOG_NEGATIVES_AND_TWO_FULL_IMAGE_POSITIONS',negative_gates=cases,images=images,genuine_RT_Audio_sha256=RT_SHA,active_codec_supplier_ABI_verified=False)
    (out/'validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
