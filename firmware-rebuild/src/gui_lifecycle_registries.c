/* SPDX-License-Identifier: Apache-2.0 - fixed heap, timer and font ownership. */
#include "gui_lifecycle_internal.h"
#include "fs_stream_abi.h"

LIFE_FN(native_gui_lifecycle_InitTimers)
unsigned native_gui_lifecycle_InitTimers(void)
{for(unsigned i=0;i<=15;++i)LIFE_WORD(0x229371c+i*4)=0;return 1;}
LIFE_FN(native_gui_lifecycle_TerminateTimers)
unsigned native_gui_lifecycle_TerminateTimers(void)
{
    for(unsigned i=0;i<=15;++i){
        unsigned record=LIFE_WORD(0x229371c+i*4);
        if(record)native_runtime_free(record);
        LIFE_WORD(0x229371c+i*4)=0;
    }
    return 1;
}
LIFE_FN(native_gui_lifecycle_InitNotifyHeap)
unsigned native_gui_lifecycle_InitNotifyHeap(void)
{native_gui_InitBlockDataHeap((volatile BlockHeap*)0x2293708,32,64);return 1;}
LIFE_FN(native_gui_lifecycle_TerminateNotifyHeap)
void native_gui_lifecycle_TerminateNotifyHeap(void)
{native_gui_DestroyBlockDataHeap((volatile BlockHeap*)0x2293708);}
LIFE_FN(native_gui_lifecycle_InitMenuPools)
unsigned native_gui_lifecycle_InitMenuPools(void)
{
    native_gui_InitBlockDataHeap((volatile BlockHeap*)0x2292f18,20,2);
    native_gui_InitBlockDataHeap((volatile BlockHeap*)0x2292f28,44,16);
    native_gui_InitBlockDataHeap((volatile BlockHeap*)0x2292f38,52,4);return 1;
}
LIFE_FN(native_gui_lifecycle_TerminateMenuPools)
void native_gui_lifecycle_TerminateMenuPools(void)
{
    native_gui_DestroyBlockDataHeap((volatile BlockHeap*)0x2292f38);
    native_gui_DestroyBlockDataHeap((volatile BlockHeap*)0x2292f18);
    native_gui_DestroyBlockDataHeap((volatile BlockHeap*)0x2292f28);
}
LIFE_FN(native_gui_lifecycle_TerminateDesktopHeaps)
void native_gui_lifecycle_TerminateDesktopHeaps(void)
{
    native_gui_DestroyBlockDataHeap((volatile BlockHeap*)0x2293200);
    native_gui_DestroyBlockDataHeap((volatile BlockHeap*)0x22931f0);
}
LIFE_FN(native_gui_lifecycle_TerminateRawFonts)
void native_gui_lifecycle_TerminateRawFonts(void)
{
    native_runtime_free((unsigned)native_gui_font_raw_records);
    native_runtime_free((unsigned)native_gui_font_dev_records);
    native_gui_font_raw_records=0;native_gui_font_dev_records=0;
    /* Preserve the original stale optional FILE pointer after fclose. */
    if(native_gui_text_font_file)(void)native_fs_fclose(native_gui_text_font_file);
}
LIFE_FN(native_gui_lifecycle_ResetFontRegistry)
void native_gui_lifecycle_ResetFontRegistry(void)
{
    native_gui_font_mbc_head=0;native_gui_font_sbc_head=0;
    native_gui_font_sbc_count=0;native_gui_font_mbc_count=0;
}
LIFE_FN(native_gui_lifecycle_TerminateVBF)
void native_gui_lifecycle_TerminateVBF(void)
{native_runtime_free(LIFE_WORD(0x22930f0));LIFE_WORD(0x22930f0)=0;}
