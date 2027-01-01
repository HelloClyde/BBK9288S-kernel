"""Whole-kernel C33 slot definitions for the one-based ROS object registries."""
import struct,subprocess,hashlib
from fixed_c_data_symbols import ELF32
from fixed_ram import SLOTS
BASE=0x22523d8
END=0x2252470
NAMES='''flag_set flag_clear flag_wait flag_reference mail_send mail_receive mail_reference tick_step
create_task create_mbf create_mpl create_mpf semaphore_signal semaphore_wait semaphore_reference
define_cyclic activate_cyclic define_alarm query_cyclic query_alarm start_task terminate_task priority
release_wait query_task suspend resume wakeup cancel_wakeup send_mbf receive_mbf query_mbf
get_mpl release_mpl get_mpf release_mpf ref_mpl ref_mpf'''.split()
ROOTS={'native_ros_'+n+('_root' if n!='tick_step' else ''):BASE+4*i for i,n in enumerate(NAMES)}
def require(condition,msg):
    if not condition:raise ValueError('ROS slot: '+msg)
BANKS = {'flag_set': 'init_records20',
 'flag_clear': 'init_records20',
 'flag_wait': 'init_records20',
 'flag_reference': 'init_records20',
 'mail_send': 'init_records12',
 'mail_receive': 'init_records12',
 'mail_reference': 'init_records12',
 'create_task': 'first_task',
 'create_mbf': 'init_records40',
 'create_mpl': 'init_pool_a',
 'create_mpf': 'init_pool_b',
 'semaphore_signal': 'semaphores',
 'semaphore_wait': 'semaphores',
 'semaphore_reference': 'semaphores',
 'define_cyclic': 'init_cyclic',
 'activate_cyclic': 'init_cyclic',
 'define_alarm': 'init_alarm',
 'query_cyclic': 'init_cyclic',
 'query_alarm': 'init_alarm',
 'start_task': 'first_task',
 'terminate_task': 'first_task',
 'priority': 'first_task',
 'release_wait': 'first_task',
 'query_task': 'first_task',
 'suspend': 'first_task',
 'resume': 'first_task',
 'wakeup': 'first_task',
 'cancel_wakeup': 'first_task',
 'send_mbf': 'init_records40',
 'receive_mbf': 'init_records40',
 'query_mbf': 'init_records40',
 'get_mpl': 'init_pool_a',
 'release_mpl': 'init_pool_a',
 'get_mpf': 'init_pool_b',
 'release_mpf': 'init_pool_b',
 'ref_mpl': 'init_pool_a',
 'ref_mpf': 'init_pool_b'}
FRAGMENT = 'C-ros-roots.bin'

def names(spec):
    require(len(ROOTS)==38 and len(BANKS)==37,'registry size')
    for key in ('imports','bindings'):
        require(not ROOTS.keys() & spec[key].keys(), 'registry aliases must not be imported')
    require(all(spec['fixed_RAM_objects'].get('native_ros_'+k) ==
                dict(address=hex(SLOTS['native_ros_'+k][0]),bytes=SLOTS['native_ros_'+k][1])
                for k in set(BANKS.values())), 'wrong RAM bank')
    return set(ROOTS)

def address(spec, symbol):
    # A standalone legacy fixture may describe only one original slot.
    expected=ROOTS[symbol]
    if 'fixed_RAM_objects' in spec:
        names(spec)
    else:
        require(int(spec['bindings'][symbol],0)==expected, 'legacy ROS address')
    return expected

def probe_layout():
    rows=[f' .ros_roots {BASE:#x} : SUBALIGN(2) {{']
    for n in NAMES:
        rows.append('   KEEP(*(.ros_root.'+n+'))')
        if n=='tick_step':rows.append('   KEEP(*(.ros_tick_padding))')
    rows.extend([' }',f' ASSERT(. == {END:#x}, "wrong ROS registry end")'])
    return '\n'.join(rows)+'\n'

def cut(text):
    marker='.incbin "original-body.bin", 2434008, 152\n'
    require(text.count(marker)==1,'expected one pre-runtime ROM block')
    return text.replace(marker,'')
