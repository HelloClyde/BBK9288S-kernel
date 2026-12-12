# Native 3D / Flat frame C candidate (NOT ACCEPTED)

This isolated candidate derives from the sealed C1072 source archive
2c4f2f5dafda1c5d1afce481018f1e8ed83a6ff48a50257262f934395e593d35,
whose existing image is 1bf96ead226b5ab93f3850a47810ba48fd52635a2442a6085827fcf11b1ca541.
It adds 11 distinct original entries (3306 original bytes) as ordinary C:

| Entry | Original range |
| --- | --- |
| Draw3DUpFrame | 02038996..02038A9C |
| Draw3DDownFrame | 02038A9C..02038BCA |
| Draw3DUpThinFrame | 02038BCA..02038C76 |
| Draw3DDownThinFrame | 02038C76..02038D22 |
| Draw3DBorder | 02038D22..02038D88 |
| Draw3DControlFrame | 0200CF54..0200D1FE |
| DrawFlatControlFrameEx | 0200D1FE..0200D3BA |
| MoveTo | 0202057C..02020590 |
| LineTo | 02020590..02020800 |
| Rectangle | 020209C8..02020BD0 |
| GAL BitsPerPixel | 0201900A..02019010 |

The four tightly required outline/property functions close the frame drawing
path through the already restored pen, brush, palette, clipping, GAL, GC,
packed rows and synchronous byte-copy driver. All 11 old entries are guarded
against use in C test guests. There is no new assembly or machine-code array.
Flat frame palette index35 follows the actual EXT0 + low-six-bit immediate,
not the raw disassembler's sign-extended -29 display. Cursor, brush and pen
side effects and the native inset/fill dimensions are preserved.

The new exact typed callback is ROM22527EC -> initialized RAM23800E0,
T_GAL_Output.BitsPerPixel at offset32. Its C signature uses the actual SDK
GC pointer tag and signed result. Both the original ROM/RAM copy and the
actual GAL global producer are verified. The complete ControlFrame, LineTo,
Rectangle and GetGDCapability consumer CFGs are pinned and verified from the
actual original image. The capability function has a proven unsigned0..6
dispatch through the exact seven-word readonly table209A3AC; every case and
instruction byte is included. Unknown equal words are never classified by value.
Existing ordinary callbacks total58 (27 GAL/GC,18 bounded USB,13 standard USB);
the existing separate Font20 fields remain unchanged.

The only changed existing provider object is gui_dc_lifecycle.o: its index5
capability query now calls the exact typed BitsPerPixel pointer. The other
192 old provider objects are byte-identical. Four existing ABI declaration
files normalize the recovered frame/rectangle aliases to their actual SDK
parameter types; their caller objects remain byte-identical. The base has
193 provider TUs and this candidate has195, with1083 original entries. These
counts do not mean the whole system is C.

A genuine22-header SDK closure verifies10 public API signatures, one exact
BitsPerPixel callback and six same-width wrong-type rejections. Both new TUs
and six existing callers are recompiled with the real SDK and all eight whole
objects must equal their ordinary linked objects. The existing slider caller
uses the real SDK tagSliderCtrl/T_GUI_Rect definitions during this proof,
without equal-width fake records. Actual SDK/compiler include traces are kept.

Replay in a fresh unpacked source directory with fixed external dependencies:

```powershell
python firmware-rebuild/tools/verify_gui_frames_portable.py --original ORIGINAL.bin --toolchain TOOLCHAIN_ROOT --qemu QEMU.exe --sdk-include PINNED_22_HEADER_SDK --out NEW_OUTPUT_DIRECTORY
```

The front door enforces source/input/compiler/QEMU/SDK hashes, performs the
full source build, independently links a moved module, verifies SDK/object
identity, audits own stacks and host guards, then runs236 frame and143 Font
normal three-way records. It also runs an independent9664B packed-pixel plus
9664B shadow/pen/cursor/brush model. All raw results and logs are retained.
No prior build directory, private analysis import or physical target is used.

Normal frame cases use valid2bpp surfaces and cover fill/no-fill, outlines,
coordinate reversal where supported, all line directions, screen handles,
coordinate mapping, viewport origins, clipping nodes, screen edges, shadow,
optional foreground setters, valid cached DC/ClipState/pool rebuilding,
18 real Button helper calls and8 real Static down-frame paints. The Static
paints have exactly three outer GUI receivers: BeginPaint, EndPaint and
DefaultControlProc. They do not replace any frame/line/pixel provider. Cached
objects are valid manual arena fixtures; the complete GUI event loop and
CreateWindowEx are not claimed by this family. The alternate1bpp frame policy
is implemented from the original CFG but an end-to-end1bpp driver surface
is not covered by this2bpp pixel matrix.

The ordinary236 count excludes thousands of real entry observations and DMA
lifetime steps. Only exact checked callback identities and proven retired
62/72-byte automatic row-source identities receive relocation projection.
No ordinary pixels, meaningful RAM bytes, returns or parameter domains are
ignored. Complete caller RAM,21 registers, namespace identities and owned
breakpoints are restored at the stopped boundary.

Own-frame audit passes1083 entries and separately inspects the four new
static C helpers. The largest new entry own frame is LineTo68B; FlatFrame64B
versus original40B, and DownFrame56B versus original36B. The private fill
helper uses24B. A whole-system nested task/interrupt stack bound is not proven.
The206672B main module ends23C8750 before heap2400000. The independent moved
copy is selected from its actual extent, also before the original heap, never
in application-loader scratch2700000..2800000. New BSS and new CPU assembly
are zero. Necessary existing CPU assembly remains3274B.

This is an isolated NOT_ACCEPTED integration candidate. Other original code,
dynamic references, normal drivers and hardware paths outside this closure
remain explicitly retained. BBK9288S/BBKV600, SD/USB and physical LCD behavior
have not been physically validated here. Frozen Draw13, Font25 and alpha.28
archives and original NAND/input files remain unchanged. Merge the provided
profile/catalog/ABI delta into a later root branch rather than overwriting
newer families or typed-callback catalog entries.
