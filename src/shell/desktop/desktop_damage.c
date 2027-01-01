/* Damage propagation before/after layer changes; callbacks retain real C. */
#include "desktop_abi.h"
#include "native_window_fields.h"
FN(native_gui_desk_RedrawRects)
unsigned native_gui_desk_RedrawRects(u32 window,const volatile Rect *damage,const volatile Rect *outer,const volatile Rect *client)
{
    Rect rect;if(!native_gui_IntersectRect(&rect,damage,outer))return 0;
    int x=outer->left,y=outer->top;
    rect.left=sub32(rect.left,x);rect.top=sub32(rect.top,y);rect.right=sub32(rect.right,x);rect.bottom=sub32(rect.bottom,y);
    native_gui_SendMessage(window,0xb2,0,(u32)&rect);
    if(!native_gui_IntersectRect(&rect,damage,client))return 0;
    x=client->left;y=client->top;
    rect.left=sub32(rect.left,x);rect.top=sub32(rect.top,y);rect.right=sub32(rect.right,x);rect.bottom=sub32(rect.bottom,y);
    native_gui_InvalidateRect(window,&rect,1);return 1;
}
FN(native_gui_desk_RedrawWindow)
unsigned native_gui_desk_RedrawWindow(u32 window,const volatile Rect *damage,const volatile Rect *outer,const volatile Rect *client)
{
    Rect rect,local;if(!native_gui_IntersectRect(&rect,damage,outer))return 0;
    native_gui_desk_ScreenRectToOuter(window,&rect,&local);native_gui_SendMessage(window,0xb2,0,(u32)&local);
    if(!native_gui_IntersectRect(&rect,damage,client))return 0;
    native_gui_desk_ScreenRectToClient(window,&rect,&local);native_gui_InvalidateRect(window,&local,1);return 1;
}
FN(native_gui_desk_InvalidateCovered)
unsigned native_gui_desk_InvalidateCovered(const volatile ZList *list,u32 target,const volatile Rect *damage)
{
    unsigned changed=0;
    for(volatile ZNode *node=list->root;node && node->window!=target;node=node->link){
        u32 other=node->window;
        if(DRAWABLE(other)){
            Rect outer,intersection;native_gui_internal_OuterRectToScreen(other,&outer);
            if(native_gui_IntersectRect(&intersection,damage,&outer)){
                volatile ClipState *state=(void*)GUI_WINDOW_WORD(node->window,visible_clip);native_gui_SubtractClipRect(&state->region,damage);state->version=state->version+1;
                native_gui_desk_ScreenRectToClient(target,&intersection,&intersection);native_gui_internal_InvalidateRect(target,&intersection,1);changed=1;
            }
        }
    }
    return changed;
}
FN(native_gui_desk_InvalidateNormalCovered)
void native_gui_desk_InvalidateNormalCovered(u32 window)
{
    Rect rect;native_gui_internal_OuterRectToScreen(window,&rect);native_gui_desk_InvalidateCovered(&native_gui_z_normal,window,&rect);
    native_gui_PostMessage(window,0xb1,0,0);
}
FN(native_gui_desk_InvalidateTopmostCovered)
void native_gui_desk_InvalidateTopmostCovered(u32 window)
{
    Rect rect;native_gui_internal_OuterRectToScreen(window,&rect);
    if(native_gui_desk_InvalidateCovered(&native_gui_z_topmost,window,&rect))native_gui_PostMessage(window,0xb1,0,0);
}
FN(native_gui_desk_RebuildLower)
void native_gui_desk_RebuildLower(const volatile ZList *list,u32 window,const volatile Rect *damage)
{
    volatile ZNode *node=list->root;while(node->window!=window)node=node->link;
    for(node=node->link;node;node=node->link){
        u32 other=node->window;
        if(DRAWABLE(other)){
            Rect outer,local;native_gui_internal_OuterRectToScreen(other,&outer);native_gui_internal_SetWindowVisible(other,&outer);
            if(list==&native_gui_z_topmost)native_gui_internal_SubtractHigherWindows(&native_gui_z_topmost,other);
            else{native_gui_internal_SubtractAllWindows(&native_gui_z_topmost,other);native_gui_internal_SubtractHigherWindows(&native_gui_z_normal,other);}
            volatile ClipState *state=(void*)GUI_WINDOW_WORD(other,visible_clip);state->version=state->version+1;
            if(native_gui_IntersectRect(&outer,damage,&outer)){
                native_gui_desk_ScreenRectToOuter(other,&outer,&local);native_gui_SendMessage(other,0xb2,0,(u32)&local);
                native_gui_desk_ScreenRectToClient(other,&outer,&local);native_gui_InvalidateRect(other,&local,1);
            }
        }
    }
}
FN(native_gui_desk_RebuildNormal)
void native_gui_desk_RebuildNormal(const volatile ZList *list,const volatile Rect *damage)
{
    for(volatile ZNode *node=list->root;node;node=node->link){
        u32 window=node->window;
        if(DRAWABLE(window)){
            Rect outer,local;native_gui_internal_OuterRectToScreen(window,&outer);native_gui_internal_SetWindowVisible(window,&outer);
            native_gui_internal_SubtractAllWindows(&native_gui_z_topmost,window);native_gui_internal_SubtractHigherWindows(&native_gui_z_normal,window);
            volatile ClipState *state=(void*)GUI_WINDOW_WORD(window,visible_clip);state->version=state->version+1;
            if(native_gui_IntersectRect(&outer,damage,&outer)){
                native_gui_desk_ScreenRectToOuter(window,&outer,&local);native_gui_SendMessage(window,0xb2,0,(u32)&local);
                native_gui_desk_ScreenRectToClient(window,&outer,&local);native_gui_InvalidateRect(window,&local,1);
            }
        }
    }
}
