/* SPDX-License-Identifier: Apache-2.0 - explicit private glyph ABI. */
#ifndef NATIVE_INPUT_GLYPH_H
#define NATIVE_INPUT_GLYPH_H
/* Legacy raw entry: R6=code,R7=size, and implicit unsigned inputs R0=index,
 * R2=fallback byte count. Preserves ordinary R0..R3 and caller SP/return PC.
 * New ordinary C callers use the complete four-argument body below.
 */
const unsigned char *native_input_GetGlyph(unsigned code,unsigned size);
const unsigned char *native_input_GetGlyph_body(unsigned code,unsigned size,unsigned initial_index,unsigned initial_bytes);
int native_input_DrawDoubleByteGlyph(unsigned x,unsigned y,unsigned code);
#endif
