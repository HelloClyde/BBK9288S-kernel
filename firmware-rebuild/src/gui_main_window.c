/* SPDX-License-Identifier: Apache-2.0
 * Main-window construction, teardown and post-destroy cleanup from ROM. */
#include "native_gui_window_calls.h"
#include "native_gui_control_messages.h"
#include "native_gui_window_style.h"
#include "native_window_fields.h"
#include "native_gui_lifecycle.h"
#include "native_gui_regions.h"
#include "native_gui_dc.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define W(a) ((volatile native_gui_main_fields*)(a))
#define WORD(a) (*(volatile native_u32*)(a))
#define BYTE(a) (*(volatile native_u8*)(a))
extern native_addr32 native_runtime_calloc(unsigned,unsigned),native_runtime_malloc(unsigned);
extern void native_runtime_free(native_addr32);
#include "native_runtime_bytes.h"
extern native_addr32 native_gui_caption_alloc(int);
/* SDK HMENU and DestroyMenu results are signed 32-bit T_WORD values. */
#include "native_gui_menu_lifecycle.h"
extern unsigned native_gui_update_client_state(native_addr32);
extern void native_gui_after_cleanup(unsigned,unsigned,unsigned,unsigned);
#include "native_gui_queue.h"
extern volatile int native_gui_screen_width,native_gui_screen_height;

