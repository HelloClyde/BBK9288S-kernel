# Charset/menu painter and MessageBox natural integration

The integration is C1259 source7c4bfc... plus frozen MessageBox13, controls'
ClipRectIntersect single-TU algorithm32617320..., two display/image entries,
and a borrowed GAL FocusRect draft body5ab5ff49... with dependency includes
adapted. Only the last four entries GetSysCharset2032ECC, menu item sizing
202B6F0, item paint202B794 and whole menu-bar paint202BC8A belong to Menu4.
The exact parents and every borrowed source digest are outside in manifests.
Do not count borrowed/shared providers twice in a root merge.

2032ECC is SDK GetSysCharset (GUI offset0474), not a desktop bitmap getter.
It reads default MBC or fallback SBC DevFont.charset_ops+92 and charset.name+12.
Exact SDK const signed char* result and offsets are checked;2 actual source
TUs forced through realSDK compile byte-equal. Menu item44 is a private storage
layout with verified flags4/state8/images16,20/text28/cache32/next40; other
named storage words are opaque in this component, not constructor semantics
or a nominal alias of a published SDK MenuItemInfo.

51 ordinary original/linked/moved records cover text, bitmaps, separators,
owner-draw in/out width, mixed bitmap/text, both bitmap states, linked menus,
invalid menu headers and clipping, with real Font/GAL/GC/framebuffer output.
The factory first owner-draw menu item consumes an unwritten automatic width;
C initializes that local once to zero and retains subsequent item in/out
behavior.3 raw prior-stack observations expose cache width/painter arguments.
They are explicit public corrections, never padding or ordinary equal cases.
Menu creation/edit/track lifecycle is not claimed restored by these3 painters.

Seven natural MessageBox scenarios execute actual Data1/GUI/Font/GAL/GC,
window/control/focus, GetMessage/Translate/Dispatch, destruction and TermGUI,
with old recovered-body guards and read-only native-import entry inventory.
Esc9, actual focused button Enter1, character n7, timer-message consumption0,
Close2, filtered input closing a real allocated HWND with a compiled SDK C
receiver, and actual heap exhaustion(-1) pass three-way pixels/heap/providers.
The timer is posted normally to test consumption, not a wall-clock expiry.
The IME receiver tests real dispatch/CloseIME and filtered restore's early
return; the native IME application and reopen path are NOT claimed restored.
OOM uses actual malloc exhaustion, verifies busy flag and unchanged live heap,
then releases held allocations. No natural function-return stub or active
register/PC/frame injection is used. Every tested path has zero native-import
entries; all possible system/application paths are not claimed completeC.

MemToScreen's orientation-nonzero low0074 boot ABI is still unclosed and is
excluded from ordinary portrait proof. No new business ASM or original-code
instruction arrays are added. No physical9288S/V600 run or total task-stack
bound is claimed. The original source/NAND/alpha28 inputs stay read-only.
