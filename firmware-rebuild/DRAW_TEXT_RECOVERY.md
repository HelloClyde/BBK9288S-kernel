# DrawTextEx13 C recovery candidate (NOT ACCEPTED)

This isolated candidate is based on frozen Font25 b1193f6b source and includes
the separately frozen Font25-v2 cached-DC 0x82 correction (gui_text_core.c SHA
8636da55f68f516031384d455ca3bf29b80696661829390e2f2840ea523ba146).
It adds 13 distinct original entry points (2522 original bytes), eight charset
bodies behind nine exact SDK fields, and the actual DrawTextEx API. New bodies
are ordinary C. Original bodies are guarded against entry in C test guests.
The three old BasicDrawTextEx callers use a C rectangle field conversion;
no incompatible function-pointer cast substitutes for the SDK signature.

This source has 1073 recovered original entries and 190 C provider TUs. These
counts do not mean the entire system is C. Retained old machine code, dynamic
references and required CPU assembly are still explicitly reported by the
build. No physical device or NAND was accessed for this candidate.

From a new unpacked source directory, with Python and explicit fixed external
inputs, run (paths shown as placeholders):

```powershell
python firmware-rebuild/tools/verify_draw_text_portable.py --original ORIGINAL.bin --toolchain TOOLCHAIN_ROOT --qemu QEMU.exe --sdk-include PINNED_SDK_INCLUDE --out NEW_OUTPUT_DIRECTORY
```

The input hash must be 767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b.
The compiler hash and exact 22 genuine SDK header hashes are enforced by the
front door. It verifies the source manifest, builds all providers from this
source, independently links a moved module without overlap/before the heap,
checks 29 callback fields and DrawTextEx against actual SDK types (six wrong
types must fail), recompiles both new TUs and three existing caller TUs with
actual SDK declarations and checks whole object equality, records the actual
SDK/compiler include closure, checks own stacks, and runs host guards.
Finally it executes 421 Draw-family and 143 Font-family ordinary cases on the
original, linked C image and moved C module. Each stage retains a log/receipt.
The source archive contains no generated objects or private analysis imports.

Normal cases include ASCII/GBK, explicit/implicit byte lengths, line splitting,
word wrapping, tab stops, horizontal/vertical alignment, CalcRect, coordinate
mapping, character/line spacing, clip nodes, packed framebuffer bytes, shadow,
valid cached DC/ClipState/pool rebuild, 10 button text measurement consumers and
16 static control paint consumers. Static paint has three explicit outer GUI
receiver fixtures: BeginPaint, EndPaint and DefaultControlProc. The actual
Draw/Font/GAL/pixel providers execute. The complete GUI event loop is not claimed.
Valid cached Window/ClipState/pool objects are manually constructed arena
fixtures, not a claim that GUI_CreateWindowEx was executed for this family.

The factory's expanded-tab negative segment calculation and cursor persistence
across successive clipping nodes are preserved for visible normal behavior.
Search/output are bounded by the declared string extent. The empty string
returns zero deterministically in the C candidate; the factory reads
uninitialized last-line locals in this case. Whole-state equivalence for that
factory empty-input path is not claimed and it is not counted among the 421.
No fault probes or instruction-entry observations inflate ordinary counts.

Own-stack audit covers all 1073 entries. The new DrawTextEx own frame is 164
bytes versus the original 128 bytes. A complete whole-system nested stack
bound is not proven. Driver/hardware leaves and other old providers outside
this selected closure remain explicit integration work. BBK 9288S / BBK V600,
SD and USB behavior have not been physically validated by this candidate.

When integrating into a later root branch, merge the 13 entries, nine typed
fields and five consumer CFG proofs rather than overwriting newer profile or
catalog entries. Merge the exact catalogue digest/expected inventory under
root's current field set. The Font25-v2 core correction has one canonical owner.
The complete profile here is only the reproducible isolated baseline.
