# Initialized-data producer

`native_runtime_initialize_data` is genuine C for original
`02004772..02004794`: copy22110 aligned32-bit words (88440B) from
ROM225270C..2268084 to RAM2380000..2395978. There are no child calls, BSS/zero
fill or special-register operations in this function. The separate reset loop
zeroes40270..40279 and is not part of this routine. The ABI is private void(void);
incidental original R4 is recorded but is not a declared return value. Original
and new own frames are0B; the new code section is28B, with no new ASM/data/BSS.

`initialized_data_state.run_initialized_data` is the common test front door.
Factory, linked and moved guests execute their respective actual providers.
For an original-ROM moved VM, only the typed, fully catalogued source-ROM fields
inside the copied block receive its module's pointer identities, temporarily.
Every other source byte is retained; all temporary source writes are restored
in finally. It never repairs destination RAM after the copy. Fields come from
existing native/SDK catalog validation, not a scan for plausible pointers.
Unclassified C-address-like words are refused, not used to authorize relocation.
The current predecessor has63 selected fields; this is not a system-wide limit.

The migrated Font, text, DrawTextEx, FileDialog and typed-callback consumers use
the same front door. The frozen original case domains are retained. Component
font-subrange fixtures remain explicitly bounded inputs; they do not reset all
initialized RAM under live windows. Actual reset observation is separate from
ordinary calls and preserves real reset PC/SP/return. The moved reset row uses
an explicit saved/restored single CALL plus typed source-slot fixture; it is not
a fully relocated reset image.

During migration, the old FileDialog fixture was independently shown to collide
with live font storage: both its scratch and font ARENA began27B0000. Its zero
write erased the actual DevFont get_font_height pointer; the factory jumped to0
and eventually faulted at3FFE. Scratch now begins2780000, with11000B reserved
including the66562B long-path comparison tail. Exact interval guards exclude
the full font arena, all pixel planes, FS/thread work, window/path heaps, caller
stack/RET/STOP lease and the actual C module. Case functions, strings, flags,
lengths, returns and output assertions remain identical apart from this proved
fixture pointer identity and one preflight guard. No golden or arbitrary memory
normalization is introduced. The FileDialog renderer now uses the existing
typed font/pixel input scope and its proven automatic-object observers, as its
other GUI consumers already do; permanent font/pixel bytes are compared too.

Portable verifier (existing pinned SOURCE/TOOLCHAIN/QEMU/SDK environment):

```
python -B firmware-rebuild/tools/verify_runtime_initialized_data.py --out <new-directory>
```

The default also runs all original consumer matrices (1045 ordinary three-way
records). `--core-only` performs a fresh build, actual copy/charset consumers,
private/SDK positive-negative probes, host ownership/layout guards, both reset
observations, genuine copied-callback execution and own-stack audit. It labels
the omitted full consumer matrices explicitly. Neither mode constitutes whole
system C, physical-memory/VRAM alias, task-stack or real-device acceptance.
