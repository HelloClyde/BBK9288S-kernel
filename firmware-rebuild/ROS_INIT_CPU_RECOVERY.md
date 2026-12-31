# ROS initialization and CPU lock recovery

Reference image: `.deps/inputs/9288s-kernel.bin`, SHA-256
`767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b`.
This batch owns `src/kernel/ros/ros_init_cpu.c` and `tools/test_ros_init_cpu.py`.

## Code and data boundaries

| Entry | Verified half-open native range | Bytes | Native-range SHA-256 |
| --- | --- | ---: | --- |
| loc_cpu | 020927DE..02092808 | 42 | 84f2f393660a61f77c1ef8e9f34b252c2662ff370e4e2471f6f0bfbabfb25d29 |
| unl_cpu | 02092808..02092842 | 58 | 20e347b85314e8af40abc3c6124fa460e25a43b9a7d8d2e474ddf2a3c1faf153 |
| sys_ini | 02092CDE..020930F6 | 1048 | 723f885c70121bdb367f34e1e2490a2873b83fd599d9b9b97c6076730bca00a6 |

All three spans are executable instructions; none contains an embedded data
table. `sys_ini` does **not** read a ROM configuration structure or copy a ROM
initialization template. Its two-word EXT operands construct fixed RAM object
addresses. Its only native CALL, at 02092D08, is `loc_cpu`. The last `ret` is
020930F4; 020930F6 is the separately recovered `sys_sta` entry. The preceding
02092C98..02092CDE procedure is the separate IRQ-stack entry, not sys_ini data.
Decoded instructions are recorded in `build/agent-init/disassembly.txt`.

## Initialization contract

First, in this order, sys_ini clears IRQ stack top (02319E0C, word), clock
epoch (02319E04, halfword), tick (02319E08, word), interrupt depth (02319E00,
byte), pending (02319E02, byte), and status (02319E01, byte), then calls
loc_cpu. Therefore status becomes 3 and PSR.IE becomes clear before any resource
list initialization. It does not initialize current-task/current-callback
pointers at 02319DF8/02319DFC.

Then it initializes the following groups in table order. Every list head has
next/previous both set to the address of that head. Every indexed group has
exactly eight entries, in ascending order. Only the listed stores occur;
unlisted fields and padding are retained. The C source deliberately uses
offset-based names where the field's business meaning is not yet recovered.

| Base | Stride/count | Stores in each entry | Native loop |
| --- | --- | --- | --- |
| 02319E10 | one 8-byte head | circular head | 02092D0E..02092D20 |
| 02319E18 | 8 / 8 | circular head | 02092D20..02092D44 |
| 02319E58 | one word | FFFFFFFF ready-list sentinel | 02092D44..02092D4C |
| 02319E60, 02319E68 | two separate heads | circular heads | 02092D4C..02092D70 |
| 02319ED0 | 12 / 8 | circular head, bytes +8=1, +9=1 | 02092D70..02092DA4 |
| 02319F30 | 20 / 8 | circular head, words +8/+12=0, byte +16=0 | 02092DA4..02092DEC |
| 02319E70 | 12 / 8 | circular head, word +8=0 | 02092DEC..02092E24 |
| 02319FD0 | 40 / 8 | circular heads +0/+8, words +16/+20/+24/+28/+32=0, byte +36=1 | 02092E24..02092EA2 |
| 0231A110 | 32 / 8 | circular head, words +8/+12/+16/+20/+24/+28=0 | 02092EA2..02092F12 |
| 0231A210 | 32 / 8 | circular head, words +8/+12/+16/+20/+24/+28=0 | 02092F12..02092F82 |
| 0231A550 | 36 / 8 | circular head, words +8/+12/+16/+20/+28=0, halfwords +24/+32=0, byte +34=0 | 02092F82..02092FF6 |
| 0231A670 | 36 / 8 | same 36-byte callback layout/stores | 02092FF6..0209306A |
| 0231A310 | 72 / 8 | circular heads +0/+8, words +16/+20/+24/+52=0, halfwords +56/+58/+64=0, bytes +60..+63=0 | 0209306A..020930F2 |

