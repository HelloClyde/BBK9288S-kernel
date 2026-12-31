/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_LYRIC_LOAD_H
#define NATIVE_AUDIO_LYRIC_LOAD_H
#include "native_audio_lyric.h"
#include "native_runtime.h"
typedef int (*native_runtime_compare)(const void *,const void *);
void native_runtime_qsort(void *,unsigned,unsigned,native_runtime_compare);
void native_runtime_swap_bytes(unsigned,unsigned,unsigned);
int native_runtime_tolower(int);
unsigned native_audio_LoadLyrics(unsigned,unsigned);
unsigned native_audio_ParseLyrics(unsigned);
int native_audio_LyricCompare(const void *,const void *);
int native_audio_LyricKey(unsigned,unsigned);
int native_audio_LyricChar(void);
unsigned native_audio_LyricLine(unsigned,unsigned);
void native_audio_SortLyrics(void);
void native_audio_JoinLyrics(void);
unsigned native_runtime_isalpha(unsigned);
int native_format_digit_character(unsigned);
int native_gui_font_Atoi(const signed char *);
#endif
