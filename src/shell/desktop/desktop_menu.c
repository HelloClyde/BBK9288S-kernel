/* Desktop-owned menu links and damage; menu-object message policy is separate. */
#include "desktop_abi.h"
#include "native_gui_menu_popup.h"
#include "native_menu_tracking_protocol.h"
#define MENU_TRACK_WORD(base,field) W32((base),offsetof(native_gui_menu_track,field))
FN(native_gui_desk_OccludeMenu)
void native_gui_desk_OccludeMenu(const volatile Rect *rect)
{ native_gui_internal_SubtractFromList(&native_gui_z_topmost,rect);native_gui_internal_SubtractFromList(&native_gui_z_normal,rect);native_gui_internal_SubtractFromScreen(rect); }
FN(native_gui_desk_PushMenu)
u32 native_gui_desk_PushMenu(u32 menu)
{
    u32 last=native_gui_desk_menu;
    if(last){
        while(MENU_TRACK_WORD(last,next))last=MENU_TRACK_WORD(last,next);
        MENU_TRACK_WORD(last,next)=menu;
        MENU_TRACK_WORD(menu,previous)=last;
        MENU_TRACK_WORD(menu,next)=0;
    }
    else{native_gui_desk_menu=menu;MENU_TRACK_WORD(menu,next)=0;MENU_TRACK_WORD(menu,previous)=0;}
    native_gui_desk_MenuDispatch(menu,POPUP_MSG_INITMENU,0,0);native_gui_desk_OccludeMenu((const volatile Rect*)menu);
    native_gui_desk_MenuDispatch(menu,POPUP_MSG_SHOWMENU,0,0);return 0;
}
FN(native_gui_desk_PopMenu)
u32 native_gui_desk_PopMenu(u32 menu)
{
    if(native_gui_desk_menu==menu)native_gui_desk_menu=0;
    else{
        u32 last=native_gui_desk_menu;
        while(MENU_TRACK_WORD(last,next))last=MENU_TRACK_WORD(last,next);
        MENU_TRACK_WORD(MENU_TRACK_WORD(last,previous),next)=0;
    }
    native_gui_internal_RebuildAllVisible();native_gui_desk_MenuDispatch(menu,POPUP_MSG_HIDEMENU,0,0);
    for(volatile ZNode *n=native_gui_z_topmost.root;n;n=n->link){u32 window=n->window;
        if(DRAWABLE(window)){Rect outer,intersection;native_gui_internal_OuterRectToScreen(window,&outer);
            if(native_gui_IntersectRect(&intersection,(const volatile Rect*)menu,&outer)){
                native_gui_desk_ScreenRectToClient(window,&intersection,&intersection);native_gui_InvalidateRect(window,&intersection,0);}}}
    for(volatile ZNode *n=native_gui_z_normal.root;n;n=n->link){u32 window=n->window;
        if(DRAWABLE(window)){Rect outer,intersection;native_gui_internal_OuterRectToScreen(window,&outer);
            if(native_gui_IntersectRect(&intersection,(const volatile Rect*)menu,&outer)){
                native_gui_desk_ScreenRectToClient(window,&intersection,&intersection);native_gui_InvalidateRect(window,&intersection,0);}}}
    native_gui_desk_MenuDispatch(menu,POPUP_MSG_ENDTRACKMENU,0,0);return native_gui_desk_menu==menu;
}
FN(native_gui_desk_CloseMenu)
u32 native_gui_desk_CloseMenu(void)
{
    u32 menu=native_gui_desk_menu;if(!menu)return 0;
    native_gui_SendNotifyMessage(MENU_TRACK_WORD(menu,window),POPUP_MSG_DEACTIVEMENU,MENU_TRACK_WORD(menu,menu_bar),MENU_TRACK_WORD(menu,menu));
    native_gui_desk_MenuDispatch(native_gui_desk_menu,POPUP_MSG_CLOSEMENU,0,0);native_gui_desk_menu=0;native_gui_internal_RebuildAllVisible();return 1;
}
