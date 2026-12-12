/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_focus.h"
#include "native_recovered_calls.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define W(a) ((volatile native_gui_window_fields*)(a))
#define WORD(a) (*(volatile native_u32*)(a))
extern int native_gui_SendNotifyMessage(int,int,unsigned,unsigned);
FN(native_gui_SetActiveWindow)
native_addr32 native_gui_SetActiveWindow(native_addr32 window)
{
    if(!native_gui_IsMainWindow(window))return ~0u;
    return (unsigned)native_gui_SendMessage(0,0xf3,window,0);
}
FN(native_gui_SetFocus)
native_addr32 native_gui_SetFocus(native_addr32 window)
{
    if(native_gui_IsMainWindow(window))return native_gui_SetActiveWindow(window);
    native_addr32 main=native_gui_internal_MainWindow(window);
    if(WORD(main+196)==window)return 0;
    native_addr32 old;
    if(native_gui_GetActiveWindow()==main){
        old=WORD(main+196);
        if(old)native_gui_SendMessage(old,0x31,0,0);
        WORD(main+196)=window;
        native_gui_SendMessage(window,0x30,0,1);
    }else{old=WORD(main+196);WORD(main+196)=window;}
    return old;
}
FN(native_gui_GetFocus)
native_addr32 native_gui_GetFocus(void)
{
    native_addr32 main=native_gui_GetActiveWindow();
    if(!main)return 0;
    native_addr32 focus=WORD(main+196);
    return focus?focus:main;
}
FN(native_gui_GetFocusChild)
native_addr32 native_gui_GetFocusChild(native_addr32 window)
{
    native_addr32 main=native_gui_internal_MainWindow(window);
    return main?WORD(main+196):0;
}
FN(native_gui_ExcludeWindowStyle)
unsigned native_gui_ExcludeWindowStyle(native_addr32 window,unsigned mask)
{
    if(!window || W(window)->tag!=1)return 0;
    W(window)->style&=~mask;return 1;
}
FN(native_gui_IncludeWindowStyle)
unsigned native_gui_IncludeWindowStyle(native_addr32 window,unsigned mask)
{
    if(!window || W(window)->tag!=1)return 0;
    W(window)->style|=mask;return 1;
}
FN(native_gui_ShowWindow)
unsigned native_gui_ShowWindow(native_addr32 window,int command)
{
    if(native_gui_IsMainWindow(window)){
        unsigned message=command==0?0xf6:command==0x10?0xf5:command==0x100?0xf2:0;
        if(message)native_gui_SendMessage(0,(int)message,window,0);
    }else if(W(window)->exstyle&0x40000000){
        if(command==0x10)native_gui_SendMessage(0,0x10a,window,(unsigned)command);
        else if(command==0)native_gui_SendMessage(0,0x10b,window,0);
        else return 0;
    }else{
        if(command==0x100){
            native_gui_SendMessage(window,0xb2,0,0);native_gui_InvalidateRect(window,0,1);
        }else if(command==0x10){
            if(!(W(window)->style&0x08000000)){
                W(window)->style|=0x08000000;
                native_gui_SendMessage(window,0xb2,0,0);native_gui_InvalidateRect(window,0,1);
            }
        }else if(command==0 && (W(window)->style&0x08000000)){
            W(window)->style&=0xf7ffffff;
            native_gui_InvalidateRect(W(window)->parent,(const volatile struct native_gui_rectangle*)(window+4),1);
        }
    }
    native_gui_SendNotifyMessage(window,0xa0,(unsigned)command,0);return 1;
}
