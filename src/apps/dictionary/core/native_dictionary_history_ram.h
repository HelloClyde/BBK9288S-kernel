/* SPDX-License-Identifier: Apache-2.0
 * Both the startup copy and the history cache use this 8-byte handle.
 * The ready flag is one byte. The original leaves the pointer after free.
 */
#ifndef NATIVE_DICTIONARY_HISTORY_RAM_H
#define NATIVE_DICTIONARY_HISTORY_RAM_H
struct DictHistory {
    unsigned cache;
    unsigned char ready, reserved5[3];
};
extern volatile struct DictHistory native_dictionary_history_handle;
#define BBK_DICT_HISTORY(m) (0x238aedcu+__builtin_offsetof(struct DictHistory,m))
_Static_assert(sizeof(native_dictionary_history_handle)==8 && BBK_DICT_HISTORY(ready)==0x238aee0u,"history state");
#endif
