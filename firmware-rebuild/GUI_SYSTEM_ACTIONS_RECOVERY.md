# Reusable GUI system actions

This checkpoint restores six complete bodies, not the whole GUI power/audio
backend. The four public SDK slots were checked against actual SDK offsetof
values and original runtime-table words:

| Original range | C provider | Exact interface |
| --- | --- | --- |
| 020369E4..02036A6A | native_gui_SaveScreen | unsigned char(void) |
| 02036A6A..02036B12 | native_gui_RestoreScreen | unsigned char(void) |
| 02036B4A..02036B80 | native_gui_WaitPainted | int(int) |
| 02036C3A..02036C6C | native_gui_Sys_ClearRepeatMsg | void(void) |
| 0203768C..020376B8 | native_gui_internal_RedirectCapturedMessage | private void(native_message*) |
| 02037A72..02037DC6 | native_gui_internal_PollMessage | private int(native_message*,native_addr32) |

The private poller is a complete one-pass message-acquisition body. Its
independent paint iterator is active23806CE/index23806CF/stack2293578;
blocking GetMessage keeps active23806CC/index23806CD/stack22933E8. The first
candidate's accidental sharing of these data objects was caught by raw
state comparison and corrected. It is not hidden by normalization.
Quit returns1 here, while blocking GetMessage returns0. Empty polling calls
the actual typed queue.wait_proc once and returns0. WaitPainted really
translates and dispatches messages until143 or the one-pass poll returns0.
All16 timer slots retain the factory flag selection/clearing policy.

The new sixteen-slot consumer exposed an existing SetTimer provider defect:
the pinned target compiler folded its variable complement mask into RL,
and registration above slot9 reused slot9 instead of filling slots10..15.
The failed target module and raw queue-state mismatch are retained. A
read-only sixteen-word table now supplies the slot bits in SetTimer,
KillTimer and AdvanceTimers. The selected entry count is unchanged by
these repairs. Their normal factory policy is unchanged; the new suite
also enters each repaired provider directly at the high slot. It does
not normalize the live timer windows, IDs, free bitmap or pending flags.
The actual failed and repaired module instructions are archived separately.

Save/restore use the actual C heap and synchronous hardware-copy provider.
The stack holds ten9600-byte captures. Restore returns the old depth while
leaving the stored depth decremented. Sys_ClearRepeatMsg clears exactly
nine bytes in the actual IAL keyboard state and repeat cache, plus its
cached-event type word. No new static writable data, BSS or assembly is
needed for these bodies.

Normal tests use the real GUI/Data1/GAL/font/heap/queue producers and a
legal SDK borderless main window, with a typed DefaultMainWinProc callback
created by actual BuildWindow/CreateMainWindow code. Exact+116 callback
fields are identity-qualified. Existing62/72 automatic-row/DMA guards are
retained unchanged. Caption bitmap rendering has a different explicit
source domain and is not falsely classified as one of those objects.
The first instrumented caption-window rejection is retained as evidence.
Queue fixtures use actual CleanupQueue/InitQueue. ThrowAwayMessages merely
invalidates entries and does not reset ring indices; its rejected fixture
and diagnostic output are retained.

The standard caller-owned runtime family has64 records:11 screen/repeat,
24 capture-routing,7 one-pass queue states,16 timer slots,3 repaired timer
providers and3 actual WaitPainted consumers. The existing GUI_event28
family additionally has68 records across its ordinary, queue and actual
event-consumer exercises. Repeated fresh runs do not add unique cases.

The orientation word23806D0 is not a pixel-depth setting. Orientation1
restore calls the existing explicit boot-display boundary at low address74.
An initial original-guest test lacked its initialization and exitedW00.
That failure is retained; the domain is blocked by entry guards74/1584 and
is not rerun or counted as a normal pass. Default-orientation restore is
covered. No display/boot result, PC or pixel is substituted.

GUI event imports62D26/678C8/680B8/67A02/679F8 remain the next task. Their
normal graph includes power/codec code, typed dynamic callbacks and low
IRAM. In particular old alias native_launcher_backend_audio at200867C is
a power/standby sequence: it clears PSR, changes SP and copies the original
3396-byte power IRAM image fromROM2000E54..2001B98 to1400..2144 before calling
1584. This source is known, but its CPU/wake/boot closure is not complete.
No original code array or returning fixture is introduced into C product
sources. The separate low-IRAM and NAND reports are read-only evidence.

The checkpoint remains a mixed recovery candidate. Whole-system C,
physical hardware, asynchronous interrupt races, every caption/boot mode,
and a complete task-stack bound are not accepted by these tests.
