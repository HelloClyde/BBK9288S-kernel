# ROS memory-pool C recovery

Reference kernel SHA-256:
`767d4ac9f9c80a6c007014bbdfa6969bb3e12274b6a893da409982490265df9b`.
The independently compiled source is `src/kernel/ros/ros_memory_pools.c`; tests are
`tools/test_ros_memory_pools.py`. The private merge fragment is
`build/agent-pools/profile-fragment.json`.

## Verified procedures

All ranges below are half-open executable code, with no embedded data. Names
for exported functions follow SDK `RT_table/RT_OS.h`; the two query names and
private helper names describe recovered behavior and are not claimed as SDK
table exports.

| Procedure | Native range | C form |
| --- | --- | --- |
| vcre_mpl | 020931BE..0209320E | ordinary C |
| vcre_mpf | 0209320E..02093268 | ordinary C |
| tget_blk | 0209459C..020946B8 | service veneer + C body |
| rel_blk | 020946B8..02094784 | service veneer + C body |
| tget_blf | 02094784..02094882 | service veneer + C body |
| rel_blf | 02094882..0209494E | service veneer + C body |
| ref_mpl | 0209494E..02094A22 | service veneer + C body |
| ref_mpf | 02094A22..02094B28 | service veneer + C body |
| ipget_blk | 02094B52..02094B5C | ordinary C, timeout 0 |
| irel_blk | 02094B5C..02094B64 | ordinary C |
| ipget_blf | 02094B64..02094B6E | ordinary C, timeout 0 |
| irel_blf | 02094B6E..02094B76 | ordinary C |
| pool_shift_lower | 02094C80..02094CA0 | ordinary C descriptor moves |
| pool_shift_higher | 02094CA0..02094CC0 | ordinary C descriptor moves |
| pool_allocate | 02094CC0..02094D92 | ordinary C allocator/split |
| pool_release | 02094D92..02094E9A | ordinary C release/coalesce |

02093268..02093274 is a distinct system-status query and is not part of
vcre_mpf. 02094B76..02094C80 contains message-buffer helpers and belongs to the
message-buffer recovery. 02094E9A starts a different PSR/scheduler entry path.
Native decoded operands and targets are in `build/agent-pools/disassembly.txt`.

## Data and ABI

The pinned compiler and existing `native_runtime.h` establish 32-bit addresses,
32-bit unsigned words, and eight-byte `{data,size_flags}` records. ROS pool
state is a separately recovered 32-byte structure, not the runtime global
malloc state. Both have descriptors growing downward toward data growing
upward, but ROS uses **bit 31** as the allocated tag; runtime malloc uses bit 0.

| Pool offset | Width | Meaning established by loads/stores |
| ---: | ---: | --- |
| 0, 4 | word each | intrusive wait-list next/previous |
| 8 | word | aligned start; zero means nonexistent |
| 12 | word | aligned exclusive end / descriptor-table high bound |
| 16 | word | data frontier |
| 20 | word | descriptor-table low bound |
| 24 | word | descriptor count |
| 28 | word | fixed-block size, zero for vcre_mpl |

The eight ROM words used by the procedures are pointer roots, not arrays of
pool controls or initialization templates:

| ROM slot | Value | Users |
| --- | --- | --- |
| 02252400 | 0231A0F0 | vcre_mpl |
| 02252404 | 0231A1F0 | vcre_mpf |
| 02252458 | 0231A0F0 | tget_blk |
| 0225245C | 0231A0F0 | rel_blk |
| 02252460 | 0231A1F0 | tget_blf |
| 02252464 | 0231A1F0 | rel_blf |
| 02252468 | 0231A0F0 | ref_mpl |
| 0225246C | 0231A1F0 | ref_mpf |

Each API adds `32 * id`, with IDs 1..8. Thus the RAM variable-pool records are
0231A110..0231A210, fixed-pool records 0231A210..0231A310. Each ROM slot is
bound independently and dereferenced, preserving the native indirection.
The source asserts the pool and descriptor sizes/offsets with the C33 ABI.

Task waits use existing TCB state +63, wait flags +64, deadline +52, epoch +56,
and previously unnamed words +44 (caller output pointer) and +48 (requested
aligned size). Word access by verified byte offset avoids changing the shared
TCB header. Query output is three words for the variable pool: first waiter ID,
total free size, largest free size; the fixed query writes only its first two
words, preserving the caller's third word. First-waiter IDs use the same native
multiply/shift calculation as existing task-query recovery.

## Preserved behavior

Creation rounds start upward and end downward to a four-byte boundary. MPL
requires `start + 8 < end`, while MPF accepts `start + aligned_size + 8 == end`.
Creation sets the six pool words at +8..+28 and leaves the existing wait links
untouched. The exact unsigned wraparound comparisons are preserved.

