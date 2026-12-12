/* SPDX-License-Identifier: Apache-2.0
 * Complete original allocation/copy policy, not an old-entry wrapper. */
#include "native_dictionary_snapshot.h"
DICT_FN(native_dictionary_AllocateSnapshot)
unsigned native_dictionary_AllocateSnapshot(void)
{
    unsigned snapshot=native_runtime_malloc(0x2260u);
    if(!snapshot)return 0;
    const volatile unsigned char *source=(const volatile unsigned char*)DICT_WORD(0x226809cu);
    native_gui_hw_CopyBytes(source,(volatile unsigned char*)snapshot,0x2260u,0x77000000u);
    return snapshot;
}
DICT_FN(native_dictionary_RestoreSnapshot)
void native_dictionary_RestoreSnapshot(unsigned snapshot)
{
    volatile unsigned char *destination=(volatile unsigned char*)DICT_WORD(0x226809cu);
    native_gui_hw_CopyBytes((const volatile unsigned char*)snapshot,destination,0x2260u,0x77000000u);
    destination=(volatile unsigned char*)DICT_WORD(0x2268098u);
    native_gui_hw_CopyBytes((const volatile unsigned char*)snapshot,destination,0x2260u,0x77000000u);
}
