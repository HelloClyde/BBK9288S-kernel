# Compiler console printf/fprintf

The factory printf02096272..0209628A and fprintf0209628A..020962B4 call
the recovered stream-mode formatter020962E6. The last named argument is
on entrySP+4 in both C33 variadic forms. printf has one named argument;
fprintf has two, with the stream inR6. Variable words start at entrySP+8.
Normal compiled C callers and independent poisoned-register calls verify it.

fprintf accepts only the current stdout/stderr pointer identities. This is
not a general FS fprintf/fwrite interface. Compiler console streams are
opaque and distinct from the SDK FAT_FILE. No public SDK stdio definition
exists in the fixed vendor inputs; the private contract is not presented as
an SDK FILE layout. Bootstrap02008510 initializes three8B record prefixes
and their globals2268268/6C/70; its padding byte3 is not explicitly written.

The genuine packet leaf020087DA..0200881E writes2292284..22922C5 in
up-to64B chunks and has no further CALL. It was already recovered in C.
Incoming R6(descriptor) is dead: count0 returns without it, otherwise
020087FC defines it before every use. Raw register values remain recorded;
semantic stream descriptors are read at the formatter's live stream input.
No UART or asynchronous transport completion is claimed.

The new wrappers use the existing formatter and its actual C arithmetic,
memory and packet providers. Existing runtime_format sources and the three
ordinary C helpers are unchanged. Font/Combo declarations get only compatible
private pointer-type corrections and profile bindings to these providers.

Console fixture leases include three24B records, three12B stream pointers,
and the entire65B packet. Font lifecycle and shared GUI font initialization
execute real printf and verify the success log. Combo/Edit existing console
receivers are removed; its opaque console identity input is replaced with
the fixed bootstrap stream identities. All ordinary scenario matrices remain
unchanged; console RAM is additionally compared and restored.

The historical20 Time formatter consumer cases remain a formatter/Time
component test. Their old complete-lookup ownership test failed already in
the immutable C1119 base. format_consumer_boundary_scope declares exact
formatter/Time subjects and its existing outer UI receiver roles; it never
claims those receivers execute full GDI/font/GUI bodies. All20 format inputs,
calls and ordinary comparisons are preserved. Other1534 formatter cases
remain unchanged.

Use tools/verify_runtime_console_portable.py from a fresh extracted source
tree with the pinned BBK9288S_SOURCE/TOOLCHAIN/QEMU/SDK_INCLUDE environment.
It rebuilds the complete candidate, audits ABI/own frames and runs4226
normal console/format/font/Combo cases plus10 existing Combo observations.
--gui-consumers additionally runs Time107/Settings162/Resource211 using
genuine FontInit/printf and verifies console leases; no real device/NAND.
Candidate recovery counts never imply whole-system C or full stack proof.
