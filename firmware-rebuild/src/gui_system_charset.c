/* SPDX-License-Identifier: Apache-2.0 - original 02032ECC GetSysCharset. */
#include "native_gui_system_charset.h"
#define WORD(a) (*(volatile unsigned*)(a))
__attribute__((used,noinline,section(".c_native_gui_GetSysCharset")))
const signed char *native_gui_GetSysCharset(void)
{
    unsigned device=WORD(0x22930e4);
    if(!device)device=WORD(0x22930e0);
    unsigned charset=WORD(device+92u);
    return *(const signed char *volatile*)(charset+12u);
}
