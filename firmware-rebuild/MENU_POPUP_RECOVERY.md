# Menu bar and popup native boundaries

The selected new functions are eight menu-bar/clear-hilite entries and eighteen
popup functions, including the two independent painting bodies. Existing
TrackPopupMenu (0202D374..0202D3E0), TrackMenuBar (0202D3E0..), menu paint3,
GetSysCharset, MenuSupport4, and canonical controls SaveScreenBox are reused and
must not be counted again. The independent 0202C682 clear-hilite entry has28
instructions and is recovered despite being absent from the direct closure.
The actual SDK WindowToScreen at02030C26..02030C4E is an additional19-instruction
C dependency. The old import name backend_ClientToScreen was misleading; this
entry adds outer origins4/8 through parent188. The existing public ClientToScreen
at02030BD6 adds client origins20/24 and cannot substitute for it. This extra C
dependency brings this scoped increment to27, rather than counting an old wrapper.

The52-byte tracking allocation has rectangle0/4/8/12, menu16, menu-bar handle20,
bar index24, selected item28, owner window32, flags36, saved background40,
previous44, next48. The44-byte menu item cached_width field32 is a popup row
height in the popup consumers. Its meaning is distinct from the menu-bar width
cache. Existing creation and typed allocation providers remain the only producers.

Ordinary differential inputs include actual InitGUI/GAL/font/heap setup, actual
SDK window callbacks and public menu allocation, insertion, rendering and tracking.
No function-result substitute, output mask, active register/PC/frame edit, or
replacement of a selected recovered body is permitted. Read-only entry observers
step the real first instruction; they do not supply results. Code identities are
checked only at traced typed records, not masked as arbitrary matching words.

Original first owner-draw local dimensions can be uninitialized. The C local size
is defined to zero. That correction is explicit and excluded from the ordinary
original-equivalence set; normal text/bitmap/separator input domains are compared.
Invalid handles, allocation-failure dereferences, callback-driven deletion of a
record still borrowed by its caller, and nonsensical linked-list/cyclic records
are static audit domains and are not triggered against the factory implementation.

Flag1000 ownership is a separate static concern. Key/MouseDown/MouseUp call
SendMessage(desktop,FC,0,1), whose manager closes the menu, calling EndTrack;
EndTrack conditionally destroys the incoming menu when flag1000 is set. The
input function also conditionally calls DestroyMenu afterward. The static path
therefore contains two destruction calls on the saved handle. This unsafe factory
domain is not dynamically reproduced, and its behavior is not accepted as safe by
ordinary equivalence. Safe flags0 and2000 cover normal and system-command routing.
This family retains the observed native policy rather than silently inventing a
new ownership contract.

No whole-system completion, physical9288S/V600 startup, exhaustive transitive
stack bound, or general owner-draw/foreign callback lifetime safety is asserted.
