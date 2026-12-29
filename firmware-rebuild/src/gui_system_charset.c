/* SPDX-License-Identifier: Apache-2.0 - original 02032ECC GetSysCharset. */
#include "native_gui_system_charset.h"
#include "native_gui_font_lifecycle.h"

_Static_assert(offsetof(TextLogFont,sbc_devfont)==64 && offsetof(TextLogFont,mbc_devfont)==68,"system font");
_Static_assert(offsetof(TextDevFont,charset_ops)==92 && offsetof(TextCharsetOps,name)==12,"charset name");

__attribute__((used,noinline,section(".c_native_gui_GetSysCharset")))
const signed char *native_gui_GetSysCharset(void)
{
    volatile TextLogFont *font=&native_gui_font_system_logfont;
    unsigned device=(unsigned)font->mbc_devfont;
    if(!device)device=(unsigned)font->sbc_devfont;
    /* Keep the guest's 32-bit address arithmetic, including its low-memory
     * reads if lookup runs before the default fonts are installed. */
    unsigned ops=*(volatile unsigned*)(device+offsetof(TextDevFont,charset_ops));
    return *(const signed char *volatile*)(ops+offsetof(TextCharsetOps,name));
}
