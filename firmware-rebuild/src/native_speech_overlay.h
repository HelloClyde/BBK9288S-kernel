/* SPDX-License-Identifier: Apache-2.0
 * Working view of the decoder after the speech overlay is installed.
 * The reset template and lookup tables have the same member offsets in
 * their load image and in IRAM. The loader copies code and data together.
 */
#ifndef NATIVE_SPEECH_OVERLAY_H
#define NATIVE_SPEECH_OVERLAY_H
#include "native_speech_layout.h"

enum {
    SPEECH_IRAM_START = 0x800,
    SPEECH_LOAD_BIAS = 0x020014f6,
    SPEECH_STATE_BASE = 0x2916,
    SPEECH_TABLE_BASE = SPEECH_STATE_BASE + sizeof(struct SpeechInitialState),
    SPEECH_IRAM_END = SPEECH_TABLE_BASE + sizeof(struct SpeechTables),
    SPEECH_LOAD_START = SPEECH_IRAM_START + SPEECH_LOAD_BIAS
};
_Static_assert(SPEECH_TABLE_BASE==0x2dbc && SPEECH_IRAM_END==0x3194 &&
               SPEECH_LOAD_START==0x02001cf6 && SPEECH_IRAM_END+SPEECH_LOAD_BIAS==0x0200468a,
               "decoder overlay boundaries");

_Static_assert(offsetof(struct SpeechInitialState,excitation_frame)==
               offsetof(struct SpeechInitialState,excitation_history)+154*sizeof(short),
               "contiguous pitch history");
_Static_assert(offsetof(struct SpeechInitialState,past_lsf)==
               offsetof(struct SpeechInitialState,spectral_errors)+10*sizeof(short),
               "spectral reset boundary");
_Static_assert(offsetof(struct SpeechInitialState,pitch_state)==
               offsetof(struct SpeechInitialState,past_lsf)+10*sizeof(short),
               "mean-vector copy boundary");
#define SPEECH_STATE (*(volatile struct SpeechInitialState *)SPEECH_STATE_BASE)
#define SPEECH_ADDR(member) (SPEECH_STATE_BASE + offsetof(struct SpeechInitialState,member))
#define SPEECH_TABLE_ADDR(member) (SPEECH_TABLE_BASE + offsetof(struct SpeechTables,member))
/* Walk history arrays by halfword while keeping the induction variable
 * in the IRAM address domain on C33. */
#define SPEECH_ELEMENT(member,i) (*(volatile short *)((int)SPEECH_ADDR(member) + 2*(i)))
#define SPEECH_VECTOR(member) ((short *)SPEECH_ADDR(member))
#define SPEECH_TABLE(member) ((const short *)SPEECH_TABLE_ADDR(member))

/* The packed template starts at a halfword boundary, while the installed
 * word fields themselves are all 4-byte aligned. Preserve the actual width
 * of every volatile load/store, including low-half reads of receive_state. */
#define SPEECH_WORD(member) (*(volatile unsigned *)SPEECH_ADDR(member))
#define SPEECH_INT(member) (*(volatile int *)SPEECH_ADDR(member))
#define SPEECH_RECEIVE_LOW (*(volatile short *)SPEECH_ADDR(receive_state))
#define SPEECH_ASSERT_WORD(member) \
    _Static_assert(!(SPEECH_ADDR(member)&3) && sizeof(SPEECH_STATE.member)==4,#member)
SPEECH_ASSERT_WORD(excitation);
SPEECH_ASSERT_WORD(noise_seed);
SPEECH_ASSERT_WORD(receive_state);
SPEECH_ASSERT_WORD(last_mode);
SPEECH_ASSERT_WORD(input);
SPEECH_ASSERT_WORD(length);
SPEECH_ASSERT_WORD(position);
SPEECH_ASSERT_WORD(overflow);
#undef SPEECH_ASSERT_WORD

#endif
