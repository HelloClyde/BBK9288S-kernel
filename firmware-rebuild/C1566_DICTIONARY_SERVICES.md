# Original dictionary services and method table

Development candidate C1566 extends the frozen C1543 application checkpoint
with 23 ordinary C entries: eleven state/configuration/resource services,
ten built-in source path selectors, one file-existence wrapper and the source
dispatcher. These restore original behavior and do not implement new features.
The entry count is not a whole-system completion percentage.

The original ten-pointer table at `0x22066B0` is emitted by
`dictionary_method_table.c` as exactly forty bytes of typed C data. The actual
contract is `unsigned char (*)(int, unsigned char *)`. The fixed source hash,
table hash and actual bounded delayed CALL at `0x204CB24` qualify the slots;
unrelated ROM words with equal values remain unchanged. Actual Clang types,
ordered initializer references, object relocations, final field addresses,
original layout and every changed/nonchanged original-image byte are checked.
The original table's forty bytes are removed from the data incbin rather than
being retained alongside the C array. This is a private table, not an SDK API.

The wrapper at `0x204CF24` calls the already recovered `native_fs_access` with
mode zero. Its old draft name incorrectly suggested opening an archive. The
ten methods check existence, copy the fixed source path, write one type byte
and return status eight; failure returns 255 and preserves the output byte.
Actual dictionary archive parsing and successful word lookup are separate.

Original quirks remain visible: Reset clears one 520-byte path twice;
ReadConfig requests one 64-byte read without checking the short read;
Cleanup frees `22E951C` without clearing the dangling pointer. Cleanup mode
two skips only the three window/DC calls, and still frees fonts and closes
configuration. No new behavior was substituted for those branches.

Main whole-image linking, actual callback-position checks, own-frame audit,
genuine SDK application TUs and method-provenance/type negative checks pass.
The new code occupies 1,660 bytes with no new CPU assembly or BSS; module
growth is 1,656 bytes because four original alignment bytes are absorbed.
All 306 parent C objects are byte-identical. The largest new own frame is
24 bytes; this is not a transitive task/IRQ/recursive stack bound.

The secondary relocated whole image and actual state/filesystem cases are
tracked in the local validation records. This source checkpoint does not
claim successful dictionary lookup, a clean archive rebuild, whole-system
acceptance or real-device testing. Native business imports including source
selection, lookup/history/results, row initialization and external-source
opening still require recovery. Fixed compiler/QEMU dependencies have not
been replaced by independent experimental candidates.

The import-bypass and unused-header build failures are retained. The bypass
gate was not weakened; the filesystem call now targets its recovered C
provider. The table now includes a minimal independent type header instead
of unrelated GUI helper definitions. The build's declaration lookup was
accelerated without changing semantics: all 608,556 actual generated assembly
lines were compared or qualified by the exact old predicate, and thirteen
full assembly outputs were identical under old and new declaration rewriting.

`tools/verify_dictionary_methods.py` verifies the actual original CALL and
rejects partial/duplicate/out-of-range selectors, interior targets, altered
input bytes, incorrect return types, explicit pointer casts and incompatible
callback signatures. Actual execution is a separate gate; static checks do
not establish working dictionaries or complete filesystem behavior.
