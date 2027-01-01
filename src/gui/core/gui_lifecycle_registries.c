/* SPDX-License-Identifier: Apache-2.0 - fixed heap, timer and font ownership. */
#include "gui_lifecycle_vbf.h"
#include "desktop_abi.h"
#include "native_gui_heap_storage.h"
#include "fs_stream_abi.h"

LIFE_FN(native_gui_lifecycle_InitTimers)
unsigned native_gui_lifecycle_InitTimers(void)
{for(unsigned i=0;i<QUEUE_TIMER_SLOTS;++i)native_gui_desk_timers[i]=0;return 1;}
LIFE_FN(native_gui_lifecycle_TerminateTimers)
unsigned native_gui_lifecycle_TerminateTimers(void)
{
    for(unsigned i=0;i<QUEUE_TIMER_SLOTS;++i){
        volatile GuiTimer *record=native_gui_desk_timers[i];
        if(record)native_runtime_free((unsigned)record);
        native_gui_desk_timers[i]=0;
    }
    return 1;
}
LIFE_FN(native_gui_lifecycle_InitNotifyHeap)
unsigned native_gui_lifecycle_InitNotifyHeap(void)
{native_gui_InitBlockDataHeap(&native_gui_notify_heap,sizeof(native_gui_notify_fields),QUEUE_NOTIFY_BLOCKS);return 1;}
LIFE_FN(native_gui_lifecycle_TerminateNotifyHeap)
void native_gui_lifecycle_TerminateNotifyHeap(void)
{native_gui_DestroyBlockDataHeap(&native_gui_notify_heap);}
LIFE_FN(native_gui_lifecycle_InitMenuPools)
unsigned native_gui_lifecycle_InitMenuPools(void)
{
    native_gui_InitBlockDataHeap(&native_gui_menu_bar_pool,20,2);
    native_gui_InitBlockDataHeap(&native_gui_menu_item_pool,44,16);
    native_gui_InitBlockDataHeap(&native_gui_menu_tracking_pool,52,4);return 1;
}
LIFE_FN(native_gui_lifecycle_TerminateMenuPools)
void native_gui_lifecycle_TerminateMenuPools(void)
{
    native_gui_DestroyBlockDataHeap(&native_gui_menu_tracking_pool);
    native_gui_DestroyBlockDataHeap(&native_gui_menu_bar_pool);
    native_gui_DestroyBlockDataHeap(&native_gui_menu_item_pool);
}
LIFE_FN(native_gui_lifecycle_TerminateDesktopHeaps)
void native_gui_lifecycle_TerminateDesktopHeaps(void)
{
    native_gui_DestroyBlockDataHeap(&native_gui_visible_clip_heap);
    native_gui_DestroyBlockDataHeap(&native_gui_window_clip_heap);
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
{native_runtime_free((unsigned)native_gui_vbf_device);native_gui_vbf_device=0;}

/* Bar records and popup items use distinct 2-slot and 16-slot pools.
 * The existing lifecycle performs the allocation and release. */
__attribute__((used,aligned(4),section(".bss.native_gui_menu_bar_pool")))
__typeof__(native_gui_menu_bar_pool) native_gui_menu_bar_pool;
_Static_assert(sizeof(native_gui_menu_bar_pool)==16,"native_gui_menu_bar_pool descriptor");
__attribute__((used,aligned(4),section(".bss.native_gui_menu_item_pool")))
__typeof__(native_gui_menu_item_pool) native_gui_menu_item_pool;
_Static_assert(sizeof(native_gui_menu_item_pool)==16,"native_gui_menu_item_pool descriptor");
