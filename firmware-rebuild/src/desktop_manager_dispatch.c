/* All 28 manager table entries and its shared physical-position cancel path. */
#include "desktop_abi.h"
FN(native_gui_desk_SetCapture)
u32 native_gui_desk_SetCapture(u32 window)
{ u32 old=native_gui_desk_capture;native_gui_desk_capture=window;return old; }
FN(native_gui_desk_Manager)
u32 native_gui_desk_Manager(unsigned message,u32 wp,u32 lp)
{
    u32 result=0;
    switch(message){
    case 0xf0:
        if(native_gui_desk_menu)native_gui_desk_CloseMenu();
        W32(wp,96)=wp+224;result=native_gui_desk_AttachMain(wp,lp);break;
    case 0xf1:
        if(native_gui_desk_menu)native_gui_desk_CloseMenu();result=native_gui_desk_DetachMain(wp);break;
    case 0xf2:
        if(native_gui_desk_menu)native_gui_desk_CloseMenu();native_gui_desk_Raise(wp,3,0);break;
    case 0xf3:return native_gui_desk_Activate(wp);
    case 0xf4:return native_gui_desk_active;
    case 0xf5:
        if(native_gui_desk_menu)native_gui_desk_CloseMenu();result=native_gui_desk_Show(wp,1);
        if(wp==native_gui_desk_pinned)return result;break;
    case 0xf6:
        if(native_gui_desk_menu)native_gui_desk_CloseMenu();result=native_gui_desk_Hide(wp);
        if(wp==native_gui_desk_pinned)return result;break;
    case 0xf7:native_gui_desk_Raise(wp,3,0);native_gui_desk_MoveMain(wp,lp);return 0;
    case 0xf8:return native_gui_desk_SetCapture(wp);
    case 0xf9:return native_gui_desk_capture;
    case 0xfa:return native_gui_desk_PopMenu(lp);
    case 0xfb:return native_gui_desk_PushMenu(lp);
    case 0xfc:if(!native_gui_desk_CloseMenu() || !lp)return 0;break;
    case 0xfd:return native_gui_desk_ScrollClient(wp,lp);
    case 0xfe:native_gui_desk_help_window=wp;native_gui_desk_help_timeout=W32(W32(wp,104),52);return 0;
    case 0xff:native_gui_desk_help_window=0;return 0;
    case 0x100:{
        unsigned style=W32(wp,36);result=((style>>26)^1)&1;
        if(!(style&0x04000000u)){
            if(lp)break;W32(wp,36)=W32(wp,36)|0x04000000u;
        }else{if(!lp)break;W32(wp,36)=W32(wp,36)&~0x04000000u;}
        if(W32(wp,36)&0x04000000u){
            u32 capture=native_gui_desk_capture;
            if(capture && native_gui_internal_MainWindow(capture)==wp)native_gui_desk_capture=0;
            if(native_gui_desk_active==wp){native_gui_desk_Activate(0);break;}
        }
        native_gui_SendMessage(wp,0xb2,0,0);break;
    }
    case 0x101:return ((W32(wp,36)>>26)^1)&1;
    case 0x10a:
        if(native_gui_desk_menu)native_gui_desk_CloseMenu();native_gui_desk_Raise(wp,4,0);native_gui_desk_SetAncestorFocus(wp,1);break;
    case 0x10b:
        if(native_gui_desk_menu)native_gui_desk_CloseMenu();native_gui_desk_Hide(wp);native_gui_desk_SetAncestorFocus(wp,0);break;
    default:break;
    }
    typedef int (*ReadPosition)(void);
    ReadPosition read_x=(ReadPosition)W32(native_gui_desk_input_device,4);int x=read_x();
    ReadPosition read_y=(ReadPosition)W32(native_gui_desk_input_device,8);int y=read_y();
    native_gui_desk_Mouse(0x165,0,x,y);return result;
}
