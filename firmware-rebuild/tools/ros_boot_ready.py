# SPDX-License-Identifier: Apache-2.0
"""Offline census of the stock cold-boot tasks and their direct callers.

Bind the four bootstrap task PCs, priorities, stack tops, ready rings and
all linked direct calls to task creation, suspension and lifecycle APIs.
No application or computed calls, low-VMA overlays, asynchronous loop
bounds, corrupted state, or arbitrary task mutations are resolved here.
An idle entry and a nonempty eligible queue are distinct observations.
"""
import argparse
import gzip
import io
import json
import re
import struct
from pathlib import Path
from elftools.elf.elffile import ELFFile
import irq_stack_effect as irq

usb, ros, require, BASE = irq.usb, irq.ros, irq.require, irq.BASE
R = 'native_ros_'
BOOT = 'prepare_system_tasks'
START = 'native_system_StartTasks'
TASK = 0x231a310
HEAD = 0x2319e18
TASKS = {1: ('native_gui_task',6,0x2280280),
         5: ('native_audio_Worker',5,0x2286280),
         6: ('native_system_IdleTask',8,0x2283280),
         3: ('native_usb_task',7,0x2292280)}
SLOTS = {R+n: BASE+i for i,n in [
    (0xa7c,'sta_tsk'), (0xa80,'ext_tsk'), (0xa84,'ter_tsk'),
    (0xa90,'chg_pri'), (0xa94,'rot_rdq'), (0xa98,'rel_wai'),
    (0xaa0,'sus_tsk'), (0xaa4,'rsm_tsk'), (0xb3c,'vcre_tsk'),
    (0xb58,'sys_sta'), (0xb5c,'sys_ini')]}
USB = {('native_usb_disk',34): R+'rsm_tsk', ('native_usb_disk',116): R+'sus_tsk',
       ('native_launcher_usb_panel_proc',370): R+'sus_tsk',
       ('native_launcher_usb_panel_proc',402): R+'sus_tsk'}
ROOTS = dict(zip(('create_task','start_task','terminate_task','priority',
                  'release_wait','query_task','suspend','resume','wakeup','cancel_wakeup'),
                 [0x22523f8, *range(0x2252428, 0x225244c, 4)]))
RAM = {R+'first_task': (TASK,576), R+'ready_queues': (HEAD,64),
       R+'ready_sentinel': (HEAD+64,4), R+'current_task': (0x2319df8,4)}
WATCH = set(SLOTS) | {R+'task_clear_current', BOOT, START, 'native_usb_task_entry'}
WATCH.update(name for name,_,_ in TASKS.values())
INNER = {R+k:2 if k == 'sys_sta' else 16 for k in
         ('sys_sta','sta_tsk','ext_tsk','ter_tsk','chg_pri','rot_rdq','rel_wai',
          'task_clear_current','sus_tsk','rsm_tsk')}
WATCH.update(name+'_body' for name in INNER)
# Whole reviewed bodies after checking then masking CALL words. Lock task
# layout, status-bit operations and head manipulation, not just API names.
POLICY = {
    'sys_ini': ('c77e693fea834379c81eba3bd70973a6b78ae70fc3f4fa362273a888c02c42ad',
                {52:'loc_cpu'}),
    'vcre_tsk': ('f5263095cc14444c89c12b3c2db2000d96d326d8e71392cb36874c8ec7a0990d', {}),
    'sta_tsk_body': ('071b7a6fb346210b921237330fda0fa366d74b93beaea2e75d165235aca5384e',
                     {164:'queue_move',170:'schedule'}),
    'sus_tsk_body': ('70ed08ba443b869d88093be9df63324e3d2cbfdcab285a9738442aed536237b6', {}),
    'rsm_tsk_body': ('49202d4805643a4c8adc517485263d91f7de26502b82b855a11376a585c2318a',
                     {94:'schedule'}),
    'queue_move_body': ('47fd756bf90b97a585a54f872d07023b1e021f8c4b3114bc49bc69636b91e360', {}),
    'sys_sta_body': ('7fbcdc438893e8611e1403e9983b08fe4f6e2e80adf2e927d9cef222766a1b3e', {}),
    'schedule_select_body': ('caff3671216473533063390a878ed0c71e9019a574a8b9b1709d27604363a80f', {}),
}


