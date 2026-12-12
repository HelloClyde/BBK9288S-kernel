/* Coordinate, invalid/visible setup, intrusive ownership and activation. */
#include "desktop_abi.h"
FN(native_gui_desk_InitZList)
void native_gui_desk_InitZList(volatile ZList *list,BlockHeap *heap)
{list->count=0;W32((u32)list,4)=(u32)heap;list->root=0;}
FN(native_gui_desk_NextEnabledMain)
u32 native_gui_desk_NextEnabledMain(u32 window)
{
    volatile ZNode *node=window?((volatile ZNode*)W32(window,100))->link:native_gui_z_normal.root;
    for(;node;node=node->link){u32 candidate=node->window;
        if(KIND(candidate)!=0x12 && (W32(candidate,36)&0x0c000000u)==0x08000000u)return candidate;}
    return 0;
}
FN(native_gui_desk_ClientRectToScreen)
void native_gui_desk_ClientRectToScreen(u32 window,const volatile Rect *source,volatile Rect *out)
{
    out->top=add32(source->top,(int)W32(window,24));out->left=add32(source->left,(int)W32(window,20));
    out->right=add32(source->right,(int)W32(window,20));out->bottom=add32(source->bottom,(int)W32(window,24));
    while((window=W32(window,188))){
        out->top=add32(out->top,(int)W32(window,24));out->left=add32(out->left,(int)W32(window,20));
        out->right=add32(out->right,(int)W32(window,20));out->bottom=add32(out->bottom,(int)W32(window,24));
    }
}
FN(native_gui_desk_ClientBoundsToScreen)
void native_gui_desk_ClientBoundsToScreen(u32 window,volatile Rect *out)
{
    out->left=(int)W32(window,20);out->top=(int)W32(window,24);out->right=(int)W32(window,28);out->bottom=(int)W32(window,32);
    while((window=W32(window,188))){
        out->left=add32(out->left,(int)W32(window,20));out->top=add32(out->top,(int)W32(window,24));
        out->right=add32(out->right,(int)W32(window,20));out->bottom=add32(out->bottom,(int)W32(window,24));
    }
}
FN(native_gui_desk_MoveToFront)
void native_gui_desk_MoveToFront(volatile ZList *list,u32 window)
{
    volatile ZNode *node=list->root;if(node->window==window)return;
    for(;;node=node->link){volatile ZNode *next=node->link;if(!next)return;
        if(next->window==window){node->link=next->link;next->link=list->root;list->root=(ZNode*)next;return;}}
}
FN(native_gui_desk_SetAncestorFocus)
void native_gui_desk_SetAncestorFocus(u32 window,unsigned enabled)
{
    u32 parent=W32(window,188);
    if(enabled){for(;parent;parent=W32(parent,188)){W32(parent,204)=window;window=parent;}}
    else for(;parent;parent=W32(parent,188))W32(parent,204)=0;
}
FN(native_gui_desk_FallbackActive)
u32 native_gui_desk_FallbackActive(void)
{
    for(volatile ZNode *n=native_gui_z_normal.root;n;n=n->link){u32 window=n->window;if(KIND(window)!=0x12 && DRAWABLE(window))return window;}
    for(volatile ZNode *n=native_gui_z_topmost.root;n;n=n->link){u32 window=n->window;if(KIND(window)!=0x12 && DRAWABLE(window))return window;}
    return 0;
}
FN(native_gui_desk_Pin)
u32 native_gui_desk_Pin(u32 window)
{
    if(native_gui_desk_pinned)return (u32)-15;
    if(!native_gui_internal_CheckedMainWindow(window))return 0xffffffffu;
    native_gui_desk_pinned=window;native_gui_SendNotifyMessage(window,0x158,native_gui_desk_active,0);return 0;
}
FN(native_gui_desk_Unpin)
u32 native_gui_desk_Unpin(u32 window)
{ if(native_gui_desk_pinned!=window)return (u32)-16;native_gui_desk_pinned=0;return 0; }
FN(native_gui_desk_PinnedDialog)
u32 native_gui_desk_PinnedDialog(u32 wp,u32 lp)
{ u32 window=native_gui_desk_pinned;if(!window)return (u32)-17;native_gui_SendMessage(window,0x156,wp,lp);return 0; }
FN(native_gui_desk_PinnedAction)
u32 native_gui_desk_PinnedAction(u32 wp)
{ u32 window=native_gui_desk_pinned;return window?(unsigned)native_gui_SendMessage(window,0x157,wp,0):(u32)-17; }
FN(native_gui_desk_ScreenRectToClient)
void native_gui_desk_ScreenRectToClient(u32 window,const volatile Rect *source,volatile Rect *out)
{
    out->top=sub32(source->top,(int)W32(window,24));out->left=sub32(source->left,(int)W32(window,20));
    out->right=sub32(source->right,(int)W32(window,20));out->bottom=sub32(source->bottom,(int)W32(window,24));
    while((window=W32(window,188))){
        out->top=sub32(out->top,(int)W32(window,24));out->left=sub32(out->left,(int)W32(window,20));
        out->right=sub32(out->right,(int)W32(window,20));out->bottom=sub32(out->bottom,(int)W32(window,24));
    }
}
FN(native_gui_desk_ScreenRectToOuter)
void native_gui_desk_ScreenRectToOuter(u32 window,const volatile Rect *source,volatile Rect *out)
{
    out->top=sub32(source->top,(int)W32(window,8));out->left=sub32(source->left,(int)W32(window,4));
    out->right=sub32(source->right,(int)W32(window,4));out->bottom=sub32(source->bottom,(int)W32(window,8));
    while((window=W32(window,188))){
        out->top=sub32(out->top,(int)W32(window,24));out->left=sub32(out->left,(int)W32(window,20));
        out->right=sub32(out->right,(int)W32(window,20));out->bottom=sub32(out->bottom,(int)W32(window,24));
    }
}
FN(native_gui_desk_OccludeNormal)
void native_gui_desk_OccludeNormal(u32 window)
{
    Rect rect;native_gui_internal_OuterRectToScreen(window,&rect);native_gui_internal_SubtractAllWindows(&native_gui_z_topmost,window);
    volatile ClipState *state=(void*)W32(window,96);state->version=state->version+1;
    native_gui_internal_SubtractLowerWindows(&native_gui_z_normal,window,&rect);native_gui_internal_SubtractFromScreen(&rect);
}
FN(native_gui_desk_OccludeTopmost)
void native_gui_desk_OccludeTopmost(u32 window)
{
    Rect rect;native_gui_internal_OuterRectToScreen(window,&rect);native_gui_internal_SubtractLowerWindows(&native_gui_z_topmost,window,&rect);
    native_gui_internal_SubtractFromList(&native_gui_z_normal,&rect);native_gui_internal_SubtractFromScreen(&rect);
}
FN(native_gui_desk_IsFront)
u32 native_gui_desk_IsFront(u32 window)
{
    volatile ZNode *node=(W32(window,40)&8)?native_gui_z_topmost.root:native_gui_z_normal.root;
    return W32((u32)node,0)==window;
}
FN(native_gui_desk_Activate)
u32 native_gui_desk_Activate(u32 window)
{
    u32 locked=native_gui_desk_pinned;
    if(locked && locked==window)return native_gui_desk_active;
    if(window==native_gui_desk_active)return window;
    u32 old=native_gui_desk_active,pinned=native_gui_desk_pinned;
    if(pinned)native_gui_SendNotifyMessage(pinned,0x158,window,0);
    native_gui_desk_active=window;
    if(window){
        native_gui_SendMessage(window,0xb3,1,0);native_gui_SendNotifyMessage(window,0x33,1,0);native_gui_SendNotifyMessage(window,0x30,0,0);
    }
    if(old && DRAWABLE(old)){
        native_gui_SendMessage(old,0xb3,0,0);native_gui_SendNotifyMessage(window,0x33,0,0);native_gui_SendNotifyMessage(old,0x31,0,0);
    }
    return old;
}
FN(native_gui_desk_InitVisible)
void native_gui_desk_InitVisible(u32 window)
{
    Rect outer,intersection;native_gui_internal_OuterRectToScreen(window,&outer);((volatile ClipState*)W32(window,96))->version=0;
    native_gui_InitClipRgn((void*)W32(window,96),(BlockHeap*)&native_gui_visible_clip_heap);
    native_gui_IntersectRect(&intersection,&outer,&native_gui_visible_desktop);native_gui_SetClipRgn((void*)W32(window,96),&intersection);
}
FN(native_gui_desk_InitInvalid)
void native_gui_desk_InitInvalid(u32 window)
{ W32(window,92)=0;native_gui_InitClipRgn(INVALID(window),(BlockHeap*)&native_gui_window_clip_heap);native_gui_EmptyClipRgn(INVALID(window)); }
FN(native_gui_desk_ListPush)
void native_gui_desk_ListPush(volatile ZList *list,volatile ZNode *node)
{ node->link=list->root;list->root=(ZNode*)node;list->count=list->count+1; }
FN(native_gui_desk_ListRemove)
void native_gui_desk_ListRemove(volatile ZList *list,u32 window)
{
    volatile ZNode *node=list->root;
    if(node->window==window)list->root=node->link;
    else{
        for(;;node=node->link){volatile ZNode *next=node->link;if(!next)break;
            if(next->window==window){node->link=next->link;break;}}
    }
    list->count=list->count-1;
}
FN(native_gui_desk_IsExcluded)
int native_gui_desk_IsExcluded(u32 window)
{ return window==native_gui_desk_excluded[1] || window==native_gui_desk_excluded[0] || window==native_gui_desk_excluded[2]; }
FN(native_gui_desk_FirstVisible)
u32 native_gui_desk_FirstVisible(void)
{
    for(volatile ZNode *node=native_gui_z_topmost.root;node;node=node->link){
        u32 window=node->window;
        if(DRAWABLE(window) && !native_gui_desk_IsExcluded(window) && window!=native_gui_desk_pinned)return window;
    }
    for(volatile ZNode *node=native_gui_z_normal.root;node;node=node->link){u32 window=node->window;if(DRAWABLE(window))return window;}
    return 0;
}
FN(native_gui_UnloadBitmap)
void native_gui_UnloadBitmap(u32 bitmap){native_runtime_free(W32(bitmap,20));}
FN(native_gui_desk_InitBackground)
void native_gui_desk_InitBackground(void)
{
    u32 name=native_gui_backend_DesktopBitmapName();native_gui_desk_bitmap=(u32)native_gui_desk_first_bitmap;
    if(!native_runtime_strcmp(name,(u32)native_gui_desk_bitmap_name))native_gui_desk_bitmap=(u32)native_gui_desk_default_bitmap;
    native_gui_desk_bitmap=(u32)native_gui_desk_default_bitmap;
}
