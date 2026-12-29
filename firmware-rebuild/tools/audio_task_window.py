# SPDX-License-Identifier: Apache-2.0
"""Compare audio stack requirements with observed boot addresses.

This is conditional sizing, not a reservation. vcre_tsk accepts a top and
no byte count. A different task top below that address is a landmark only.
Require the firmware-installed codec, NAND and IRQ tables, valid normal
arguments and unchanged state throughout each analyzed operation. Ordinary
playback excludes MIX and client callbacks. Built-in MIX assumes successful
MOpen, stream type 7 and its own request and completion callbacks only.
Do not infer task ownership, IRQ nesting safety, callback depth, DMA bounds
or a whole-system stack bound. The separate ROS interrupt bank has its own SP.
"""
import argparse
import gzip
import io
import json
import struct
from pathlib import Path
from hashlib import sha256
from elftools.elf.elffile import ELFFile
import audio_stack as audio
import audio_mixer_stack as mixer
import irq_stack_effect as irq
import typed_timer_vectors
from audio_stack import Image, fetch, fs, image_bytes, require

if not __debug__:
    raise RuntimeError("requires assertions")

IDLE = 0x2283280
TOP = 0x2286280
FRAME = 80
SETUP = "prepare_system_tasks"
CREATE = "native_ros_vcre_tsk"
START = "native_ros_sta_tsk"
INIT = "native_runtime_initialize"
HEAP = "native_heap_init"
SELECT = "native_ros_schedule_select"
TASKS = (
    (1, "native_gui_task",         6, 0x2280280, 0x1a, 0x20, 0x2a),
    (5, "native_audio_Worker",     5, TOP,       0x32, 0x38, 0x42),
    (6, "native_system_IdleTask",  8, IDLE,      0x48, 0x50, 0x58),
    (3, "native_usb_task",         7, 0x2292280, 0x60, 0x68, 0x70),
)

# Hash ordinary instructions, including the arguments not subject to
# relocation. Only mask the call and task PC instructions after checking
# opcode, length, register and the actual target in the same linked ELF.
FUNCTIONS = {
    CREATE: ("f5263095cc14444c89c12b3c2db2000d96d326d8e71392cb36874c8ec7a0990d", {}),
    START: ("d7842be92c535718b429e0fcdd5e9bc428f7e7c2d65f248aedea29dc9378b068",
            {0x10: START+"_body"}),
    START+"_body": ("071b7a6fb346210b921237330fda0fa366d74b93beaea2e75d165235aca5384e",
                    {0xa4: "native_ros_queue_move", 0xaa: "native_ros_schedule"}),
    HEAP: ("c1cb1c82f8160d31cac882b68d8a5780ea689c0bd9b466ab2a24c5fe40c334a7", {}),
    INIT: ("bb7abf8d1b93660ab6fe903c0ac490984d595ce89f5b7e390728dc28cd94a29f", {0x66: HEAP}),
    SELECT: ("17d1d01ae18869843612c8281eeb67305384fed740b55a03d4f7e3467b134023",
             {0: SELECT+"_body"}),
    SETUP: ("1c4f2916eac13bb34a25ec0af74d8f44cdcb8afef7274906287e709e438e1317",
            {4: "native_system_MaskInterrupts", 10: "native_usb_init", 16: "native_ros_sys_ini",
             0x2a: CREATE, 0x42: CREATE, 0x58: CREATE, 0x70: CREATE,
             0x7c: START, 0x86: START, 0x90: START, 0x9a: START, 0xa2: "native_ros_sus_tsk"}),
    "native_ros_sys_sta": ("5600cf339c93bd2dfbb1afdd79e24d892af8c994a5bd422159e038ec0762cebc",
                           {2: "native_ros_sys_sta_body", 8: SELECT}),
    "native_system_StartTasks": ("35d4f204c64cbb3ecf677b710b63a9e7007095451abb264d3ac7cb7829be06db",
                                 {0: SETUP, 6: "native_system_UnmaskInterrupts", 12: "native_ros_sys_sta"}),
    "native_system_ResetEntry_body": (
        "99ba8c62f864728fda3efd5408e1881def1ecfe8914e05648876fc0356d6ed57",
        {0: "disable_boot_sources", 18: "native_system_CopyBootstrap",
         24: "native_runtime_initialize_data", 30: "native_system_ResetConsoleInput",
         36: INIT, 42: "native_system_StartTasks", 48: "native_runtime_StopForever"}),
}