def read32(body, address):
    return struct.unpack_from('<I', body, address-BASE)[0]


def boot(body, ops, rows):
    """Decode every instruction of prepare_system_tasks.

    R0..R3 survive ordinary calls. Track the saved GUI ID on the stack as
    well as register values. Unknown instructions or caller arguments fail.
    """
    start, exact, _, _ = usb.instruction(body, ops, rows, BOOT)
    end = start+rows[hex(start)]['bytes']
    im = irq.Image(body, BASE, start, end, ops)
    require(end == start+174, 'bootstrap extent')
    exact(0,0x203)
    exact(2,0x8401)
    exact(168,0x8001)
    exact(170,0x243)
    exact(172,0x640)
    expected = {4:('native_system_MaskInterrupts', []), 10:('native_usb_init', []),
                16:(R+'sys_ini', []), 162:(R+'sus_tsk',[3])}
    declarations = {}
    for off,(task,(entry,priority,top)) in zip((42,66,88,112),TASKS.items()):
        pc = usb.named(rows,entry)
        expected[off] = (R+'vcre_tsk',[task,pc,priority,top])
        declarations[task] = dict(entry=entry, pc=hex(pc), priority=priority, top=hex(top),
                                  tcb=hex(TASK+(task-1)*72), queue=hex(HEAD+(priority-1)*8))
    for off,task in zip((124,134,144,154),(5,1,3,6)):
        expected[off] = (R+'sta_tsk',[task,0])
    reg, actual, calls = {}, {}, []
    pc = start+4
    while pc < start+168:
        ins = im.decode(pc)
        off = pc-start
        if off in expected:
            name, argv = expected[off]
            require(ins.relative and ins.base == 'call' and not ins.delayed and
                    ins.target == usb.named(rows,name) and ins.end == pc+6,
                    'task call '+str(off))
            args = [reg.get(r) for r in range(6,6+len(argv))]
            require(args == argv, ('task arguments', off, name, args))
            calls.append(dict(at=hex(pc), offset=off, name=name, arguments=args))
            actual[off] = name
            for r in range(4,16):
                reg.pop(r,None)
        else:
            require(ins.word & 0xfc00 == 0x6c00 or
                    (not ins.ext and (ins.word & 0xff00 == 0x2e00 or ins.word in (0x5006,0x5c06))),
                    ('task setup instruction',off))
            usb.fs.transfer(ins, reg, {})
        pc = ins.end
    require(pc == start+168 and actual == {k:v[0] for k,v in expected.items()}, 'scheduled entries')
    _, exact, _, call = usb.instruction(body, ops, rows, START)
    call(0, BOOT)
    call(6, 'native_system_UnmaskInterrupts')
    call(12, R+'sys_sta')
    exact(18,0x640)
    usb.registration(body,ops,rows)
    return declarations,calls


def policy(body, ops, rows):
    for suffix,(digest,calls) in POLICY.items():
        pc, _, _, call = usb.instruction(body, ops, rows, R+suffix)
        code = bytearray(body[pc-BASE:pc-BASE+rows[hex(pc)]['bytes']])
        for off, target in calls.items():
            call(off,R+target)
            code[off:off+6] = bytes(6)
        require(ros.sha(bytes(code)) == digest, 'task policy '+suffix)
    _, exact, literal, _ = usb.instruction(body, ops, rows, R+'sys_ini')
    literal(70,10,HEAD)
    literal(96,10,HEAD+64)
    exact(102,0x6ffb)
    exact(104,0x3cab)
    _, exact, literal, _ = usb.instruction(body, ops, rows, R+'schedule_select_body')
    literal(14,11,HEAD)
    exact(30,0x708c)  # suspended bit in the TCB status byte
    exact(46,0x6bfa)  # scan terminates at the stop word
    exact(50,0x6c04)
    pc, exact, _, call = usb.instruction(body, ops, rows, R+'schedule_select')
    call(0,R+'schedule_select_body')
    exact(6,0x6804)
    require(exact(8,0x1a04).target == pc+16, 'runnable task selected')
    exact(10,0x6d00)
    exact(12,0xa000)
    require(exact(14,0x1e00).target == pc+14, 'scheduler standby loop')
    idle, exact, _, call = usb.instruction(body, ops, rows, TASKS[6][0])
    require(rows[hex(idle)]['bytes'] == 30 and rows[hex(idle)]['peak'] == 4,
            'idle loop extent or call cost')
    for off in (*range(0,10,2), *range(16,28,2)):
        exact(off,0)
    call(10,irq.stack.iram_idle.NAME)
    require(exact(28,0x1ef2).target == idle, 'idle loop back edge')
    return dict(service=irq.stack.iram_idle.NAME, loop=hex(idle), stack=4,
                other_scheduler_loop=hex(pc+14), bodies=len(POLICY))


