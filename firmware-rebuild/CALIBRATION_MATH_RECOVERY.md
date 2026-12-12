# Three-point calibration computation recovery

This isolated C1453 candidate descends from the immutable C1451 source archive
SHA-256 `36945790e315ee091a46f3f77885203eb9327bfb716a73be7e07876b83734350`.
Its two new complete C bodies are not a complete hardware calibration port.

* `native_input_ComputeCalibration`, original `02008BB4..02008F86`, consumes
  three consecutive pairs of unsigned 16-bit samples. It evaluates each middle
  point's deviation, rejects a magnitude greater than 512, derives horizontal
  and vertical scale from adjacent spans (64 and 96 display units), averages
  those scales, rejects horizontal scale below 32 or vertical scale below 22,
  and commits only on success. It writes scale words to `02292318/31C` and
  `00003FD0/3FD4`, and the middle sample to `00003FCC/3FCE`. Those low addresses
  are data, not execution of the still unresolved low-IRAM code.
* `native_runtime_DoubleAbsolute`, original `020954B0..020954BA`, preserves the
  low word and clears only the high word's sign bit, including signed zero,
  infinities and NaN payloads. The private ABI carries raw integer word pairs.

The implementation calls the already recovered ordinary soft-arithmetic
providers through their declared C contracts; it does not use host C floating
expressions, indirect casts, numeric native imports, opcode arrays or new ASM.
The original unsigned sample conversion through signed-16 plus 65536 is kept.

The standard `Input_calibration_math2` family owns and disposes three fresh
guests, validates live linked/moved module ownership, guards every selected old
C entry in both C guests, and guards unresolved calibration/power/low-IRAM
entries in all roles. Its 126 cases cover 106 finite sample arrays and 20 raw
double words. Sample buffers, surrounding guards, persistent data sentinels,
ordinary callee saves and stack balance are checked. Actual provider-entry
observations include all ten recovered soft dependencies. An independent
Fraction reference checks the exact finite values with the factory's truncated
binary32 arithmetic; it does not substitute for strict three-way comparison.

The first reference used IEEE nearest-even rounding and failed after 84 passed
records at a non-exact division by 96, before recording a full failing result.
That source, log and failure receipt remain preserved. Static inspection of
the existing soft divide established its 25 quotient bits and unrounded final
shifts. The replacement rational reference uses truncation toward zero; it
does not copy guest output, apply a tolerance or normalize a differing result.
A second reference-only run had a Python Fraction constructor error and is
also retained. Neither failure changed the product C source or image.

The third run passed all 126 exact result/data comparisons but failed an
over-strict final entry-count equality: the original six-byte float SUB
footprint flips R7's sign and falls through into public ADD; the already
recovered C SUB contains the shared policy without entering public C ADD.
The final audit retains the raw counts and checks every original SUB→ADD
pair's adjacency, unchanged SP/R6 and exact R7 sign flip. All other entry
counts must match, as must both C traces. No guest result is normalized.
The r3 driver's original receipt and contemporaneous test source were not
retained separately before r4; its actual failure log and complete raw
three-way records remain, and are not mislabeled as a complete pass.

Both functions are private: no genuine public SDK slot is asserted. The SDK
tool forces fixed genuine SDK headers into both complete production TUs and
requires identical product objects, plus exact positive and negative private
ABI probes. The code/data/BSS/own-frame budget is recorded separately; own
frames do not prove the complete transitive/interrupt stack budget.

Still open: the real sample producer and blocking capture in `02008950`, event
servicing in `0200881E`, GUI calibration orchestration `020092CA`, power entry
`0200867C`, low-IRAM `14/74/1584`, and physical touch/retention behavior on
BBK 9288S and BBK V600. None is replaced with an empty return or result fixture.
There is no NAND write, true-device acceptance, canonical promotion, alpha.28
change or claim of a complete all-C system in this candidate.