def startup(elf, body, ops):
    sy = elf.get_section_by_name(".symtab")

    def address(n):
        return fetch(elf, sy, n)[1]

    def literal(off, reg):
        i = im.decode(pc + off)
        require(i.end == pc + off + 6 and i.word & 0xfc0f == 0x6c00 + reg, "startup LD.W")
        return fs.immediate(i)

    tasks, guards = {}, {}
    for name, (guard, targets) in FUNCTIONS.items():
        section, pc, size = fetch(elf, sy, name)
        raw = bytearray(image_bytes(body, pc, pc + size))
        pos = pc - section["sh_addr"]
        require(section["sh_flags"] & 6 == 6 and raw == section.data()[pos:pos + size], name)
        im = Image(body, audio.stack.BASE, pc, pc + size, ops)
        for off, callee in targets.items():
            call = im.decode(pc + off)
            require(call.end == pc + off + 6 and call.base == "call" and
                    call.target == address(callee), name+" to "+callee)
            typed_timer_vectors.call(call, address(callee))
            raw[off:off + 6] = bytes(6)
        if name == SETUP:
            for task, entry, pri, top, ptr, sp, call in TASKS:
                require(literal(ptr, 7) == address(entry) and literal(sp, 9) == top, entry)
                raw[ptr:ptr + 6] = bytes(6)
                tasks[task] = dict(top=hex(top), initial_frame=hex(top-FRAME),
                                   entry=hex(address(entry)), priority=pri, site=hex(pc+call))
        if name == INIT:
            first, last = literal(0x42, 6), literal(0x48, 7)
            require((first, last) == (0x23fffff, 0x26fffff), "initial heap bounds")
        guards[name] = sha256(raw).hexdigest()
        require(guards[name] == guard, "startup code changed "+name)
    for n in ("native_ros_create_task_root", "native_ros_start_task_root"):
        sec, base, length = fetch(elf, sy, n)
        expect = (address("native_ros_first_task") - 72).to_bytes(4, "little")
        require(length == 4 and image_bytes(body, base, base+4) == expect and
                sec.data()[base-sec["sh_addr"]:base+4-sec["sh_addr"]] == expect, n)
    return dict(tasks=tasks, instructions=guards, initial_SP_delta=FRAME,
                initial_PC_offset=76, initial_PSR_offset=72, initial_PSR=16,
                initial_accumulator_words_written=False, start_order=[5, 1, 3, 6],
                initial_heap=[hex((v+3) & ~3) for v in (first, last)],
                worker_sp_after_first_restore=hex(TOP))


def overlap(start, size):
    return size > 0 and start < TOP and start + size > IDLE


def layout(elf, spec):
    owners = spec["fixed_RAM_objects"]
    for name, row in owners.items():
        require(not overlap(int(row["address"], 0), row["bytes"]), "fixed RAM conflict "+name)
    segments = [s for s in elf.iter_segments() if s["p_type"] == "PT_LOAD" and
                overlap(s["p_vaddr"], s["p_memsz"])]
    require(len(segments) == 1, "task region must be in one RAM segment")
    ram = segments[0]
    require(ram["p_flags"] == 6 and ram["p_vaddr"] == ram["p_paddr"] <= IDLE and
            ram["p_filesz"] == 0 and ram["p_vaddr"]+ram["p_memsz"] >= TOP, "RAM PT_LOAD")
    for sec in elf.iter_sections():
        if sec["sh_flags"] & 2:
            require(not overlap(sec["sh_addr"], sec["sh_size"]), "allocated section "+sec.name)
    # Inspect resolved destinations, including symbol+addend relocations.
    refs = 0
    table = elf.get_section_by_name(".symtab")
    require(table["sh_entsize"] == 16, "ELF32 symbol records")
    symbol_bytes = table.data()
    for sec in elf.iter_sections():
        require(sec["sh_type"] != "SHT_REL", "unexpected REL records")
        if sec["sh_type"] == "SHT_RELA" and elf.get_section(sec["sh_info"])["sh_flags"] & 2:
            require(elf.get_section(sec["sh_link"]).name == ".symtab", "relocation table")
            require(sec["sh_entsize"] == 12, "C33 RELA width")
            for off, info, add in struct.iter_unpack("<IIi", sec.data()):
                base = struct.unpack_from("<I", symbol_bytes, (info >> 8)*16 + 4)[0]
                require(not IDLE <= ((base+add) & 0xffffffff) < TOP, "relocation into interval "+hex(off))
                refs += 1
    return dict(start=hex(IDLE), end=hex(TOP), top_distance=TOP-IDLE,
                fixed_objects=len(owners), relocations_checked=refs,
                overlapping_allocated_sections=0,
                encompassing_zero_file_segment=[hex(ram["p_vaddr"]), hex(ram["p_vaddr"]+ram["p_memsz"])],
                available_bytes=None, exclusive_ownership_proven=False)


def compare(sync, extra):
    # The startup frame is popped by the first RETI before Worker runs.
    # The preempted task SP and the separate ROS bank must not be added.
    require(sync >= 0 and extra >= 0 and FRAME <= TOP-IDLE, "invalid stack claim")
    required = max(FRAME, sync + extra)
    return dict(synchronous=sync, task_irq_increment=extra, required=required,
                lowest_sp=hex(TOP-required), distance_to_idle_top=TOP-IDLE-required,
                within_top_distance=(required <= TOP-IDLE))


