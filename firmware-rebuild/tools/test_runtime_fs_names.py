"""Complete directory-name matching, OEM/UCS2 and 8.3 presentation closure.

The driver owns three stopped guests, immutable input/module loading and
transport. This component reserves old C entry breakpoints and scratch RAM
0x2760000..0x2767000. Complete-domain extra also reserves 0x27b0000..0x27b0020
for an actual compiled C indirect caller. It never redirects a callee PC or
substitutes an algorithm result. No filesystem, sector or device fixture.
"""
from pathlib import Path
import collections,hashlib,json,random,struct,subprocess
from test_c_recovery import ROOT,config,STACK,STOP

BASE=0x2760000
SIZE=0x3000
PATTERN=BASE+0x100
NAME=BASE+0x500
OUTPUT=BASE+0x1000
SECOND=BASE+0x1800
BATCH_OUT=BASE+0x3000
BATCH=0x27b0000
VOID={'native_fs_short_name_to_text','native_fs_name_to_oem','native_fs_oem_pair','native_fs_ucs_pair'}
FAMILY_FUNCTIONS=('native_fs_name_match', 'native_fs_short_name_to_text', 'native_fs_name_to_oem', 'native_fs_oem_to_ucs', 'native_fs_ucs_to_oem', 'native_fs_oem_pair', 'native_fs_oem_pair_high', 'native_fs_oem_pair_low', 'native_fs_ucs_pair', 'native_fs_ucs_pair_first', 'native_fs_ucs_pair_second', 'native_fs_name_ascii_equal')
VOID_CONTRACTS=tuple(sorted(VOID))
EXTRA_EXERCISES=('exercise_complete_mapping',)
EXPECTED_COUNTS={'exercise':{'cases':1721,'function_calls':1721},'exercise_complete_mapping':{'cases':32,'function_calls':131072}}

def u16s(values):return b''.join(struct.pack('<H',x)for x in values)+b'\0\0\0\0'

class ReservedRemote:
    """Track only this component's breakpoint changes; unwind partial setup."""
    def __init__(self,remote):self.remote=remote;self.installed=set()
    def __getattr__(self,name):return getattr(self.remote,name)
    def command(self,text):
        result=self.remote.command(text)
        if result=='OK'and text.startswith(('Z0,','z0,')):
            at=int(text.split(',')[1],16)
            if text.startswith('Z0,'):self.installed.add(at)
            else:self.installed.discard(at)
        return result
    def close(self):
        for at in tuple(self.installed):
            assert self.remote.command(f'z0,{at:x},2')=='OK'
            self.installed.remove(at)

class NameGuestAdapter:
    """Explicit local receiver, no mutation of caller guest or OracleGuest."""
    def __init__(self,guest,negative,void_entries):
        self.remote=ReservedRemote(guest.remote);self.negative=set(negative)
        self.void_entries=set(void_entries);self.observations=[];self.context=''
        try:
            for at in self.negative:assert self.remote.command(f'Z0,{at:x},2')=='OK'
        except Exception:
            self.remote.close();raise
    def close(self):self.remote.close()
    def run(self,address,args,observe=None):
            r=self.remote;before=[0x13579bdf^i*0x01010101 for i in range(21)]
            before[6:10]=list(args[:4])+[0]*(4-len(args[:4]));before[15]=0;before[16]=address;before[17]=0;before[18]=STACK
            r.write(STACK,struct.pack('<I',STOP));r.setregs(before)
            if observe:assert r.command(f'Z0,{observe:x},2')=='OK'
            pending=None
            for _ in range(16):
                assert r.command('c').startswith(('T05','S05'))
                after=r.regs();pc=after[16]
                if pc in self.negative:raise AssertionError('old recovered provider executed '+hex(pc))
                if observe and pc==observe:
                    assert r.command(f'z0,{pc:x},2')=='OK'
                    ret=struct.unpack('<I',r.read(after[18],4))[0]
                    pending={'context':self.context,'entry':hex(pc),'entry_registers':after,
                        'actual_stack_return_PC':hex(ret),'entry_SP':after[18]}
                    assert r.command(f'Z0,{ret:x},2')=='OK';observe=None;continue
                if pending and pc==int(pending['actual_stack_return_PC'],16):
                    assert after[:4]==pending['entry_registers'][:4]and after[15]==0
                    assert after[18]==pending['entry_SP']+4
                    assert r.command(f'z0,{pc:x},2')=='OK'
                    pending['return_registers']=after;self.observations.append(pending);pending=None;continue
                assert pc==STOP,('unexpected name-service stop',hex(pc))
                assert pending is None
                break
            else:raise AssertionError('name-service observation stop budget')
            assert after[:4]==before[:4]and after[15]==0 and after[18]==STACK+4,'C33 callee-save/SP mismatch'
            self.last_regs=after
            return None if address in self.void_entries else after[4]

