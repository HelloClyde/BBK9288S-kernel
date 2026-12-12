# Original dictionary rows and external source decoding

This development checkpoint extends C1566 with five ordinary C bodies, not
new firmware features. InitializeSearchRows spans `2049FE6..204A084`.
OpenExternalSource spans `204CBEE..204CED2`; the adjacent code through CF24 is
not part of that function. Three byte-order helpers occupy `204CF3A..204CF5A`,
`204CF7C..204CFA6` and `204CFA6..204CFBC`. Together these are 289 original
logical instructions. Both former numeric business imports now bind to actual
recovered C symbols. All thirteen distinct direct FS/runtime dependencies of
these bodies are already recovered C providers.

The original row builder uses a 544-byte ffblk and 520-byte temporary path.
It copies the 22-byte prefix, appends each returned filename, writes paths at
256-byte strides and advances the existing global count. It does not reset
the count before successful enumeration. First-find failure resets it to zero.
The caller's 23,040-byte allocation is exercised through real malloc and the
real FindFirst/FindNext/FindClose path, including empty and two-file cases.
Caller-owned append and 90-row safe-capacity cases preserve untouched bytes.

The external decoder performs real fopen/fseek/fread: a 64-byte header followed
by an 8,192-byte block. Tests cover offsets zero/three, modes zero/one/255,
zero/odd/even/maximum bounded table lengths, byte-order helpers and the caller's
kind>9 dispatch. The table-copy regions and all 4,108 bytes of decoder metadata
are compared against independent expected bytes and all three actual images.
These complete synthetic headers do not prove successful word lookup or the
remaining dictionary algorithms.

Original quirks remain: raw 32-byte signature copying does not append NUL;
lengths are signed 16-bit values; pair swapping uses signed division by two
toward zero, hence positive odd lengths leave their last byte unchanged. The
second table count inherits the first. Failure returns -1, success returns one.
The caller tests only zero and can return the cached type after failure.
fopen failure leaks the allocation, and signature mismatch leaks both the
allocation and stream. Tests observe those real owners before fixture cleanup
through real fclose/free calls; the production routines still preserve them.

Malformed unterminated signatures, negative/oversized lengths, unaligned swap
stores, overly long row paths and overflowing row counts are excluded from
execution. The private byte parameter is tested within its canonical 0..255
ABI; arbitrary high bits in a raw register are not newly accepted.

The main and relocated whole images pass 138 scoped actual cases against the
factory image, including the previous 71 cases. New helpers execute their
actual entry instructions during byte-pattern tests; verbose entry probes are
then removed during large table loops. Old-provider guards remain installed,
and whole linked-image/code identities are checked before and after. No
ordinary function result is supplied. Only explicit physical block transfers
use the generated RAM medium; original NAND and physical devices are untouched.

New code is 912 bytes, with no new CPU assembly or BSS. All 309 parent C objects
are byte-identical. The module is 290,088 bytes and leaves 144,088 bytes before
the original heap in the temporary integration layout. Maximum new own frame
is 1,088 bytes; this is not a transitive task/IRQ/recursive stack bound or a
final uniformly linked memory-layout acceptance.

The new contract gate checks eighteen exact private function types, fifteen
layout predicates, thirteen wrong types, two wrong layouts and actual C AST
bodies. Both complete TUs compile identically with private headers, genuine
GUI/ROS SDK headers present, and the actual product objects. The pinned SDK
subset lacks nominal FS table/ffblk/fseek declarations; coexistence is not
claimed as genuine SDK FS slot verification. Previous public AppEntry SDK
checks remain separate.

The exact source is frozen before clean-directory archive reconstruction.
Subsequent fresh build/behavior results are recorded in its sibling delivery
receipt. The full query controllers, source-selector/help paths, remaining
native/dynamic references, final budgets and real devices remain open.
The canonical C841 package, alpha.28 and fixed dependencies remain independent.
