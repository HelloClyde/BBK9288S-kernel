"""Check actual emitted bootstrap memory accesses with strict alignment.

This small instruction runner covers only the stackless reset gate, payload
copy and cleanup. It is independent of QEMU's permissive memory accesses;
it does not simulate the native kernel, CPU exceptions or physical startup.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

import config
from build_sd_candidate import BUILD_DIR,CANDIDATE_NAME

BASE=0x02000000
EXT=0x02400000
RESERVE=0x20000


class AlignmentFault(ValueError):
    def __init__(self,pc,address,width):
        self.pc,self.address,self.width=pc,address,width
        super().__init__(f'unaligned {width}-byte access at PC={pc:#010x}, address={address:#010x}')


def check_bootstrap(image,original):
    memory=bytearray(b'\xa5')*0x800000
    memory[:len(image)-64]=image[64:]
    reset=struct.unpack_from('<I',image,64)[0]
    original_reset=original[64+reset-BASE:64+reset-BASE+8]
    source=BASE+len(original)-64
    end=BASE+len(image)-64
    canary=b'\x5a\xc3\x96\x69'
    memory[end-BASE:end-BASE+4]=canary
    registers=[0]*16
    pc,less,steps=reset,False,0
    accesses={}

    def bounds(address,width):
        if not BASE<=address<=BASE+len(memory)-width:
            raise ValueError(f'bootstrap access outside RAM: {address:#x}')
        if address%width:raise AlignmentFault(pc,address,width)
        return address-BASE

    while steps<500000:
        if steps and pc==reset:
            assert memory[reset-BASE:reset-BASE+8]==original_reset,'reset prologue not restored'
            break
        ext=[]
        while True:
            word=struct.unpack_from('<H',memory,bounds(pc,2))[0]
            if word&0xe000!=0xc000:break
            ext.append(word&0x1fff);pc+=2
            if len(ext)>2:raise ValueError('invalid bootstrap EXT sequence')
        steps+=1
        following=pc+2
        if word&0xfc00==0x6c00:
            value=(word>>4)&63
            if ext:
                if len(ext)!=2:raise ValueError('unexpected short extended immediate')
                value|=(ext[0]<<19)|(ext[1]<<6)
            elif value&32:value|=0xffffffc0
            registers[word&15]=value
        elif not ext and word in (0x3104,0x3d14,0x3d04,0x3904):
            width=2 if word==0x3904 else 4
            base=(word>>4)&15;address=registers[base]
            offset=bounds(address,width)
            record=accesses.setdefault(pc,{'pc':hex(pc),'width':width,'count':0,'first_address':hex(address)})
            record['count']+=1;record['last_address']=hex(address)
            if word==0x3104:registers[4]=int.from_bytes(memory[offset:offset+width],'little')
            else:memory[offset:offset+width]=(registers[4]&((1<<(width*8))-1)).to_bytes(width,'little')
            registers[base]+=width
        elif not ext and word&0xff00==0x2a00:
            less=registers[word&15]<registers[(word>>4)&15]
        elif not ext and word&0xff00==0x0c00:
            displacement=(word&255)-(256 if word&128 else 0)
            if less:following=pc+2*displacement
        elif not ext and word==0x0684:
            following=registers[4]
        else:raise ValueError(f'unsupported bootstrap instruction {word:#06x} at {pc:#x}')
        pc=following
    else:raise ValueError('bootstrap did not reach native reset')
    payload=image[len(original):len(original)+RESERVE]
    assert memory[EXT-BASE:EXT-BASE+RESERVE]==payload,'extension copy mismatch'
    assert memory[source-BASE:end-BASE]==bytes(end-source),'staging tail not cleared'
    assert memory[end-BASE:end-BASE+4]==canary,'cleanup wrote beyond staging tail'
    restored=[r for r in accesses.values()if reset<=int(r['first_address'],16)<reset+8]
    assert sum(r['count']*r['width']for r in restored)==8,'wrong reset restore extent'
    return {'scope':__doc__,'kernel_sha256':hashlib.sha256(image).hexdigest(),
            'result':'pass','instructions_executed':steps,'native_reset':hex(reset),
            'reset_alignment_mod4':reset%4,'accesses':list(accesses.values()),
            'checks':['all halfword/word accesses aligned','extension copied','reset restored exactly',
                      'staging cleared exactly','canary after staging preserved','no stack access']}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--kernel',type=Path,default=BUILD_DIR/(CANDIDATE_NAME+'.bin'))
    p.add_argument('--output',type=Path,default=BUILD_DIR/'bootstrap-alignment-validation.json')
    a=p.parse_args();image=a.kernel.read_bytes()
    try:report=check_bootstrap(image,config.SOURCE.read_bytes())
    except AlignmentFault as error:
        report={'kernel_sha256':hashlib.sha256(image).hexdigest(),'result':'alignment fault',
                'pc':hex(error.pc),'address':hex(error.address),'width':error.width}
        a.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
        raise SystemExit(str(error))
    a.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(f'PASS strict bootstrap alignment; {report["instructions_executed"]} instructions; {a.output}')


if __name__=='__main__':main()
