/* SPDX-License-Identifier: Apache-2.0 - native 0203A008..0203A044.
 * The factory byte-string format advances two bytes on any high-bit lead.
 * The real SDK _IsHalfHz slot0x6B0 points here; the exact signed offset and
 * mutable byte-pointer contract were verified, not inferred from its name. */
#include "native_gui_text_byte_boundary.h"
unsigned native_runtime_strlen(unsigned);
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
FN(native_gui_text_ByteBoundary)
int native_gui_text_ByteBoundary(unsigned char *text,int position)
{
    unsigned length=native_runtime_strlen((unsigned)text),offset=0;
    for(;;){
        if(offset==(unsigned)position)return 0;
        if(offset>(unsigned)position)return 1;
        if(offset>=length)return 2;
        offset+=(text[offset]&128u)?2u:1u;
    }
}