def edges(body, ops, rows, calls):
    """Review every direct reference, including low-level CPU shims.

    Check that no branch in either USB caller can skip its load of ID 3
    and jump into the call itself. This does not cover computed addresses.
    """
    want = {(k,off):n for (k,off),n in USB.items()}
    want.update({('native_system_ResetEntry_body',42):START,(START,0):BOOT,
                 (START,12):R+'sys_sta', ('native_usb_task_entry',18):'native_usb_task'})
    want.update({(k,off):k+'_body' for k,off in INNER.items()})
    want.update({(BOOT,c['offset']):c['name'] for c in calls if c['name'] in WATCH})
    data = {(BOOT,off):task[0] for off,task in zip((26,50,72,96),TASKS.values())}
    starts = {usb.named(rows,n):n for n in WATCH}
    slots = {pc:'API slot '+k for k,pc in SLOTS.items()}
    addresses = {**starts, **slots}
    require(len(addresses) == len(WATCH)+len(SLOTS), 'duplicate task entry or slot')
    covered = 0
    incoming = {}
    for (proc,off),fn in USB.items():
        a, exact, _, call = usb.instruction(body, ops, rows, proc)
        exact(off-2,0x6c36)
        call(off,fn)
        incoming[a+off] = proc
    refs = {}
    for key,row in rows.items():
        p = int(key,0)
        if p < BASE:
            continue
        start,stop = p,p+row['bytes']
        im = irq.Image(body, BASE, start, stop, ops)
        while p < stop:
            ins = im.decode(p)
            at = (row['name'],p-start)
            if ins.relative:
                require(ins.target not in incoming,'branch skips USB task constant')
                if ins.target in addresses and at != (TASKS[6][0],28):
                    require(ins.base == 'call' and not ins.delayed and ins.end == p+6 and
                            want.pop(at,None) == addresses[ins.target], ('lifecycle call', at))
                    refs[p] = (7,ins.target)
            elif len(ins.ext) == 2 and ins.word & 0xfc00 == 0x6c00:
                val = usb.fs.immediate(ins)
                if val in addresses:
                    require(data.pop(at,None) == addresses[val], ('lifecycle literal', at))
                    refs[p] = (3,val)
            p = ins.end
            covered += 1
        require(p == stop, 'unaligned function')
    require(not want and not data and len(refs) == 32, ('missing task reference',want,data))
    return refs, starts, covered


