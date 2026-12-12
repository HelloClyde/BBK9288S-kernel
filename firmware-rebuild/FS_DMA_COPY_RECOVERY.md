# Private filesystem copy helper

`native_fs_dma_copy` recovers the complete original range `020830B4..02083264`
(197 EXT-aware instruction records) from pinned factory input SHA-256
`767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b`.
The exact C interface is three unsigned C33 words returning unsigned. This
private helper has no documented public SDK relocation slot. Existing FAT
cache, directory, position and stream callers discard its returned word.

All alignment, byte/halfword/word copying, threshold selection, MMIO setup
and synchronous completion polling are C. Two small local CPU leaves read
PSR, write zero, and restore the saved PSR. They contain no copying policy,
embedded original body, opcode array, original-code jump or callback shim.
There are no ROS calls, callback dependencies, writable static data or BSS.

The original result is path dependent: size0..3 and the differing-parity
byte fallback return the initial destination; ordinary halfword/word paths
return their advanced destination; the DMA path returns its destination
after any alignment prefix. Preserve these results rather than assuming
the standard `memcpy` result. Negative signed addresses use the factory's
round-towards-zero remainder logic. The DMA threshold is remaining size
greater than511 after the prefix, not simply input size greater than511.

The DMA branch configures channel registers `48240..4824C`, requests start
at bit2 of `4029A`, and polls the channel enable bit until completion.
Its count is explicitly16 bits. Oversize counts, unmapped/null/high signed
addresses, invalid completion and overlapping source/destination regions
are retained in static analysis and are not executed as new original cases.

The standard runtime family `FS_DMA_copy` requires caller-owned fresh
original/linked/moved guests and disposes them after the family. It runs448
bounded cases: all16 source/destination low-two-bit alignment combinations
at26 lengths0..2048, plus32 self-copy cases. It compares complete guarded
RAM, actual returned words, MMIO state and ordinary callee-save/SP state.
It also seeds both initial PSR.IE states and verifies IE restoration on
every call. Ordinary C condition flags are caller-clobbered, not a public
return contract. The QEMU DMA engine actually executes; the host does not
copy a result, mark completion, change a return value or bypass a CALL.
All selected old original entry guards remain armed in both C guests.

Actual SDK headers compile the production TU to a byte-identical object.
Two positive ABI/layout assertions and three wrong ABI negatives pass.
The private type header is included by the existing filesystem traversal
header and the unified C type registry. The numeric native import is
removed; the actual recovered body is a selected provider.

The candidate remains a mixed recovery image. These helper cases do not
prove physical DMA/silicon timing, asynchronous IRQ behavior, a whole-task
stack bound, every filesystem consumer, or whole-system C completion.
Source ZIP fresh rebuild and repeated cases are reproducibility evidence,
not additional unique test cases. The canonical C841/alpha28 artifacts,
original input and NAND are unchanged.
