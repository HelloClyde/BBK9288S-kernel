/* SPDX-License-Identifier: Apache-2.0
 * Complete original allocation/copy policy, not an old-entry wrapper. */
#include "native_screen_layout.h"
#include "native_dictionary_snapshot.h"
#include "native_dictionary_apps.h"
#undef FN
#include "gui_gal_driver_completion.h"
DICT_FN(native_dictionary_AllocateSnapshot)
unsigned native_dictionary_AllocateSnapshot(void)
{
    unsigned snapshot=native_runtime_malloc(BBK_LCD_DICTIONARY_BYTES);
    if(!snapshot)return 0;
    const volatile unsigned char *source=(const volatile unsigned char*)DICT_WORD(BBK_LCD_SHADOW_ADDR);
    native_gui_hw_CopyBytes(source,(volatile unsigned char*)snapshot,BBK_LCD_DICTIONARY_BYTES,0x77000000u);
    return snapshot;
}
DICT_FN(native_dictionary_RestoreSnapshot)
void native_dictionary_RestoreSnapshot(unsigned snapshot)
{
    volatile unsigned char *destination=(volatile unsigned char*)DICT_WORD(BBK_LCD_SHADOW_ADDR);
    native_gui_hw_CopyBytes((const volatile unsigned char*)snapshot,destination,BBK_LCD_DICTIONARY_BYTES,0x77000000u);
    destination=(volatile unsigned char*)DICT_WORD(BBK_LCD_FRONT_ADDR);
    native_gui_hw_CopyBytes((const volatile unsigned char*)snapshot,destination,BBK_LCD_DICTIONARY_BYTES,0x77000000u);
}
