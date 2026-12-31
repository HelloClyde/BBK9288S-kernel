"""Pin the full original runtime-startup CFG, memory producers and private ABI."""
import source_tree
from pathlib import Path
import argparse,gzip,hashlib,json,subprocess,struct
from test_c_recovery import ROOT,config
from native_flow import Image
from audit_c_stack import own_frame


def audit(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);F=ROOT/'firmware-rebuild'
    raw=config.SOURCE.read_bytes()[64:]
    op=json.loads(gzip.decompress((F/'build/system-linked/native/opcode-map.json.gz').read_bytes()))['entries']
    m=Image(raw,0x2000000,0x2000000,0x2099016,op);flow=m.trace(0x2008510)
    assert not flow['unresolved']and set(flow['calls'])=={0x209727a}
    assert {at for i in flow['instructions'].values()for at in range(i.address,i.end)}==set(range(0x2008510,0x200859a))
    regs={15:0};stores=[]
    for i in sorted(flow['instructions'].values(),key=lambda i:i.address):
        if i.text.startswith(('ld.b [','ld.h [','ld.w [')):
            offset=(i.ext[0]<<13|i.ext[1])if len(i.ext)==2 else i.ext[0]if i.ext else 0
            address=regs.get((i.word>>4)&15);value=regs.get(i.word&15)
            assert address is not None and value is not None
            address=(address+offset)&0xffffffff
            stores.append({'instruction':hex(i.address),'address':hex(address),
                'bytes':{'ld.b':1,'ld.h':2,'ld.w':4}[i.base],'value':value})
        arithmetic=None
        if i.word&0xfc00 in(0x6000,0x6400):
            assert not i.ext and regs.get(i.word&15)is not None
            amount=(i.word>>4)&63
            arithmetic=(i.word&15,(regs[i.word&15]+(amount if i.word&0xfc00==0x6000 else-amount))&0xffffffff)
        if i.address==0x2008582:assert (regs[6],regs[7])==(0x23fffff,0x26fffff)
        m.constant_step(i,regs)
        if arithmetic:regs[arithmetic[0]]=arithmetic[1]
    expected=[(0x2268278,4,0)]
    for index in range(3):expected.extend(((0x2268248+8*index,2,69),(0x226824a+8*index,1,0),(0x226824c+8*index,4,index)))
    expected.extend(((0x2268268,4,0x2268248),(0x226826c,4,0x2268250),(0x2268270,4,0x2268258),
                     (0x2268274,4,1),(0x226827c,4,0xffffffff)))
    assert [(int(s['address'],16),s['bytes'],s['value'])for s in stores]==expected
    compiler_probes=[]
    for name,condition in (
        ('positive','__builtin_types_compatible_p(__typeof__(&native_runtime_initialize),int(*)(void))'),
        ('wrong-return','__builtin_types_compatible_p(__typeof__(&native_runtime_initialize),void(*)(void))'),
        ('wrong-argument','__builtin_types_compatible_p(__typeof__(&native_runtime_initialize),int(*)(unsigned))')):
        src=out/(name+'.c');obj=out/(name+'.o')
        src.write_bytes(('#include "native_runtime_console.h"\n_Static_assert('+condition+',"private startup ABI");\n').encode())
        proc=subprocess.run([str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin','-Werror',
            *source_tree.sources(F/'src').includes,'-c',str(src),'-o',str(obj)],capture_output=True,text=True)
        (out/(name+'.log')).write_bytes((proc.stdout+proc.stderr).encode())
        assert (proc.returncode==0)==(name=='positive')
        compiler_probes.append({'name':name,'exit':proc.returncode})
    pointers=[hex(0x2000000+off)for off in range(0,len(raw)-3,4)if struct.unpack_from('<I',raw,off)[0]==0x2008510]
    assert pointers==[]
    report={'result':'PASS_EXACT_RUNTIME_STARTUP_PRODUCERS_AND_PRIVATE_ABI','source_SHA256':hashlib.sha256(config.SOURCE.read_bytes()).hexdigest(),
        'original_body_SHA256':hashlib.sha256(raw[0x8510:0x859a]).hexdigest(),'original_own_frame':own_frame(m,0x2008510,0x200859a),
        'complete_original_CFG_bytes':138,'direct_calls':[{'site':'0x2008582','target':'0x209727a','provider':'native_heap_init','R6':hex(0x23fffff),'R7':hex(0x26fffff)}],
        'all_original_nonstack_stores':stores,'exact_store_count':15,'console_padding_byte3_is_preserved':True,
        'original_aligned_pointer_words_equal_to_entry':pointers,'compiler_probes':compiler_probes,
        'public_SDK_startup_or_console_FILE_declaration_claimed':False,
        'ABI':'Private compiler-runtime int(void), actual reset CALL at020046DC returns020046E2; observed by separate reset experiment.',
        'stack_or_device_global_acceptance':False}
    (out/'VALIDATION.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True)
    print(json.dumps(audit(parser.parse_args().out),indent=2))