The task loop initializes TCBs **1 through 8**. Slot zero at 0231A2C8 is not
touched. Task bytes +28..+51 and +66..+71 remain untouched; callback +26/+27/+35
remain untouched. Semaphore +10/+11, 20-byte record +17..+19 and 40-byte record
+37..+39 likewise retain their original contents. This is not a blanket
memset or recreation from an assumed SDK C structure.

## CPU policy and necessary instruction boundary

Both APIs return normally with RET; they do not use the ROS service RETI ABI.
Both return -69 when interrupt depth is nonzero and leave status/IE unchanged.
loc_cpu otherwise stores `status | 3`, then clears PSR.IE, then returns zero.
It does not increment interrupt depth.

unl_cpu's exact native success order is:

1. 0209281A load status; 02092820 AND with ~3; 02092824 store status.
2. 0209282A test pending bit 0; 02092830 skip call when clear.
3. 02092832 CALL 02094EA6 (`native_ros_schedule`) when set.
4. 02092838 read PSR; 0209283A OR 0x10; 0209283C write PSR.
5. 0209283E load return zero; 02092840 RET.

The scheduler thus runs **before** IE is enabled. The C body keeps this order,
including invoking the scheduler with the incoming IE value. The independent
profile explicitly imports original `native_ros_schedule` at 02094EA6. In a
combined recovery profile it resolves to the recovered scheduler instead.
There is no other retained original dependency for these three functions.

All validation, status/depth/pending checks, queue operations, field stores,
counts, loops and dispatch decisions are C. Each CPU veneer is 18 bytes and
has exactly seven instructions (including the EXT-prefixed 6-byte body CALL):

```text
call declared_C_body
cmp r4,0
jrne local_ret
ld.w r5,psr
and r5,-17        # loc_cpu; unl_cpu uses or r5,16
ld.w psr,r5
local_ret: ret
```

For shared `audit_c_stack.py`, the independent profile fragment supplies the
two proposed exact templates `cpu_lock`/`cpu_unlock`. Their machine tuples are
`body_call; (6804,()); jrne local index 6; (A405,());
(72F5,()) or (7505,()); (A050,()); (0640,())`. Neither contains addresses or
business fields. Own boundary scratch above the caller PC is zero apart from
the four-byte CALL return PC while inside its body; these are ordinary calls,
not context transfers. Arithmetic C/Z/V/N in the low four PSR bits are private
scratch for these normal-RET APIs. IE and all PSR bits 4..31 are checked
exactly; raw CCR values are retained in test evidence.

## Validation scope

Observed result: **PASS, 1224 three-way cases**: sys_ini 120, loc_cpu 542,
unl_cpu 562. The 770-byte module passed at both RAM placements. Receipt:
`build/agent-init/validation/ROS-init-cpu-validation.json`; full case hashes,
inputs and unmasked final PSRs: `build/agent-init/validation/cases.json.gz`.
The four exact compiled veneer checks (two functions at two placements) also
passed: `build/agent-init/cpu-boundary-validation.json`. Verified code/data
classification is `build/agent-init/data-classification.json`; the independent
profile/CPU-template proposal is `build/agent-init/profile-fragment.json`.

Run `python tools/test_ros_init_cpu.py`. It compiles using `config.TOOLCHAIN`
and launches three private `OracleGuest`s through the existing fixed QEMU:
original code, recovered C at 02396000, and recovered C at 02700000. Each guest
loads the factory kernel, and only the C module is written to private RAM.

The sparse-store contract is independently transcribed in the test. Poisoned
02319900..0231A900 memory is compared in full, including current pointers,
TCB zero, all reserved bytes, padding, neighbors and guards. CPU tests vary
all 256 status byte values, all 256 depth values, all 256 pending byte values,
and representative IE/IPL/CCR states. Scheduler traps observe status already
cleared and IE still equal to its incoming value. Twenty additional cases
execute the real native deferred scheduler with status bit 2 set; those cases
use no scheduler-return fixture.

The harness checks return codes and C33 R0..R3/R15/SP, and records raw PSRs.
It does not compare dead private call-stack bytes or caller-scratch registers.
The microcases with arbitrary poisoned task state use an explicit scheduler
return fixture. They do not prove unlock context-switch continuation or
whole-system cold-start stability. The existing independent boot test covers
the lifecycle first-dispatch path; this batch does not alter or rerun it.
No NAND file, physical device, USB host, GUI, SD-card flow or firmware package
is opened or tested by this batch.
