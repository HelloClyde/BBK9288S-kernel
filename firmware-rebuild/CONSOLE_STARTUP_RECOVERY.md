# Compiler runtime startup

`native_runtime_initialize` replaces original `02008510..0200859A` with real C.
The complete straight-line original CFG initializes errno, all three compiler
console record prefixes and stdin/stdout/stderr pointers, calls the already C
`native_heap_init(0x023fffff,0x026fffff)`, then writes runtime state 1/-1 and
returns -1. Heap alignment produces the original `0x02400000..0x02700000` range.
No original initializer body, machine-code array or new assembly is used.

The console record's private eight-byte prefix has flags16 at0, reserved8 at2,
padding8 at3 and descriptor32 at4. Startup preserves padding. This is not a
public SDK filesystem FILE declaration. The ABI is the compiler-runtime
private `int(void)` contract, confirmed by the real reset CALL at020046DC,
returning020046E2; vendor SDK does not publish this initializer.

Original startup own frame is4B; new C own frame is8B. The observed synchronous
startup-to-heap edge uses another4B CALL PC; this is not a whole reset/IRQ/task
stack budget. Existing203 translation-unit objects remain identical to the
Console2 predecessor; only `runtime_console_startup.o` is new. New initializer
section is124B (net module growth120B after alignment), with no new data/BSS or assembly.

Portable check, with the existing pinned SOURCE/TOOLCHAIN/QEMU/SDK environment:

```
python -B firmware-rebuild/tools/verify_runtime_console_bootstrap.py --out <new-directory>
```

It builds, checks original15 nonstack stores and private positive/negative ABI,
runs six initializer/heap/stdout consumer cases plus the unchanged95 Console2
cases in original/C/moved guests, then executes the reset caller and audits
own-stack usage. All leased caller RAM,21 registers and guest namespace are
restored for ordinary cases. No standard-stream fixture supplies the producer
under test. Complete packet bytes and heap descriptor/global bytes are compared.

Reset observation is separate: original and linked images run from their real
reset PC without injected PC/SP/result. The moved guest executes that prefix
with only its single original six-byte CALL explicitly retargeted to moved C
and restored; that row is an explicit caller relocation diagnostic, not a claim
that the entire reset image has been relocated. It is not counted as more
ordinary cases. The check stops at the original call's return before ROS/GUI
startup; no whole-system completion, physical memory/alias, task-stack, UART,
NAND or device acceptance is implied.
