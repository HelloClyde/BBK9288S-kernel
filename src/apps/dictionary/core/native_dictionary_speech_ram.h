/* SPDX-License-Identifier: Apache-2.0
 * CPU bridge destinations stay fixed across C placements. bytes and
 * saved_sp are written by the IRAM stack switch, not by an extra C copy.
 */
#ifndef NATIVE_DICTIONARY_SPEECH_RAM_H
#define NATIVE_DICTIONARY_SPEECH_RAM_H
#include "native_audio_open_param.h"
struct NativeDictionarySpeechRam {
    unsigned offset, bytes, pcm;
    native_audio_open_param parameters;
    unsigned stream, saved_sp;
};
extern volatile struct NativeDictionarySpeechRam native_dictionary_speech;
#define BBK_DICT_SPEECH(m) (0x22f851cu+__builtin_offsetof(struct NativeDictionarySpeechRam,m))
_Static_assert(sizeof(native_dictionary_speech)==52 && BBK_DICT_SPEECH(bytes)==0x22f8520u &&
               BBK_DICT_SPEECH(pcm)==0x22f8524u && BBK_DICT_SPEECH(parameters)==0x22f8528u &&
               BBK_DICT_SPEECH(stream)==0x22f8548u && BBK_DICT_SPEECH(saved_sp)==0x22f854cu,
               "C and stack switch destinations");
#endif
