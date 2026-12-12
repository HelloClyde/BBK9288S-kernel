# Menu support four-entry recovery

GetSysCCharWidth20330C4 uses the actual MBC DevFont name (not GetSystemFont).
GetSysTabbedTextExtent20330E0 preserves all seven native control-code branches,
two-high-byte stepping, maximum width, newline/VT height and eight-column tabs.
It does not invent a height for a string without line advance. SaveCoveredScreenBox
2026F44 uses actual malloc and the shared SaveScreenBox; PutSavedBoxOnScreen2026F8A
resets physical clipping and dispatches the typed GAL PutBox, reloading the output
table after SetClipping. Public SDK types and callback selectors are checked.

84 ordinary three-way records use 15 real generated DevFonts, 65 text cases,
and four actual full screen-buffer capture/restore pairs. No result callbacks or
old implementation fallbacks are supplied for the subjects. Source4 is not the
complete menu lifecycle. Input overflow, invalid pointers, output-table absence
and other original unsafe domains are audited statically, not triggered here.

The old C1280 ancestor receives one separately owned SaveScreenBox dependency
from controls' frozen CaretGDI10. This is not a fifth newly recovered entry.
The root merge must reuse that owner's provider once. Only the four new entries,
their public header and two explicit old caller data adapters form this delta.
The extent adapter copies between nominal SDK and legacy local records; no
function-pointer cast or mask changes the callback ABI or observed output.

Build tools/build_system_c.py --out firmware-rebuild/build/MenuSupport1285-v4
with pinned external SOURCE/QEMU/TOOLCHAIN/SDK environment inputs. Then run
tools/verify_menu_support_sdk.py and tools/test_menu_support.py --build
MenuSupport1285-v4 --out ordinary. Normal portrait display still has the separately
reported fixed0074 nonzero-orientation boundary. Physical boards are untested;
the mixed whole-system candidate is not complete system C recovery.
