/* SPDX-License-Identifier: Apache-2.0
 * Main-window construction, teardown and post-destroy cleanup from ROM. */
#include "native_gui_lifecycle.h"
#include "native_gui_regions.h"
#include "native_gui_dc.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define W(a) ((volatile native_gui_main_fields*)(a))
#define WORD(a) (*(volatile native_u32*)(a))
#define BYTE(a) (*(volatile native_u8*)(a))
extern native_addr32 native_runtime_calloc(unsigned,unsigned),native_runtime_malloc(unsigned);
extern void native_runtime_free(native_addr32);
extern unsigned native_runtime_strlen(native_addr32);
extern native_addr32 native_runtime_strcpy(native_addr32,native_addr32);
extern native_addr32 native_gui_caption_alloc(int);
extern void native_gui_caption_free(native_addr32);
/* SDK HMENU and DestroyMenu results are signed 32-bit T_WORD values. */
#include "native_gui_menu_lifecycle.h"
extern unsigned native_gui_update_client_state(native_addr32);
extern void native_gui_after_cleanup(unsigned,unsigned,unsigned,unsigned);
extern volatile native_u8 native_gui_desktop_queue_bytes[];
extern volatile int native_gui_screen_width,native_gui_screen_height;

FN(native_gui_internal_CheckedMainWindow)
native_addr32 native_gui_internal_CheckedMainWindow(native_addr32 window)
{
    if(!window)return ~0u;
    if(W(window)->common.tag==1 && W(window)->common.kind==0x11)return window;
    return 0;
}
FN(native_gui_CreateMainWindow)
native_addr32 native_gui_CreateMainWindow(void *parameters)
{
    volatile native_gui_main_create *create=parameters;
    native_addr32 window=native_runtime_calloc(256,1);
    if(!window)return ~0u;
    if(create->right>=native_gui_screen_width)create->right=native_gui_screen_width;
    if(create->bottom>=native_gui_screen_height)create->bottom=native_gui_screen_height;
    W(window)->queue=(native_addr32)native_gui_desktop_queue_bytes;
    W(window)->common.owner_or_host=0;WORD(window+188)=0;
    W(window)->first_hosted=0;
    W(window)->common.next_sibling=native_gui_internal_MainWindow(create->host);
    W(window)->next_hosted=0;
    W(window)->common.tag=1;W(window)->common.kind=0x11;
    W(window)->common.first_child=0;WORD(window+196)=0;WORD(window+200)=0;WORD(window+204)=0;
    native_u32 style=create->style;
    W(window)->common.style=style;W(window)->common.exstyle=create->exstyle;
    WORD(window+48)=create->menu;WORD(window+52)=create->icon;
    WORD(window+56)=(style&0x30000000)==0x30000000?native_gui_CreateSystemMenu(window,style):0;
    native_addr32 caption=native_gui_caption_alloc((int)native_runtime_strlen(create->caption));
    W(window)->common.caption=caption;
    native_runtime_strcpy(caption,create->caption);
    W(window)->common.callback=create->callback;W(window)->common.background=create->background;
    WORD(window+104)=0;WORD(window+108)=create->additional_data;
    WORD(window+100)=native_runtime_malloc(8);
    if(!WORD(window+100))goto fail;
    if(W(window)->common.style&0x80000){
        WORD(window+128)=0;WORD(window+132)=100;WORD(window+136)=0;
        WORD(window+140)=0;WORD(window+144)=0;WORD(window+148)=10;BYTE(window+152)=0;
    }else BYTE(window+152)=3;
    if(W(window)->common.style&0x40000){
        WORD(window+156)=0;WORD(window+160)=100;WORD(window+164)=0;
        WORD(window+168)=0;WORD(window+172)=0;WORD(window+176)=10;BYTE(window+180)=0;
    }else BYTE(window+180)=3;
    if((unsigned)native_gui_SendMessage(window,0x61,0,(unsigned)parameters))goto fail;
    native_gui_SendMessage(window,0x25,(unsigned)parameters+28,window+4);
    native_gui_SendMessage(window,0x22,window+4,0);
    native_gui_update_client_state(window);
    native_gui_SendMessage(0,0xf0,window,WORD(window+100));
    if((unsigned)native_gui_SendMessage(window,0x60,0,(unsigned)parameters)){
        native_gui_SendMessage(0,0xf1,window,0);goto fail;
    }
    W(window)->common.private_dc=(W(window)->common.exstyle&2)?(native_addr32)native_gui_CreatePrivateClientDC(window):0;
    return window;
fail:
    if(WORD(window+100))native_runtime_free(WORD(window+100));
    if(W(window)->common.private_dc)native_gui_DeletePrivateDC((volatile native_gui_device_context *)W(window)->common.private_dc);
    native_runtime_free(window);
    return ~0u;
}
FN(native_gui_DestroyMainWindow)
int native_gui_DestroyMainWindow(native_addr32 window)
{
    native_addr32 main=native_gui_internal_CheckedMainWindow(window);
    if(!main)return 0;
    native_addr32 hosted=W(main)->first_hosted;
    while(hosted){
        native_addr32 next=W(hosted)->next_hosted;
        if((unsigned)native_gui_SendMessage(hosted,0x66,0,0))return 0;
        hosted=next;
    }
    native_gui_SendMessage(0,0xf1,window,0);
    native_runtime_free(WORD(main+100));
    if(W(main)->common.private_dc)native_gui_DeletePrivateDC((volatile native_gui_device_context *)W(main)->common.private_dc);
    native_gui_ThrowAwayMessages(window);
    return 1;
}
FN(native_gui_MainWindowCleanup)
void native_gui_MainWindowCleanup(native_addr32 window)
{
    native_gui_caption_free(W(window)->common.caption);
    if(WORD(window+48))native_gui_DestroyMenu(WORD(window+48));
    if(WORD(window+56))native_gui_DestroyMenu(WORD(window+56));
    native_gui_EmptyClipRgn((native_gui_clip_region *)WORD(window+96));
    native_gui_EmptyClipRgn((native_gui_clip_region *)(window+64));
    native_runtime_free(window);
    native_gui_after_cleanup(0,0,0,0);
}
