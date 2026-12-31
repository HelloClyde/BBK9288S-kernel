/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_message_calls.h"
#include "native_gui_control_messages.h"
#include "native_gui_window_style.h"
#include "native_window_fields.h"
#include "native_gui_focus.h"
#include "native_recovered_calls.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define W(a) ((volatile native_gui_window_fields*)(a))
#define WORD(a) (*(volatile native_u32*)(a))
FN(native_gui_SetActiveWindow)
native_addr32 native_gui_SetActiveWindow(native_addr32 window)
{
    if(!native_gui_IsMainWindow(window))return ~0u;
    return (unsigned)native_gui_SendMessage(0,BBK_MSG_SETACTIVEMAIN,window,0);
}
FN(native_gui_SetFocus)
native_addr32 native_gui_SetFocus(native_addr32 window)
{
    if(native_gui_IsMainWindow(window))return native_gui_SetActiveWindow(window);
    native_addr32 main=native_gui_internal_MainWindow(window);
    if(WORD(GUI_WINDOW_ADDR(main,keyboard_focus))==window)return 0;
    native_addr32 old;
    if(native_gui_GetActiveWindow()==main){
        old=WORD(GUI_WINDOW_ADDR(main,keyboard_focus));
        if(old)native_gui_SendMessage(old,BBK_MSG_KILLFOCUS,0,0);
        WORD(GUI_WINDOW_ADDR(main,keyboard_focus))=window;
        native_gui_SendMessage(window,BBK_MSG_SETFOCUS,0,1);
    }else{old=WORD(GUI_WINDOW_ADDR(main,keyboard_focus));WORD(GUI_WINDOW_ADDR(main,keyboard_focus))=window;}
    return old;
}
FN(native_gui_GetFocus)
native_addr32 native_gui_GetFocus(void)
{
    native_addr32 main=native_gui_GetActiveWindow();
    if(!main)return 0;
    native_addr32 focus=WORD(GUI_WINDOW_ADDR(main,keyboard_focus));
    return focus?focus:main;
}
FN(native_gui_GetFocusChild)
native_addr32 native_gui_GetFocusChild(native_addr32 window)
{
    native_addr32 main=native_gui_internal_MainWindow(window);
    return main?WORD(GUI_WINDOW_ADDR(main,keyboard_focus)):0;
}
FN(native_gui_ExcludeWindowStyle)
unsigned native_gui_ExcludeWindowStyle(native_addr32 window,unsigned mask)
{
    if(!window || W(window)->tag!=DESKTOP_WINDOW_TAG)return 0;
    W(window)->style&=~mask;return 1;
}
FN(native_gui_IncludeWindowStyle)
unsigned native_gui_IncludeWindowStyle(native_addr32 window,unsigned mask)
{
    if(!window || W(window)->tag!=DESKTOP_WINDOW_TAG)return 0;
    W(window)->style|=mask;return 1;
}
FN(native_gui_ShowWindow)
unsigned native_gui_ShowWindow(int window,int command)
{
    if(native_gui_IsMainWindow(window)){
        unsigned message=command==BBK_SW_HIDE?BBK_MSG_HIDEMAINWIN:command==BBK_SW_SHOW?BBK_MSG_SHOWMAINWIN:command==BBK_SW_SHOWNORMAL?BBK_MSG_MOVETOTOPMOST:0;
        if(message)native_gui_SendMessage(0,(int)message,window,0);
    }else if(W(window)->exstyle&BBK_WS_EX_CTRLASMAINWIN){
        if(command==BBK_SW_SHOW)native_gui_SendMessage(0,BBK_MSG_SHOWGLOBALCTRL,window,(unsigned)command);
        else if(command==BBK_SW_HIDE)native_gui_SendMessage(0,BBK_MSG_HIDEGLOBALCTRL,window,0);
        else return 0;
    }else{
        if(command==BBK_SW_SHOWNORMAL){
            native_gui_SendMessage(window,BBK_MSG_NCPAINT,0,0);native_gui_InvalidateRect(window,0,1);
        }else if(command==BBK_SW_SHOW){
            if(!(W(window)->style&BBK_WS_VISIBLE)){
                W(window)->style|=BBK_WS_VISIBLE;
                native_gui_SendMessage(window,BBK_MSG_NCPAINT,0,0);native_gui_InvalidateRect(window,0,1);
            }
        }else if(command==BBK_SW_HIDE && (W(window)->style&BBK_WS_VISIBLE)){
            W(window)->style&=(~(unsigned)BBK_WS_VISIBLE);
            native_gui_InvalidateRect(W(window)->parent,(const volatile struct native_gui_rectangle*)(GUI_WINDOW_ADDR(window,outer.left)),1);
        }
    }
    native_gui_SendNotifyMessage(window,BBK_MSG_SHOWWINDOW,(unsigned)command,0);return 1;
}
