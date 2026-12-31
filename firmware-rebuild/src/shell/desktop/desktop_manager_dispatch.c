/* All 28 manager table entries and its shared physical-position cancel path. */
#include "native_desktop_caret.h"
#include "desktop_abi.h"
#include "native_desktop_messages.h"
#include "native_desktop_requests.h"
#include "native_window_fields.h"
#include "native_ial_record.h"
#include "native_gui_caret.h"
#include "native_gui_lifecycle.h"
FN(native_gui_desk_SetCapture)
u32 native_gui_desk_SetCapture(u32 window)
{ u32 old=native_gui_desk_capture;native_gui_desk_capture=window;return old; }
FN(native_gui_desk_Manager)
u32 native_gui_desk_Manager(unsigned message,u32 wp,u32 lp)
{
    u32 result=0;
    switch(message){
    case DESK_MSG_ADDNEWMAINWIN:
        if(native_gui_desk_menu)native_gui_desk_CloseMenu();
        GUI_WINDOW_WORD(wp,visible_clip)=wp+offsetof(native_gui_main_fields,visible);result=native_gui_desk_AttachMain(wp,lp);break;
    case DESK_MSG_REMOVEMAINWIN:
        if(native_gui_desk_menu)native_gui_desk_CloseMenu();result=native_gui_desk_DetachMain(wp);break;
    case DESK_MSG_MOVETOTOPMOST:
        if(native_gui_desk_menu)native_gui_desk_CloseMenu();native_gui_desk_Raise(wp,3,0);break;
    case DESK_MSG_SETACTIVEMAIN:return native_gui_desk_Activate(wp);
    case DESK_MSG_GETACTIVEMAIN:return native_gui_desk_active;
    case DESK_MSG_SHOWMAINWIN:
        if(native_gui_desk_menu)native_gui_desk_CloseMenu();result=native_gui_desk_Show(wp,1);
        if(wp==native_gui_desk_pinned)return result;break;
    case DESK_MSG_HIDEMAINWIN:
        if(native_gui_desk_menu)native_gui_desk_CloseMenu();result=native_gui_desk_Hide(wp);
        if(wp==native_gui_desk_pinned)return result;break;
    case DESK_MSG_MOVEMAINWIN:native_gui_desk_Raise(wp,3,0);native_gui_desk_MoveMain(wp,lp);return 0;
    case DESK_MSG_SETCAPTURE:return native_gui_desk_SetCapture(wp);
    case DESK_MSG_GETCAPTURE:return native_gui_desk_capture;
    case DESK_MSG_ENDTRACKMENU:return native_gui_desk_PopMenu(lp);
    case DESK_MSG_TRACKPOPUPMENU:return native_gui_desk_PushMenu(lp);
    case DESK_MSG_CLOSEMENU:if(!native_gui_desk_CloseMenu() || !lp)return 0;break;
    case DESK_SCROLL_CLIENT:return native_gui_desk_ScrollClient(wp,lp);
    case DESK_CARET_CREATE:
        DESK_CARET_WINDOW=wp;
        DESK_CARET_INTERVAL=W32(GUI_WINDOW_WORD(wp,auxiliary.caret),offsetof(NativeCaret,blink_interval));
        return 0;
    case DESK_CARET_DESTROY:
        DESK_CARET_WINDOW=0;
        return 0;
    case DESK_MSG_ENABLEMAINWIN:{
        unsigned style=GUI_WINDOW_WORD(wp,style);result=((style>>26)^1)&1;
        if(!(style&DESK_WS_DISABLED)){
            if(lp)break;GUI_WINDOW_WORD(wp,style)=GUI_WINDOW_WORD(wp,style)|DESK_WS_DISABLED;
        }else{if(!lp)break;GUI_WINDOW_WORD(wp,style)=GUI_WINDOW_WORD(wp,style)&~DESK_WS_DISABLED;}
        if(GUI_WINDOW_WORD(wp,style)&DESK_WS_DISABLED){
            u32 capture=native_gui_desk_capture;
            if(capture && native_gui_internal_MainWindow(capture)==wp)native_gui_desk_capture=0;
            if(native_gui_desk_active==wp){native_gui_desk_Activate(0);break;}
        }
        native_gui_SendMessage(wp,DESK_MSG_NCPAINT,0,0);break;
    }
    case DESK_MSG_ISENABLED:return ((GUI_WINDOW_WORD(wp,style)>>26)^1)&1;
    case DESK_MSG_SHOWGLOBALCTRL:
        if(native_gui_desk_menu)native_gui_desk_CloseMenu();native_gui_desk_Raise(wp,4,0);native_gui_desk_SetAncestorFocus(wp,1);break;
    case DESK_MSG_HIDEGLOBALCTRL:
        if(native_gui_desk_menu)native_gui_desk_CloseMenu();native_gui_desk_Hide(wp);native_gui_desk_SetAncestorFocus(wp,0);break;
    default:break;
    }
    /* Both calls reload the current IAL record, in X then Y order. */
    int x=native_gui_input_driver_pointer->GetMouseX();
    int y=native_gui_input_driver_pointer->GetMouseY();
    native_gui_desk_Mouse(DESK_MSG_WINDOWCHANGED,0,x,y);return result;
}