def _exercise(guests,lookup,out,codec_domain=True,case_limit=None):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    rng=random.Random(9288374);records=[];counts=collections.Counter();sequences=[]
    def one(name,args,label,writes=(),reset=True):
        if case_limit is not None and len(records)>=case_limit:return
        if reset:
            arena=bytearray(rng.getrandbits(8)for _ in range(SIZE))
            arena[PATTERN-BASE-4:PATTERN-BASE]=b'~~~~'
            for at,value in writes:arena[at-BASE:at-BASE+len(value)]=value
            for g in guests:g.remote.write(BASE,arena)
        else:
            for g in guests:
                for at,value in writes:g.remote.write(at,value)
        results=[]
        for i,g in enumerate(guests):
            g.context=label;result=g.run(lookup[i][name],[x&0xffffffff for x in args])
            results.append({'return':result,'memory':g.remote.read(BASE,SIZE).hex()})
        if results[1:]!=[results[0]]*2:
            differences=[]
            for i in [1,2]:
                if results[0]['return']!=results[i]['return']:differences.append({'impl':i,'return_factory':results[0]['return'],'return_C':results[i]['return']})
                a,b=map(bytes.fromhex,[results[0]['memory'],results[i]['memory']])
                differences.extend({'impl':i,'address':hex(BASE+j),'factory':a[j],'C':b[j]}for j in range(SIZE)if a[j]!=b[j])
            (out/'first-difference.json').write_text(json.dumps({'name':name,'label':label,'args':args,
                'writes':[(hex(a),v.hex())for a,v in writes],'diff':differences[:80],'results':results},indent=2)+'\n')
            raise AssertionError(name+' '+label+' '+str(differences[:5]))
        counts[name]+=1;records.append({'function':name,'label':label,'args':args,'return':results[0]['return'],
            'digest':hashlib.sha256(json.dumps(results[0],sort_keys=True).encode()).hexdigest()})
        if len(records)%200==0:print('FS name-service direct three-way PASS',len(records),flush=True)
    # All 16-bit code units are a complete two-converter domain, not a random
    # Cartesian product. A real compiled C CALL-register loop invokes bodies.
    codec_records=[]
    if codec_domain:
        for name in ['native_fs_oem_to_ucs','native_fs_ucs_to_oem']:
            for first in range(0,65536,4096):
                values=[]
                for i,g in enumerate(guests):
                    g.context='real C scalar batch '+name+' '+str(first)
                    g.remote.write(BATCH_OUT,b'\xa5'*(4096*4))
                    g.run(BATCH,[lookup[i][name],first,4096,BATCH_OUT],observe=lookup[i][name]if first==0 else None)
                    values.append(g.remote.read(BATCH_OUT,4096*4))
                assert values[1:]==[values[0]]*2,(name,first,'complete mapping domain differs')
                codec_records.append({'function':name,'first':first,'count':4096,
                    'values':values[0].hex(),'digest':hashlib.sha256(values[0]).hexdigest()})
                print('Complete native/C name mapping domain PASS',name,first+4096,flush=True)
    for name in ['native_fs_oem_to_ucs','native_fs_ucs_to_oem']:
        for value in [0,1,0x7f,0x80,0x81,0x100,0xa1a1,0xd0d6,0x4e2d,0xffff,
                      0x10000,0x10041,0x10080,0x1d0d6,0x80000000,0xffffffff]:
            one(name,[value],f'scalar-raw-word-{value:x}')
    for left,right in [(0,0),(0x61,0x41),(0x7a,0x5a),(0x60,0x40),(0x80,0x80),(0xff,0xff),
            (0x10061,0xffffff41),(0xffffffff,0xff),(0x41,0x42)]:
        one('native_fs_name_ascii_equal',[left,right],f'ascii-raw-{left:x}-{right:x}')
    pairs=[(0,0),(0x41,0),(0x80,0),(0x81,0x40),(0xfe,0x7e),(0x81,0x80),(0xfe,0xfe),
           (0xd6,0xd0),(0x2d,0x4e),(0xff,0xff),(0x100d6,0xffffffd0)]
    for first,second in pairs:
        for name in ['native_fs_oem_pair_high','native_fs_oem_pair_low',
                     'native_fs_ucs_pair_first','native_fs_ucs_pair_second']:
            one(name,[first,second],f'byte-accessor-{name}-{first:x}-{second:x}')
        for name in ['native_fs_oem_pair','native_fs_ucs_pair']:
            for a,b in [(OUTPUT,OUTPUT+1),(OUTPUT,OUTPUT),(OUTPUT+1,OUTPUT),
                        (NAME,NAME+1),(NAME+1,NAME)]:
                one(name,[first,second,a,b],f'pair-output-alias-{name}-{first:x}-{second:x}-{a:x}-{b:x}')
    entries=[b'FILE    TXT',b'NAME       ',b'        TXT',b'           ',b'ABCDEFGHXYZ',
             b'A.B     C D',b'\x05ABC    BIN',b'\xe5ABC    BIN',b'A\0BC    T\0T']
    for entry in entries:
        for offset in [None,-1,0,1,4,8]:
            dest=OUTPUT if offset is None else NAME+offset
            one('native_fs_short_name_to_text',[NAME,dest],f'short-entry-{entry.hex()}-{offset}',
                [(NAME,entry+b'\0'*8)])
    narrow=[b'',b'a',b'ABC.txt',b'\x80x',b'\xd6\xd0.txt',b'\x81\x40',b'.hidden']
    wide=[[0],[0x41],[0x80],[0x81],[0x100],[0x4e2d,0x6587,0x2e,0x54,0x58,0x54],
          [0xd800,0xdc00],[0xffff],[0x41,0x4e2d,0x42]]
    for raw in narrow:
        for mode in [0,0x100]:
            for offset in [None,-4,-1,0]:
                dest=OUTPUT if offset is None else NAME+offset
                one('native_fs_name_to_oem',[NAME,dest,mode],f'narrow-display-{raw.hex()}-{mode}-{offset}',
                    [(NAME,raw+b'\0'*4)])
    for units in wide:
        for mode in [1,2,0x80,0xffffff01]:
            for offset in [None,-4,-1,0]:
                dest=OUTPUT if offset is None else NAME+offset
                one('native_fs_name_to_oem',[NAME,dest,mode],f'wide-display-{units}-{mode:x}-{offset}',
                    [(NAME,u16s(units))])
    patterns=[b'',b'*',b'**',b'?',b'??',b'a',b'A',b'a*',b'*a',b'a?',b'?a',b'*.',
        b'*.*',b'.*',b'*.txt',b'a.*',b'a.b',b'*.b',b'*a*',b'a??',b'*?x',b'ab*cd',
        b'a*b*c',b'foo.bar',b'*.**tail',b'*..',b'?*',b'*?',b'a.txt',b'foo.*.txt']
    names=[b'',b'a',b'A',b'ab',b'b',b'a.',b'a.b',b'a.txt',b'a.txtextra',b'foo.bar',
        b'foo.bar.txt',b'file',b'file.txt',b'.hidden',b'..',b'a..b',b'abzzcd',b'acbd',b'xxxx']
    for mode in [0,1]:
        for pattern in patterns:
            for name in names:
                encoded=name+b'\0'*4 if mode==0 else u16s(list(name))
                one('native_fs_name_match',[PATTERN,NAME,mode],f'match-{mode}-{pattern.hex()}-{name.hex()}',
                    [(PATTERN,pattern+b'\0'*4),(NAME,encoded)])
    for pattern in [b'\xd6\xd0*',b'?*.txt',b'*\xd6\xd0*',b'\x80?',b'.*',b'*.txt',b'a.txt']:
        for units in [[0x4e2d],[0x4e2d,0x2e,0x74,0x78,0x74],[0x80,0x41],[0x100],
                      [0x61,0x2e,0x74,0x78,0x74,0x78,0x78],[0xd800,0xdc00]]:
            for mode in [1,0x80,0xffffff01]:
                one('native_fs_name_match',[PATTERN,NAME,mode],f'wide-raw-match-{pattern.hex()}-{units}-{mode:x}',
                    [(PATTERN,pattern+b'\0'*4),(NAME,u16s(units))])
    # Actual coupled name conversion/filter sequences, retaining intermediate RAM.
    one('native_fs_short_name_to_text',[NAME,OUTPUT],'sequence-short-name',[(NAME,b'FILE    TXT')])
    one('native_fs_name_to_oem',[OUTPUT,SECOND,0],'sequence-short-display',reset=False)
    one('native_fs_name_match',[PATTERN,SECOND,0],'sequence-short-filter',[(PATTERN,b'*.txt\0\0')],reset=False)
    one('native_fs_name_to_oem',[NAME,OUTPUT,1],'sequence-LFN-display',[(NAME,u16s([0x4e2d,0x6587,46,84,88,84]))])
    one('native_fs_name_match',[PATTERN,NAME,1],'sequence-LFN-wide-filter',[(PATTERN,b'*.txt\0\0')],reset=False)
    one('native_fs_name_match',[PATTERN,OUTPUT,0],'sequence-LFN-OEM-filter',reset=False)
    return {'case_count':len(records),'per_function':dict(counts),'cases':records,
        'complete_mapping_domain_records':codec_records,'complete_mapping_domain_calls_per_guest':131072 if codec_domain else 0,
        'scope':{'complete_name_service_closure':True,'all_RAM_and_defined_returns_equal':True,
            'normal_R0_R3_R15_SP_checked':True,'ordinary_CCR_and_volatile_registers_not_public':True,
            'actual_real_C_batch_CALL_register_caller':codec_domain,'no_algorithm_return_stubs_or_PC_transfer':True,
            'only_typed_immutable_NLS_data_dependencies':True,'callbacks_or_device_fixtures':False,
            'LFN_entry_sequence_FAT_FindFirst_Next_cache_sector_DMA_SD_NAND_not_claimed':True}}

