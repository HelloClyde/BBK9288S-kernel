# Calibration pixel suppliers

This separate mixed C1458 candidate descends from frozen C1453 Math2 source
`304b10c0cf6fda862c804b4c740ebc31ee48e3116eef7f740519a56d4469c0b7`.
Five complete ordinary C suppliers are added: original `02005200..5226`
clears the 9600-byte screen with its real forward-overlap DMA; `02005E86..5F2E`
expands one-bit glyphs; `02006284..62B0` and `020062B0..6324` fill rectangles;
`02006826..6900` draws 8×16 ASCII glyphs. All original direct callees are
already recovered C. No new assembly, native-call result fixture, raw opcode
array, public API slot or writable static storage is introduced.

The glyph expansion uses the exact original 144-byte object: original local
SP+8 through SP+151, before its first scalar local at SP+152. The complete
original frame is PUSHN 16 bytes plus SUB 168 bytes. The rectangle source is
62 initialized bytes beginning at original local SP+8. The first unaccepted
compile WIP overdeclared the glyph object as152 and included the packed-row
header from a global type header, causing real generated-prototype FN/add32
conflicts. Its source/stage/logs are retained. The separate next stage fixes
both before any runtime comparison, without changing an existing header.

The new caller-owned `Input_calibration_pixels5` family exercises actual
initialized-data loading, heap initialization, byte fill, BlitRow, CopyRow
and hardware DMA. Its input domain explicitly masks ICU sources and uses
stable GPIO. All roles guard the actual ROM vector targets42/64/70 and low
14/74/1584; QEMU IRQ/NMI logs are checked after owned process cleanup. This
proves the pixel component in a quiescent physical domain, not an IRQ-driven
touch sampler or a silicon timing test.

The original, linked and moved implementations are compared against a separate
pixel reference and strict arena guard bytes, complete140-byte RowState,
DMA registers and display globals. The existing62/72 packed-row observer is
not weakened. An independent local extension proves the new62/144 automatic
objects from actual decoded frame bounds, initializer bytes, per-row source
offsets, actual return SP and synchronous DMA completion. Only precise retired
pointer fields use their resulting identities; raw values and proofs remain.

The first124-case matrix passed in all three implementations. The final140
matrix additionally covers the normal12/16/24 point glyph formats including
72 source bytes expanding into the entire144-byte object. It retains clear,
all four shades, high color truncation, two display dimensions, both source
buffers and ASCII byte boundaries. Unsupported oversized, wrapped or
uninitialized-source domains are statically retained and not executed; the
known prohibited OperationRow(width2,x1,phase2,op1) input is never invoked.

The exact full production TU is forced against the pinned genuine SDK and
must match its product object byte for byte. Five positive and four negative
private ABI checks are included. The actual API registry confirms these five
entries have no public SDK mapping.

Still open: the four remaining direct drawing suppliers (`5CE6`, `6A60`,
`6D34`, `6D8C`), the real sample loop `8950`, event service `881E`, complete
settings calibration `92CA`, and boot low14/74/1584/200. In particular881E
unconditionally calls low14 on its normal return path, so clearing power
flags cannot make that supplier disappear. String and bitmap mode1 calls74
without preparing a newly proved argument list; no guessed coordinates or
empty return is used. The current Debug identity is absent, so no other USB
serial identity was opened. Canonical inputs, NAND and alpha.28 are unchanged.