def combine(ordinary, mix, interrupts):
    require((ordinary["result"], mix["result"], interrupts["result"]) ==
            ("SCOPED_AUDIO_STACK", "SCOPED_BUILTIN_MIXER", "SCOPED_INTERRUPT_STACK"),
            "unexpected input report")
    for key in ("ELF", "kernel", "source_profile", "instructions"):
        require(ordinary[key] == mix[key] == interrupts[key], "input mismatch "+key)
    start = ordinary["startup"]
    require(start == mix["startup"] and int(start["configured_sp"], 0) == TOP and
            int(start["adjacent_idle_sp"], 0) == IDLE and start["usable_bytes"] is None,
            "unverified boot or capacity")
    require(not any(x["whole_system_stack_bound_proven"] for x in (ordinary, mix, interrupts))
            and not interrupts["interrupt_nesting_proven"] and not interrupts["external_callback_stack_proven"]
            and not mix["arbitrary_client_bound_proven"] and not ordinary["unconditional_task_bound_proven"]
            and not mix["unconditional_task_bound_proven"] and not ordinary["recording_inherited_selector_proven"]
            and not ordinary["stack_capacity_proven"] and not mix["stack_capacity_proven"], "expanded scope")
    vectors = interrupts["vectors"]
    irq_summary = interrupts["single_entry"]
    normal = max(i["task_extra"] for i in vectors.values())
    require(len(vectors) == 17 and normal == irq_summary["task_extra"] and
            max(i["irq_bank"] for i in vectors.values()) == irq_summary["irq_bank"], "IRQ increment")
    require(len(ordinary["vectors"]) == mix["vectors"] == 64 and
            len(ordinary["physical"]) == mix["physical"] == 52, "vector inventory")
    plans = {}
    for family in ("family0", "family1", "either"):
        a, b = ordinary["plans"][family], mix["plans"][family]
        clean = a["playback_non_MIX_without_callbacks"]
        built_in = b["peaks"][audio.ROOT]
        require(clean["deepest"][0]["peak"] == clean["peak"] and
                b["paths"][audio.ROOT][0]["peak"] == built_in and
                b["conservative_all_codec_peak"] >= max(clean["peak"], built_in), "worker path")
        require(not a["arbitrary_callbacks"]["callback_depths_known"], "unknown callbacks")
        peaks = {"ordinary": clean["peak"], "built_in_MIX": built_in,
                 "conservative": b["conservative_all_codec_peak"]}
        plans[family] = {key: dict(synchronous=compare(v, 0), single_irq=compare(v, normal))
                         for key, v in peaks.items()}
    return dict(plans=plans, single_irq=irq_summary, separate_ros_bank=irq_summary["irq_bank"],
                ordinary_callback_frontiers=ordinary["plans"]["either"]["playback_non_MIX_without_callbacks"]["callback_sites"],
                excluded="Recording, replacement handlers, external callbacks, asynchronous table changes, "
                         "additional tasks, DMA conflicts and nested interrupts.")


def summarize(elf, kernel, profile, opcodes, ordinary, mix, interrupts):
    body = kernel.read_bytes()
    spec = json.loads(profile.read_bytes())
    op = gzip.decompress(opcodes.read_bytes())
    sizes = combine(ordinary, mix, interrupts)
    for key, raw in (("kernel", body), ("ELF", elf.read_bytes()), ("source_profile", profile.read_bytes()),
                     ("instructions", op)):
        require(sha256(raw).hexdigest() == ordinary[key], "stale input "+key)
    tools = {Path(__file__).name: sha256(Path(__file__).read_bytes()).hexdigest()}
    for result in (ordinary, mix, interrupts):
        for name, h in result["tools"].items():
            require(sha256(Path(audio.__file__).with_name(name).read_bytes()).hexdigest() == h, "tool "+name)
            tools[name] = h
    for dependency in (typed_timer_vectors,):
        path = Path(dependency.__file__)
        require(path.name in tools and tools[path.name] == sha256(path.read_bytes()).hexdigest(),
                "unverified CALL guard")
    image = ELFFile(io.BytesIO(elf.read_bytes()))
    boot = startup(image, body[64:], json.loads(op)["entries"])
    region = layout(image, spec)
    return dict(result="CONDITIONAL_PLAYBACK_REQUIREMENTS", kernel=ordinary["kernel"], ELF=ordinary["ELF"],
                source_profile=ordinary["source_profile"], instructions=ordinary["instructions"],
                tools=tools, boot=boot, region=region, requirements=sizes,
                stack_capacity_proven=False, whole_system_stack_bound_proven=False,
                interrupt_nesting_proven=False, hardware=False, scope=__doc__)


def analyze(elf, kernel, profile, opcodes):
    args = elf, kernel, profile, opcodes
    return summarize(*args, audio.analyze(*args), mixer.analyze(*args), irq.analyze(*args))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("elf", "kernel", "opcodes", "out"):
        p.add_argument("--"+key, type=Path, required=True)
    p.add_argument("--profile", type=Path,
                   default=Path(__file__).resolve().parents[1]/"profiles/system-c-recovery-9288s.json")
    opts = p.parse_args()
    profile = opts.profile
    report = analyze(opts.elf, opts.kernel, profile, opts.opcodes)
    with opts.out.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, sort_keys=True, indent=2)
    print(json.dumps(report["requirements"]["plans"]["either"]))
