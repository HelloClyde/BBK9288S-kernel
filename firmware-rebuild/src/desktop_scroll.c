/* ScrollClient: actual region selection, child geometry and exposed strips. */
#include "desktop_abi.h"
#include "native_gui_bitblt.h"
#include "native_desktop_requests.h"
#include "native_window_fields.h"
FN(native_gui_desk_ScrollClient)
u32 native_gui_desk_ScrollClient(u32 window,u32 delta)
{
    Rect extent,screen,original;extent.left=0;extent.top=0;
    extent.right=sub32((int)GUI_WINDOW_WORD(window,client.right),(int)GUI_WINDOW_WORD(window,client.left));extent.bottom=sub32((int)GUI_WINDOW_WORD(window,client.bottom),(int)GUI_WINDOW_WORD(window,client.top));
    native_gui_desk_ClientRectToScreen(window,&extent,&screen);bytes_copy(&original,&extent,16);
    volatile DC *dc=native_gui_GetClientDC(window);
    for(volatile ClipNode *node=native_gui_internal_WindowClipState(window)->region.head;node;node=node->next){
        Rect clipped;
        if(native_gui_IntersectRect(&clipped,&node->rect,&screen)){
            native_gui_desk_ScreenRectToClient(window,&clipped,&clipped);
            if(native_gui_IntersectRect(&clipped,&clipped,&original)){
                native_gui_SelectClipRect(dc,&clipped);
                int sx=clipped.left,sy=clipped.top;
                native_gui_BitBlt((int)(unsigned)dc,sx,sy,sub32(clipped.right,sx),sub32(clipped.bottom,sy),(int)(unsigned)dc,
                    add32((int)W32(delta,offsetof(struct NativeScrollDelta,dx)),sx),add32((int)W32(delta,offsetof(struct NativeScrollDelta,dy)),sy),0);
            }
        }
    }
    native_gui_ReleaseDC(dc);u32 children=GUI_WINDOW_WORD(window,first_child);
    if(children)native_gui_desk_OffsetSiblings(children,(int)W32(delta,offsetof(struct NativeScrollDelta,dx)),(int)W32(delta,offsetof(struct NativeScrollDelta,dy)));
    unsigned changed=0;
    for(volatile ClipNode *node=native_gui_internal_WindowClipState(window)->region.head;node;node=node->next){
        Rect clipped,strip;
        if(native_gui_IntersectRect(&clipped,&node->rect,&screen)){
            native_gui_desk_ScreenRectToClient(window,&clipped,&clipped);bytes_copy(&strip,&clipped,16);
            int dx=(int)W32(delta,offsetof(struct NativeScrollDelta,dx));
            if(dx){
                if(dx<0)strip.left=add32(strip.right,dx);else strip.right=add32(strip.left,dx);
                native_gui_internal_InvalidateRect(window,&strip,1);changed=1;
            }
            bytes_copy(&strip,&clipped,16);int dy=(int)W32(delta,offsetof(struct NativeScrollDelta,dy));
            if(dy){
                if(dy<0)strip.top=add32(strip.bottom,dy);else strip.bottom=add32(strip.top,dy);
                native_gui_internal_InvalidateRect(window,&strip,1);changed=1;
            }
        }
    }
    if(changed)native_gui_PostMessage(window,0xb1,0,0);return 0;
}
