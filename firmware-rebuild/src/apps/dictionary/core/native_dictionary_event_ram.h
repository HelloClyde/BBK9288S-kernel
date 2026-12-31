/* SPDX-License-Identifier: Apache-2.0
 * The dictionary's single current GUI event and the lookup context
 * shared by the result, article and selection windows. The high half
 * of WP is a separate halfword read after the modal window returns.
 */
#ifndef NATIVE_DICTIONARY_EVENT_RAM_H
#define NATIVE_DICTIONARY_EVENT_RAM_H
#include "native_subsystems.h"
extern volatile native_message native_dictionary_current_event;
extern volatile unsigned short native_dictionary_viewer_mode;
extern volatile unsigned native_dictionary_voice_index[16];
extern const char *volatile native_dictionary_help_text;
extern volatile unsigned char native_dictionary_active_subsource;
#define BBK_DICT_CURRENT_EVENT 0x22f5c0cu
#define BBK_DICT_EVENT_FIELD(m) (BBK_DICT_CURRENT_EVENT+__builtin_offsetof(native_message,m))
#define BBK_DICT_EVENT_WP_HIGH (BBK_DICT_EVENT_FIELD(wp)+sizeof(unsigned short))
#define BBK_DICT_VIEWER_MODE 0x22f5c28u
#define BBK_DICT_VOICE_INDEX(i) (0x22f5c2cu+sizeof(native_dictionary_voice_index[0])*(i))
#define BBK_DICT_HELP_TEXT 0x22f5c78u
#define BBK_DICT_ACTIVE_SUBSOURCE 0x22f5c7cu
_Static_assert(sizeof(native_dictionary_current_event)==28 && BBK_DICT_EVENT_FIELD(message)==0x22f5c10u &&
               BBK_DICT_EVENT_WP_HIGH==0x22f5c16u && BBK_DICT_CURRENT_EVENT+sizeof(native_message)==BBK_DICT_VIEWER_MODE,
               "current event and following viewer mode");
_Static_assert(sizeof(native_dictionary_voice_index)==64 && BBK_DICT_VOICE_INDEX(2)==0x22f5c34u &&
               BBK_DICT_VOICE_INDEX(3)==0x22f5c38u,"the two swapped voice-index entries");
#endif