def verify_elf(elf, body, spec, heads, refs):
    """Cross-check instruction census, ROM table and fixed RAM against ELF."""
    obj = ELFFile(io.BytesIO(elf.read_bytes()))
    tab = obj.get_section_by_name('.symtab')
    st = obj.get_section(tab['sh_link']).data()
    symbols = [(st[k:st.index(b'\0',k)].decode(),value,size,index)
               for k,value,size,_,_,index in struct.iter_unpack('<IIIBBH',tab.data())]
    roots = {v:R+k+'_root' for k,v in ROOTS.items()}
    funcs = {n:pc for pc,n in heads.items()}
    wanted = set(RAM) | set(roots.values()) | WATCH
    checked = set()
    for name,addr,size,index in symbols:
        if name not in wanted:
            continue
        require(name not in checked, 'ambiguous '+name)
        checked.add(name)
        if name in WATCH:
            require(addr == funcs[name] and size > 0 and obj.get_section(index)['sh_flags'] & 4,
                    'entry '+name)
        elif name in RAM:
            sec = obj.get_section(index)
            require((addr,size) == RAM[name] and sec['sh_type'] == 'SHT_NOBITS' and
                    sec['sh_flags'] & 3 == 3 and sec['sh_addr'] <= addr and
                    addr+size <= sec['sh_addr']+sec['sh_size'] and
                    spec['fixed_RAM_objects'][name] == dict(address=hex(addr),bytes=size),
                    'task storage '+name)
        else:
            require(roots[addr] == name and size == 4 and obj.get_section(index).name == '.ros_roots',
                    'task data table '+name)
    require(checked == wanted, 'incomplete symbol set')
    for name,addr in funcs.items():
        expected = [SLOTS[name]] if name in SLOTS else []
        found = [BASE+m.start() for m in re.finditer(re.escape(struct.pack('<I',addr)),body)
                 if not m.start()%2]
        require(found == expected, ('unexplained task PC data',name,found))
    entries = {v:k for k,v in SLOTS.items()}
    pending = dict(refs)
    for section in obj.iter_sections():
        if section['sh_type'] != 'SHT_RELA':
            continue
        require(obj.get_section(section['sh_link']).name == '.symtab', 'unexpected symbol source')
        target = obj.get_section(section['sh_info'])
        if not target['sh_flags'] & 2:
            continue
        rel = {p:(info&255,info>>8,x) for p,info,x in struct.iter_unpack('<IIi',section.data())}
        require(len(rel)*12 == section['sh_size'], 'duplicate relocation')
        for p,(kind,num,d) in rel.items():
            name,addr,_,_ = symbols[num]
            if p in roots:
                require(kind == 2 and name == R+'first_task' and d == -72 and
                        target.name == '.ros_roots' and read32(body,p) == TASK-72,
                        'ROS task root pointer')
                del roots[p]
                continue
            if p in entries:
                require(kind == 2 and name == entries[p] and d == 0 and
                        target.name == '.native_api_ros' and read32(body,p) == addr,
                        'lifecycle API slot')
                del entries[p]
                continue
            if name not in WATCH and addr+d not in heads:
                continue
            first = 7 if kind in (7,8,9) else 3
            loc = p-2*(kind-first)
            require(kind in (3,4,5,7,8,9) and refs.get(loc) == (first,addr+d)
                    and all(rel.get(loc+j*2) == (first+j,num,d) for j in range(3))
                    and target['sh_flags'] & 4 and target['sh_addr'] <= loc and
                    loc+6 <= target['sh_addr']+target['sh_size'], ('unknown task reference',name,hex(p)))
            if loc == p:
                require(loc in pending, 'repeated task call')
                del pending[loc]
    require(not roots and not entries and not pending, 'incomplete task relocation coverage')


def analyze(elf, kernel, profile, opcodes):
    graph = irq.stack.analyze(elf, kernel, profile, opcodes)
    rows = graph['functions']
    body = kernel.read_bytes()[64:]
    ops = json.loads(gzip.decompress(opcodes.read_bytes()))['entries']
    spec = json.loads(profile.read_bytes())
    tasks,calls = boot(body,ops,rows)
    idle = policy(body,ops,rows)
    refs,heads,total = edges(body,ops,rows,calls)
    verify_elf(elf,body,spec,heads,refs)
    links = {hex(at):dict(kind='CALL' if k == 7 else 'PC', provider=heads[value])
             for at,(k,value) in sorted(refs.items())}
    tools = {**graph['tools'], **{p.name:ros.digest(p) for p in
             (Path(__file__),Path(irq.__file__),Path(usb.__file__),Path(usb.fs.__file__))}}
    return dict(result='SCOPED_ROS_BOOT_READY',ELF=graph['ELF'],kernel=graph['kernel'],
                source_profile=graph['source_profile'],instructions=graph['instructions'],
                tools=tools,tasks=tasks,boot_calls=calls,create=list(TASKS),start=[5,1,3,6],
                suspension_targets=[3],suspension_sites=4,resume_sites=1,
                references=links,slots=SLOTS,task_roots=ROOTS,decoded=total,idle=idle,
                arbitrary_indirect_calls_resolved=False,all_task_lifetimes_proven=False,
                whole_system_stack_bound_proven=False,scope=__doc__)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('elf','kernel','profile','opcodes','out'):
        parser.add_argument('--'+key,type=Path,required=True)
    a = parser.parse_args()
    result = analyze(a.elf,a.kernel,a.profile,a.opcodes)
    with a.out.open('x',encoding='utf8') as fp:
        json.dump(result,fp,sort_keys=True,indent=2)
    print(result['result'],result['create'],result['start'])