def build_batch(out):
    """Build the audited real CALL-register caller with the pinned toolchain."""
    d=Path(out)/'actual-C-batch-caller';d.mkdir(parents=True,exist_ok=True)
    source=Path(__file__).resolve().parent/'fixtures/name_batch_probe.c'
    assert source.is_file(), 'install tools/fixtures/name_batch_probe.c'
    obj=d/'name_batch.o';elf=d/'name_batch.elf';binary=d/'name_batch.bin';script=d/'name_batch.ld'
    subprocess.run([str(config.TOOLCHAIN/'clang.exe'),'--target=s1c33-none-elf','-Oz',
        '-ffreestanding','-fno-builtin','-fno-stack-protector','-c',str(source),'-o',str(obj)],check=True)
    script.write_text('ENTRY(name_batch)\nSECTIONS { . = 0x27b0000; .name_batch : { *(.name_batch) } .text : { *(.text*) *(.rodata*) } /DISCARD/ : { *(.comment*) *(.note*) *(.llvm_addrsig) } }\n')
    subprocess.run([str(config.TOOLCHAIN/'ld.lld.exe'),'-T',str(script),str(obj),'-o',str(elf)],check=True)
    subprocess.run([str(config.TOOLCHAIN/'llvm-objcopy.exe'),'-O','binary',str(elf),str(binary)],check=True)
    body=binary.read_bytes()
    expected=[0x0203,0x2e90,0x2e81,0x2e72,0x2e63,0x6801,0x1807,0x0703,0x2e26,0x3d04,0x6012,0x1ffa,0x6411,0x0243,0x0640]
    assert body==struct.pack('<15H',*expected), 'actual indirect-C caller machine ABI changed'
    return body