def layout(text):
    marker=' .native_after_audio : { *(.native_after_audio) }'
    alias='native_tcb_base = 0x22523f8;'
    require(text.count(marker)==1 and text.count(alias)==1,'unknown ROM layout')
    text=text.replace(alias,'native_tcb_base = native_ros_create_task_root;')
    rules=[marker,' ASSERT(. == 0x22523d8, "wrong ROS root base")',' .ros_roots : SUBALIGN(2) {']
    for n in NAMES:
        rules.append('   KEEP(*(.ros_root.'+n+'))')
        if n=='tick_step':rules.append('   KEEP(*(.ros_tick_padding))')
    rules.extend([' }',' ASSERT(. == 0x2252470, "wrong ROS root end")'])
    return text.replace(marker,'\n'.join(rules))
def compile_data(src,out,clang):
    obj=out/'ros_roots.o'
    subprocess.run([str(clang),'--target=s1c33-none-elf','-Oz','-ffreestanding','-fno-builtin',
        '-fno-stack-protector','-I',str(src),'-c',str(src/'ros_roots.c'),'-o',str(obj)],check=True)
    return obj
def inspect(data):
    elf=ELF32(data)
    candidates=[i for i,r in enumerate(elf.sections) if r['name']=='.ros_roots']
    require(len(candidates)==1,'missing or duplicate table')
    idx,=candidates
    sec=elf.sections[idx]
    require((sec['type'],sec['flags'],sec['address'],sec['size'])==(1,2,BASE,END-BASE),'layout')
    payload=elf.payload(sec)
    require(struct.unpack_from('<HH',payload,28)==(1,0),'tick or padding')
    slots={ROOTS['native_ros_'+n+'_root']:'native_ros_'+bank for n,bank in BANKS.items()}
    expected={k:(a,2 if k=='native_ros_tick_step' else 4)for k,a in ROOTS.items()}
    expected['native_ros_tick_padding']=(0x22523f6,2)
    symbols={}
    for row in elf.symbols:
        key=row['name']
        if key in expected:
            require(key not in symbols and (row['type'],row['bind'],row['shndx'])==(1,1,idx),'C ownership '+key)
            symbols[key]=(row['value'],row['size'])
    require(expected==symbols,'slot symbols')
    byindex={(q['table'],q['index']):q for q in elf.symbols}
    refs={}
    for rel in elf.sections:
        if rel['type'] not in (4,9) or rel['info']!=idx:continue
        require(rel['type']==4 and rel['entsize']==12,'SHT_RELA')
        for pc,info,delta in struct.iter_unpack('<IIi',elf.payload(rel)):
            require(slots.get(pc) is not None and (info&255)==2,'unexpected registry slot')
            dest=byindex[rel['link'],info>>8]
            require(dest['name']==slots[pc],'registry bank mismatch')
            name=dest['name']
            require(name in SLOTS and dest['type']==1 and dest['bind']==1,'object symbol')
            addr,length=SLOTS[name]
            require((info&255)==2 and (dest['value'],dest['size'])==(addr,length) and -8*delta==length,'stride')
            require(0<dest['shndx']<len(elf.sections),'bank section index')
            bank=elf.sections[dest['shndx']]
            require((bank['name'],bank['address'],bank['size'],bank['type'])==('.bss.'+name,addr,length,8),'wrong bank extent')
            require(struct.unpack_from('<I',payload,pc-BASE)[0]==addr+delta and pc not in refs,'root bias')
            refs[pc]=dict(bank=name,stride=-delta,first=hex(addr),count=8)
    require(set(refs)==set(ROOTS.values())-{0x22523f4},'37 roots')
    require(len({row['bank']for row in refs.values()})==9,'nine banks')
    return payload,dict(size=END-BASE,tick_step=1,sha256=hashlib.sha256(elf.payload(sec)).hexdigest(),
                slots={n:refs[a] for n,a in ROOTS.items()if a in refs})


def verify(path,body,rebuilt):
    payload,report=inspect(path.read_bytes())
    require(payload==body[BASE-0x2000000:END-0x2000000]==rebuilt[BASE-0x2000000:END-0x2000000],'factory bytes')
    return report

def split(path):
    payload,report=inspect(path.read_bytes())
    path.with_name(FRAGMENT).write_bytes(payload)
    return dict(file=FRAGMENT,address=hex(BASE),bytes=len(payload),sha256=report['sha256'],pointers=len(report['slots']))

def compare(out,report,fragment):
    payload,other=inspect((out/'C/C-probe.elf').read_bytes())
    require(other==report and (out/'C'/FRAGMENT).read_bytes()==payload,'probe and full disagree')
    require(fragment==dict(file=FRAGMENT,address=hex(BASE),bytes=152,sha256=report['sha256'],pointers=37),'probe descriptor')