Allocation first requires signed `(table_low - frontier) > 7`, even before
examining a reusable descriptor. It scans descriptors from end-8 downward,
uses the first free record large enough, sets bit 31, splits a larger record,
and shifts lower table records to create space. An exact fit does not add a
descriptor. Fresh frontier allocation needs payload plus eight descriptor
bytes; the private helper preserves native signed comparisons and accepts raw
sizes without public-API validation. The common allocator is C, not an import.

Release scans for the data address, clears bit 31, and merges the preceding
and following free records with the native table-shift order. Releasing the
tail reduces count, moves table_low up, and rolls frontier back; it can also
reclaim its immediately preceding free record. The dead previous descriptor
is not rewritten during that tail case. No allocated-bit or alignment check
is added to the native release helper. Public release validates the pool and
data interval before invoking it. Unknown data returns -1 privately, -33
publicly. These details differ from the existing runtime heap implementation.

Blocking get checks context before ID/parameter validation, permits timeout 0
polling in interrupt/dispatch-disabled context, and reports -85 on exhausted
poll. Non-poll exhaustion sets wait bit 512 (MPL) or 1024 (MPF), records output
pointer and size, appends the task to the pool wait queue, optionally inserts
its deadline (with epoch rollover), then schedules. Release scans all waiting
tasks in order, can skip a large request while servicing smaller ones, clears
its own wait bit, removes timers, and moves successful tasks to their priority
ready queue. Native release writes zero to the saved frame's first word
**unconditionally**, including when the waiting TCB context flag is one; the C
code keeps this behavior. Scheduling occurs once after scanning a nonempty
wait list, including a scan that wakes no tasks.

Queries preserve native accounting differences. An empty variable pool reports
the entire interval as total free and interval-8 as largest. A pool with
descriptors reports table/data slack plus free-record payload; largest starts
at signed slack-8. Fixed free capacity includes a descriptor cost for new
frontier blocks and counts reusable record payload in fixed-size units. Query
counts and field writes are C; no original query body is retained.

## Dependencies, CPU boundary and checks

Observed result: **PASS, 232 three-way cases across all 16 procedures**.
Both separately linked placements contain 2016 bytes. Verified code-span hashes,
all eight ROM root values/hashes, and RAM/descriptor field classification are
recorded in `build/agent-pools/data-classification.json`.

The independent fragment explicitly imports only the already recovered queue
move/remove, timer insert and scheduler entries at 02092A58, 02092AA6,
02092AE6, 02094EA6. Private tests resolve these imports to the original image;
a combined profile resolves them to their recovered C implementations. All
pool helpers and wrappers are compiled from this source. The six service
veneers use the existing exact `service_reti` template, with no new CPU
template, data field or algorithm in assembly.

Run `python tools/test_ros_memory_pools.py`. It loads only the 2016-byte C
module into two private factory-image guests, at 02396000 and 02700000, and
compares against a third factory guest. The focused suite covers all 16
entries: ID/error precedence, bounds/alignment/wraparound, overlapping table
shifts, raw allocator edge sizes, allocation sequences, split/exact reuse,
all coalescing directions and tail reclaim, polling, finite/permanent waits,
tick/epoch rollover, query layouts and first waiter, four ISR wrappers, and
multiple real queue/timer wakeups. It also preserves the no-descriptor-slack
reuse rejection and verifies two actual successful wakes followed by an
unsatisfied third task.

Poisoned pool buffers, outputs, neighboring RAM and complete globals are
compared after every operation; sequences keep real state between API calls.
Public service PSRs and callee-saved registers/SP are exact. Queue helpers use
current TCB +68 as private PSR scratch; only its low four arithmetic CCR bits
are normalized, with raw values retained. Scheduler return fixtures are named
in the evidence; the suite does not claim real blocking/resumption or a
whole-system cold-start proof. No NAND, device, GUI, USB host, SD flow, complete
system suite, or package is exercised.

Validation receipts are `build/agent-pools/validation/ROS-memory-pools-validation.json`
and `cases.json.gz`. Exact compiled CPU templates plus own-frame checks of all
16 entries at both placements are separately recorded in
`build/agent-pools/CPU-and-own-frame-validation.json`; this is not a transitive
system stack bound. Shared profiles, public headers and shared test/audit
tools are unchanged by this batch.

本轮交叉审查核对了原厂 unsigned 创建边界、signed descriptor/frontier gate、free 尺寸和 coalesce／tail 次序，未发现阻塞整合的源码问题。232 例输出位于独立缓冲，尚未执行输出与池／descriptor 元数据重叠的别名用例；调度返回夹具也不证明真实池等待任务恢复。最终统一测试使用各实现的 C queue／timer provider，区别于独立模块的原厂 imports。