FN(native_gui_internal_CheckedMainWindow)
native_addr32 native_gui_internal_CheckedMainWindow(native_addr32 window)
{
    if(!window)return ~0u;
    if(W(window)->common.tag==DESKTOP_WINDOW_TAG && W(window)->common.kind==DESKTOP_MAIN_KIND)return window;
    return 0;
}
FN(native_gui_CreateMainWindow)
native_addr32 native_gui_CreateMainWindow(void *parameters)
{
    volatile native_gui_main_create *create=parameters;
    native_addr32 window=native_runtime_calloc(sizeof(native_gui_main_fields),1);
    if(!window)return ~0u;
    if(create->right>=native_gui_screen_width)create->right=native_gui_screen_width;
    if(create->bottom>=native_gui_screen_height)create->bottom=native_gui_screen_height;
    W(window)->queue=(native_addr32)&native_gui_desktop_queue;
    W(window)->common.owner_or_host=0;WORD(GUI_WINDOW_ADDR(window,parent))=0;
    W(window)->first_hosted=0;
    W(window)->common.next_sibling=native_gui_internal_MainWindow(create->host);
    W(window)->next_hosted=0;
    W(window)->common.tag=DESKTOP_WINDOW_TAG;W(window)->common.kind=DESKTOP_MAIN_KIND;
    W(window)->common.first_child=0;WORD(GUI_WINDOW_ADDR(window,keyboard_focus))=0;WORD(GUI_WINDOW_ADDR(window,hover))=0;WORD(GUI_WINDOW_ADDR(window,focused_child))=0;
    native_u32 style=create->style;
    W(window)->common.style=style;W(window)->common.exstyle=create->exstyle;
    WORD(GUI_WINDOW_ADDR(window,menu))=create->menu;WORD(GUI_WINDOW_ADDR(window,icon))=create->icon;
    WORD(GUI_WINDOW_ADDR(window,system_menu))=(style&(BBK_WS_CAPTION | BBK_WS_SYSMENU))==(BBK_WS_CAPTION | BBK_WS_SYSMENU)?native_gui_CreateSystemMenu(window,style):0;
    native_addr32 caption=native_gui_caption_alloc((int)native_runtime_strlen(create->caption));
    W(window)->common.caption=caption;
    native_runtime_strcpy(caption,create->caption);
    W(window)->common.callback=create->callback;W(window)->common.background=create->background;
    WORD(GUI_WINDOW_ADDR(window,auxiliary.caret))=0;WORD(GUI_WINDOW_ADDR(window,additional_data))=create->additional_data;
    WORD(GUI_WINDOW_ADDR(window,z_node))=native_runtime_malloc(8);
    if(!WORD(GUI_WINDOW_ADDR(window,z_node)))goto fail;
    if(W(window)->common.style&BBK_WS_VSCROLL){
        WORD(GUI_WINDOW_ADDR(window,vertical.minimum))=0;
        WORD(GUI_WINDOW_ADDR(window,vertical.maximum))=100;
        WORD(GUI_WINDOW_ADDR(window,vertical.position))=0;
        WORD(GUI_WINDOW_ADDR(window,vertical.page))=0;
        WORD(GUI_WINDOW_ADDR(window,vertical.thumb_position))=0;
        WORD(GUI_WINDOW_ADDR(window,vertical.thumb_length))=10;
        BYTE(GUI_WINDOW_ADDR(window,vertical.flags))=0;
    }else BYTE(GUI_WINDOW_ADDR(window,vertical.flags))=3;
    if(W(window)->common.style&BBK_WS_HSCROLL){
        WORD(GUI_WINDOW_ADDR(window,horizontal.minimum))=0;
        WORD(GUI_WINDOW_ADDR(window,horizontal.maximum))=100;
        WORD(GUI_WINDOW_ADDR(window,horizontal.position))=0;
        WORD(GUI_WINDOW_ADDR(window,horizontal.page))=0;
        WORD(GUI_WINDOW_ADDR(window,horizontal.thumb_position))=0;
        WORD(GUI_WINDOW_ADDR(window,horizontal.thumb_length))=10;
        BYTE(GUI_WINDOW_ADDR(window,horizontal.flags))=0;
    }else BYTE(GUI_WINDOW_ADDR(window,horizontal.flags))=3;
    if((unsigned)native_gui_SendMessage(window,BBK_MSG_NCCREATE,0,(unsigned)parameters))goto fail;
    native_gui_SendMessage(window,BBK_MSG_SIZECHANGING,(native_addr32)&create->left,GUI_WINDOW_ADDR(window,outer.left));
    native_gui_SendMessage(window,BBK_MSG_CHANGESIZE,GUI_WINDOW_ADDR(window,outer.left),0);
    native_gui_update_client_state(window);
    native_gui_SendMessage(0,BBK_MSG_ADDNEWMAINWIN,window,WORD(GUI_WINDOW_ADDR(window,z_node)));
    if((unsigned)native_gui_SendMessage(window,BBK_MSG_CREATE,0,(unsigned)parameters)){
        native_gui_SendMessage(0,BBK_MSG_REMOVEMAINWIN,window,0);goto fail;
    }
    W(window)->common.private_dc=(W(window)->common.exstyle&BBK_WS_EX_USEPRIVATECDC)?(native_addr32)native_gui_CreatePrivateClientDC(window):0;
    return window;
fail:
    if(WORD(GUI_WINDOW_ADDR(window,z_node)))native_runtime_free(WORD(GUI_WINDOW_ADDR(window,z_node)));
    if(W(window)->common.private_dc)native_gui_DeletePrivateDC((volatile native_gui_device_context *)W(window)->common.private_dc);
    native_runtime_free(window);
    return ~0u;
}
FN(native_gui_DestroyMainWindow)
unsigned native_gui_DestroyMainWindow(int window)
{
    native_addr32 main=native_gui_internal_CheckedMainWindow(window);
    if(!main)return 0;
    native_addr32 hosted=W(main)->first_hosted;
    while(hosted){
        native_addr32 next=W(hosted)->next_hosted;
        if((unsigned)native_gui_SendMessage(hosted,BBK_MSG_CLOSE,0,0))return 0;
        hosted=next;
    }
    native_gui_SendMessage(0,BBK_MSG_REMOVEMAINWIN,window,0);
    native_runtime_free(WORD(GUI_WINDOW_ADDR(main,z_node)));
    if(W(main)->common.private_dc)native_gui_DeletePrivateDC((volatile native_gui_device_context *)W(main)->common.private_dc);
    native_gui_ThrowAwayMessages(window);
    return 1;
}
FN(native_gui_MainWindowCleanup)
void native_gui_MainWindowCleanup(int window)
{
    native_gui_caption_free(W(window)->common.caption);
    if(WORD(GUI_WINDOW_ADDR(window,menu)))native_gui_DestroyMenu(WORD(GUI_WINDOW_ADDR(window,menu)));
    if(WORD(GUI_WINDOW_ADDR(window,system_menu)))native_gui_DestroyMenu(WORD(GUI_WINDOW_ADDR(window,system_menu)));
    native_gui_EmptyClipRgn((native_gui_clip_region *)WORD(GUI_WINDOW_ADDR(window,visible_clip)));
    native_gui_EmptyClipRgn((native_gui_clip_region *)(GUI_WINDOW_ADDR(window,invalid_region)));
    native_runtime_free(window);
    native_gui_after_cleanup(0,0,0,0);
}
