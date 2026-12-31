/* SPDX-License-Identifier: Apache-2.0
 * Direct/indirect dialog construction and the native modal message loop. */
#include "native_gui_message_calls.h"
#include "native_gui_hook_calls.h"
#include "native_gui_control_messages.h"
#include "native_gui_window_style.h"
#include "native_gui_dialog.h"
#include "native_recovered_calls.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define T(a) ((volatile native_gui_dialog_template*)(a))
#define D(a) ((volatile native_gui_control_data*)(a))
extern volatile unsigned native_gui_fb_shadow_enabled;
extern native_addr32 native_gui_CreateWindowEx(native_addr32,native_addr32,unsigned,unsigned,unsigned,int,int,int,int,native_addr32,unsigned);

static void build_parameters(native_gui_main_create *p,native_addr32 data,native_addr32 owner,native_proc4 proc,unsigned modal)
{
    p->style=T(data)->style&(~(unsigned)BBK_WS_VISIBLE);p->exstyle=T(data)->exstyle;
    p->caption=T(data)->caption;p->menu=T(data)->menu;p->icon=T(data)->icon;
    p->callback=(!modal && !proc)?native_gui_DefaultMainWinProc:proc;
    p->left=T(data)->x;p->top=T(data)->y;
    p->right=(int)((unsigned)T(data)->x+(unsigned)T(data)->width-1);
    p->bottom=(int)((unsigned)T(data)->y+(unsigned)T(data)->height-1);
    p->background=native_gui_GetWindowElementColor(33);
    p->additional_data=modal?data:T(data)->additional_data;p->host=owner;
}
FN(native_gui_CreateMainWindowIndirect)
native_addr32 native_gui_CreateMainWindowIndirect(native_addr32 data,native_addr32 owner,native_proc4 proc)
{
    if(!T(data)->controls)return ~0u;
    native_gui_main_create p;build_parameters(&p,data,owner,proc,0);
    native_addr32 window=native_gui_CreateMainWindow(&p);
    if(window==~0u)return window;
    for(int index=0;index<T(data)->control_count;++index){
        native_addr32 at=T(data)->controls+(unsigned)index*40;
        native_addr32 control=native_gui_CreateWindowEx(D(at)->class_name,D(at)->caption,D(at)->style|BBK_WS_CHILD,
            D(at)->exstyle,(unsigned)D(at)->id,D(at)->x,D(at)->y,D(at)->width,D(at)->height,window,D(at)->additional_data);
        if(control==~0u){
            native_gui_DestroyAllControls(window);native_gui_DestroyMainWindow(window);native_gui_MainWindowCleanup(window);
            return ~0u;
        }
    }
    native_gui_ShowWindow(window,0x100);
    return window;
}
FN(native_gui_DestroyMainWindowIndirect)
unsigned native_gui_DestroyMainWindowIndirect(native_addr32 window)
{
    native_gui_DestroyAllControls(window);native_gui_DestroyMainWindow(window);
    native_gui_ThrowAwayMessages(window);native_gui_MainWindowCleanup(window);
    return 1;
}
FN(native_gui_DialogBoxIndirectParam)
int native_gui_DialogBoxIndirectParam(native_addr32 data,native_addr32 owner,native_proc4 proc,unsigned parameter)
{
    int result=2;
    if(!T(data)->controls)return -1;
    T(data)->additional_data=(native_addr32)&result;
    native_gui_main_create p;build_parameters(&p,data,owner,proc,1);
    native_addr32 window=native_gui_CreateMainWindow(&p);
    if(window==~0u)return -1;
    if(owner)native_gui_EnableWindow(owner,0);
    native_addr32 focus=native_gui_GetNextDlgTabItem(window,0,0);
    if((unsigned)native_gui_SendMessage(window,BBK_MSG_INITDIALOG,focus,parameter) && focus)native_gui_SetFocus(focus);
    native_gui_ShowWindow(window,0x100);
    native_message message;
    while(native_gui_GetMessage(&message,window)){
        native_gui_TranslateMessage(&message);native_gui_DispatchMessage(&message);
        if(message.message==BBK_MSG_TIMEOUT){
            native_gui_dialog_idle idle=native_gui_idle_proc;
            if(idle)idle();
        }
    }
    unsigned old=native_gui_fb_shadow_enabled;native_gui_fb_shadow_enabled=0;
    native_gui_DestroyAllControls(window);native_gui_DestroyMainWindow(window);
    native_gui_ThrowAwayMessages(window);native_gui_MainWindowCleanup(window);
    if(owner){native_gui_EnableWindow(owner,1);native_gui_ShowWindow(owner,0x100);}
    native_gui_fb_shadow_enabled=old;
    return result;
}

/* Desktop startup clears this slot. Modal registration owns subsequent changes. */
__attribute__((used,aligned(4),section(".bss.native_gui_idle_proc")))
__typeof__(native_gui_idle_proc) native_gui_idle_proc;
_Static_assert(sizeof(native_gui_idle_proc)==4,"native_gui_idle_proc RAM extent");
