# Font and PEN reload caller 02068582

The 47-instruction private caller 02068582..02068634 is ordinary C in
launcher_font_reload.c. The former numeric import
native_launcher_backend_attach_window now binds to the explicit C provider
native_launcher_ReloadFontAndPen. The existing native_pen_UnloadFile provider
at 02069114 is reused; no duplicate supplier or opcode wrapper is introduced.

The caller copies the original NUL-terminated paths, closes an existing font
file, opens HZK_LIB.BIN in rbf mode, checks PEN.lib, and uses the real system
MessageBox for failures. The original dispatch-word condition and its -1
store after UnloadFile are preserved. Exact paths and UI strings remain
references to the pinned original readonly data.

Seven component inputs use real InitGUI, heap/window allocation, SDK queue
callbacks, filesystem lookup/open/close/access and modal controls in original,
main and entirely relinked moved images. Only physical FAT block services are
supplied. The tested readonly FAT12 files are legal containers; their payload
is not decoded. Actual physical reads are limited to directory sectors40/42/43.
No genuine HZK/PEN payload is embedded. PEN context remains empty, and the
dispatch word0/1/FFFFFFFF is a declared component input, not LoadFile provenance.
Loaded model destruction, the full font resource format, physical ADC/IRQ
behavior and a complete USB application's exit remain separate acceptance.

The test retains the original modal path's changed intermediate heap metadata.
It does not mask it or require an incorrectly identical pre-parent heap after
destroying only the parent. Real TerminateGUI must release all heap entries
before another GUI initialization; the complete raw records agree across all
three implementations. Only physical block R4/return bridges may supply
results; ordinary calls execute normally and are never backfilled.

The existing fixed compiler, original firmware/NAND inputs, alpha.28 and root
source/indexes are unchanged. This one additional original entry is not a
whole-system, complete PEN or complete USB recovery claim.
