/* Desktop-owned menu links and damage; menu-object message policy is separate. */
#include "desktop_abi.h"
FN(native_gui_desk_OccludeMenu)
void native_gui_desk_OccludeMenu(const volatile Rect *rect)
{ native_gui_internal_SubtractFromList(&native_gui_z_topmost,rect);native_gui_internal_SubtractFromList(&native_gui_z_normal,rect);native_gui_internal_SubtractFromScreen(rect); }
FN(native_gui_desk_PushMenu)
u32 native_gui_desk_PushMenu(u32 menu)
{
    u32 last=native_gui_desk_menu;
    if(last){while(W32(last,48))last=W32(last,48);W32(last,48)=menu;W32(menu,44)=last;W32(menu,48)=0;}
    else{native_gui_desk_menu=menu;W32(menu,48)=0;W32(menu,44)=0;}
    native_gui_desk_MenuDispatch(menu,0x170,0,0);native_gui_desk_OccludeMenu((const volatile Rect*)menu);
    native_gui_desk_MenuDispatch(menu,0x160,0,0);return 0;
}
FN(native_gui_desk_PopMenu)
u32 native_gui_desk_PopMenu(u32 menu)
{
    if(native_gui_desk_menu==menu)native_gui_desk_menu=0;
    else{u32 last=native_gui_desk_menu;while(W32(last,48))last=W32(last,48);W32(W32(last,44),48)=0;}
    native_gui_internal_RebuildAllVisible();native_gui_desk_MenuDispatch(menu,0x161,0,0);
    for(volatile ZNode *n=native_gui_z_topmost.root;n;n=n->link){u32 window=n->window;
        if(DRAWABLE(window)){Rect outer,intersection;native_gui_internal_OuterRectToScreen(window,&outer);
            if(native_gui_IntersectRect(&intersection,(const volatile Rect*)menu,&outer)){
                native_gui_desk_ScreenRectToClient(window,&intersection,&intersection);native_gui_InvalidateRect(window,&intersection,0);}}}
    for(volatile ZNode *n=native_gui_z_normal.root;n;n=n->link){u32 window=n->window;
        if(DRAWABLE(window)){Rect outer,intersection;native_gui_internal_OuterRectToScreen(window,&outer);
            if(native_gui_IntersectRect(&intersection,(const volatile Rect*)menu,&outer)){
                native_gui_desk_ScreenRectToClient(window,&intersection,&intersection);native_gui_InvalidateRect(window,&intersection,0);}}}
    native_gui_desk_MenuDispatch(menu,0xfa,0,0);return native_gui_desk_menu==menu;
}
FN(native_gui_desk_CloseMenu)
u32 native_gui_desk_CloseMenu(void)
{
    u32 menu=native_gui_desk_menu;if(!menu)return 0;
    native_gui_SendNotifyMessage(W32(menu,32),0x41,W32(menu,20),W32(menu,16));
    native_gui_desk_MenuDispatch(native_gui_desk_menu,0xfc,0,0);native_gui_desk_menu=0;native_gui_internal_RebuildAllVisible();return 1;
}