def _mapping_metadata(chunks):
    for record in chunks:
        record['label']='complete-mapping-'+record['function']+'-'+str(record['first'])+'-'+str(record['count'])

def _run_component(guests,lookup,out,domain):
    assert len(guests)==len(lookup)==3
    for i in [1,2]:
        assert all(n in lookup[i]and lookup[i][n]!=lookup[0][n]for n in FAMILY_FUNCTIONS), 'complete C name closure required'
    adapters=[]
    try:
        for i,g in enumerate(guests):
            guards={old for n,old in lookup[0].items()if i and n in lookup[i]and lookup[i][n]!=old and lookup[i][n]>=0x2396000}
            if i:assert {lookup[0][n]for n in FAMILY_FUNCTIONS}<=guards
            adapters.append(NameGuestAdapter(g,guards,{BATCH}|{lookup[i][n]for n in VOID}))
        if domain:
            body=build_batch(out)
            for g in adapters:g.remote.write(BATCH,body)
        result=_exercise(adapters,lookup,out,codec_domain=domain,case_limit=0 if domain else None)
        chunks=result.pop('complete_mapping_domain_records')
        if domain:
            assert len(chunks)==32
            _mapping_metadata(chunks)
            result['cases']=chunks;result['case_count']=len(chunks)
            result['per_function']={'native_fs_oem_to_ucs':65536,'native_fs_ucs_to_oem':65536}
        result['function_calls']=sum(result['per_function'].values())
        result['real_batch_entry_return_observations']=[g.observations for g in adapters]
        result['scope'].update({'caller_owns_guests_loading_and_transport':True,
            'explicit_local_adapter_no_guest_or_OracleGuest_monkeypatch':True,
            'breakpoints_restored_after_success_or_exception':True,
            'caller_must_reserve_old_entry_and_scratch_breakpoints':True,
            'domain_32_records_cover_131072_real_C_body_calls_per_guest':domain,
            'all_domain_individual_register_traces_claimed':False})
        expected=EXPECTED_COUNTS['exercise_complete_mapping'if domain else'exercise']
        assert result['case_count']==expected['cases']and result['function_calls']==expected['function_calls']
        return result
    finally:
        for g in adapters:g.close()

def exercise(guests,lookup,out):return _run_component(guests,lookup,out,False)
def exercise_complete_mapping(guests,lookup,out):return _run_component(guests,lookup,out,True)
