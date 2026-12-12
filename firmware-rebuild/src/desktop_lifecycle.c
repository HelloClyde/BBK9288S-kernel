/* Hosted ownership, z-order attachment, visibility and activation sequencing. */
#include "desktop_abi.h"
FN(native_gui_desk_OffsetSiblings)
void native_gui_desk_OffsetSiblings(u32 window,int dx,int dy)
{
    do{
        if(window){
            W32(window,20)=(u32)add32((int)W32(window,20),dx);W32(window,28)=(u32)add32((int)W32(window,28),dx);
            W32(window,24)=(u32)add32((int)W32(window,24),dy);W32(window,32)=(u32)add32((int)W32(window,32),dy);
            W32(window,4)=(u32)add32((int)W32(window,4),dx);W32(window,12)=(u32)add32((int)W32(window,12),dx);
            W32(window,8)=(u32)add32((int)W32(window,8),dy);W32(window,16)=(u32)add32((int)W32(window,16),dy);
        }
        window=W32(window,208);
    }while(window);
}
FN(native_gui_desk_Raise)
u32 native_gui_desk_Raise(u32 window,unsigned operation,u32 extra)
{
    if(!window)return native_gui_desk_active;
    volatile ZNode *head=(W32(window,40)&8)?native_gui_z_topmost.root:native_gui_z_normal.root;
    u32 front=W32((u32)head,0);
    if(front && KIND(front)==0x12 && DRAWABLE(front)){
        native_gui_desk_Hide(front);native_gui_desk_SetAncestorFocus(front,0);native_gui_SendNotifyMessage(W32(front,188),0x34,operation,extra);
    }
    if(native_gui_desk_IsFront(window) && DRAWABLE(window))return native_gui_desk_active;
    Rect rect;native_gui_internal_OuterRectToScreen(window,&rect);native_gui_internal_SetWindowVisible(window,&rect);
    if(!(W32(window,40)&8))native_gui_internal_SubtractAllWindows(&native_gui_z_topmost,window);
    volatile ClipState *state=(void*)W32(window,96);state->version=state->version+1;
    if(!DRAWABLE(window)){
        native_gui_desk_MoveToFront((W32(window,40)&8)?&native_gui_z_topmost:&native_gui_z_normal,window);
        if(W32(window,40)&8)native_gui_desk_OccludeTopmost(window);else native_gui_desk_OccludeNormal(window);
        W32(window,36)=W32(window,36)|0x08000000u;native_gui_SendMessage(window,0xb2,0,0);native_gui_InvalidateRect(window,0,1);
    }else{
        native_gui_SendMessage(window,0xb2,0,0);
        if(W32(window,40)&8)native_gui_desk_InvalidateTopmostCovered(window);else native_gui_desk_InvalidateNormalCovered(window);
        native_gui_desk_MoveToFront((W32(window,40)&8)?&native_gui_z_topmost:&native_gui_z_normal,window);
    }
    return operation==4?native_gui_desk_active:native_gui_desk_Activate(window);
}
FN(native_gui_desk_InsertNormal)
void native_gui_desk_InsertNormal(u32 window)
{
    Rect rect;native_gui_internal_OuterRectToScreen(window,&rect);native_gui_internal_SetWindowVisible(window,&rect);
    native_gui_internal_SubtractAllWindows(&native_gui_z_topmost,window);native_gui_internal_SubtractHigherWindows(&native_gui_z_normal,window);
    volatile ClipState *state=(void*)W32(window,96);state->version=state->version+1;
    native_gui_internal_SubtractLowerWindows(&native_gui_z_normal,window,&rect);native_gui_internal_SubtractFromScreen(&rect);
}
FN(native_gui_desk_InsertTopmost)
void native_gui_desk_InsertTopmost(u32 window)
{
    Rect rect;native_gui_internal_OuterRectToScreen(window,&rect);native_gui_internal_SetWindowVisible(window,&rect);
    native_gui_internal_SubtractHigherWindows(&native_gui_z_topmost,window);
    volatile ClipState *state=(void*)W32(window,96);state->version=state->version+1;
    native_gui_internal_SubtractLowerWindows(&native_gui_z_topmost,window,&rect);
    native_gui_internal_SubtractFromList(&native_gui_z_normal,&rect);native_gui_internal_SubtractFromScreen(&rect);
}
FN(native_gui_desk_NormalAbove)
unsigned native_gui_desk_NormalAbove(u32 first,u32 second)
{
    if(!first)return 0;if(!second)return 1;
    for(volatile ZNode *n=native_gui_z_normal.root;n;n=n->link){u32 window=n->window;if(window==first)return 1;if(window==second)return 0;}
    return 0;
}
FN(native_gui_desk_Show)
u32 native_gui_desk_Show(u32 window,unsigned activate)
{
    if(DRAWABLE(window))return 0;
    if(W32(window,40)&8)native_gui_desk_InsertTopmost(window);else native_gui_desk_InsertNormal(window);
    W32(window,36)=W32(window,36)|0x08000000u;native_gui_SendMessage(window,0xb2,0,0);native_gui_InvalidateRect(window,0,1);
    if((W32(window,40)&8) || (activate && native_gui_desk_NormalAbove(window,native_gui_desk_active)))return native_gui_desk_Activate(window);
    return 0;
}
FN(native_gui_desk_HostedAppend)
void native_gui_desk_HostedAppend(u32 host,u32 window)
{
    W32(window,216)=0;u32 head=W32(host,212);
    if(!head){W32(host,212)=window;return;}
    u32 next;while((next=W32(head,216)))head=next;W32(head,216)=window;
}
FN(native_gui_desk_HostedRemove)
void native_gui_desk_HostedRemove(u32 host,u32 window)
{
    u32 current=W32(host,212);
    if(current==window){W32(host,212)=W32(current,216);return;}
    for(;current;){u32 next=W32(current,216);if(next==window){W32(current,216)=W32(next,216);return;}current=next;}
}
FN(native_gui_desk_RootHostedAppend)
void native_gui_desk_RootHostedAppend(u32 root,u32 window)
{
    if(!W32(root,216)){
        if(root!=window){W32(window,216)=0;W32(root,216)=window;}return;
    }
    u32 current=W32(root,216);W32(window,216)=0;
    u32 last=0;while(current){last=current;current=W32(last,216);}W32(last,216)=window;
}
FN(native_gui_desk_RootHostedRemove)
void native_gui_desk_RootHostedRemove(u32 root,u32 window)
{
    if(window==native_gui_desk_host_root){native_gui_desk_host_root=W32(root,216);return;}
    for(u32 next;(next=W32(root,216));root=next){if(next==window){W32(root,216)=W32(next,216);return;}}
}
FN(native_gui_desk_AttachMain)
u32 native_gui_desk_AttachMain(u32 window,u32 node)
{
    if(!native_gui_desk_host_root)native_gui_desk_host_root=window;
    u32 host=W32(window,208);
    if(host==0xffffffffu)native_gui_desk_RootHostedAppend(native_gui_desk_host_root,window);
    else if(host)native_gui_desk_HostedAppend(host,window);
    native_gui_desk_InitVisible(window);native_gui_desk_InitInvalid(window);W32(node,0)=window;
    volatile ZList *list=(W32(window,40)&8)?&native_gui_z_topmost:&native_gui_z_normal;
    native_gui_desk_ListPush(list,(volatile ZNode*)node);
    if(!DRAWABLE(window))return 0;
    if(W32(window,40)&8)native_gui_desk_OccludeTopmost(window);else native_gui_desk_OccludeNormal(window);
    native_gui_SendMessage(window,0xb2,0,0);native_gui_SendNotifyMessage(window,0xa0,0x100,0);
    native_gui_InvalidateRect(window,0,1);return native_gui_desk_Activate(window);
}
FN(native_gui_desk_HideNormal)
u32 native_gui_desk_HideNormal(u32 window)
{
    Rect rect,intersection;W32(window,36)=W32(window,36)&~0x08000000u;native_gui_internal_OuterRectToScreen(window,&rect);
    native_gui_desk_RebuildLower(&native_gui_z_normal,window,&rect);native_gui_internal_RebuildScreenVisible(0);
    native_gui_IntersectRect(&intersection,&rect,&native_gui_visible_desktop);return (unsigned)native_gui_desktop_proc(0,0xe0,0,(u32)&intersection);
}
FN(native_gui_desk_HideTopmost)
u32 native_gui_desk_HideTopmost(u32 window)
{
    Rect rect,intersection;W32(window,36)=W32(window,36)&~0x08000000u;native_gui_internal_OuterRectToScreen(window,&rect);
    native_gui_desk_RebuildLower(&native_gui_z_topmost,window,&rect);native_gui_desk_RebuildNormal(&native_gui_z_normal,&rect);
    native_gui_internal_RebuildScreenVisible(0);native_gui_IntersectRect(&intersection,&rect,&native_gui_visible_desktop);
    return (unsigned)native_gui_desktop_proc(0,0xe0,0,(u32)&intersection);
}
FN(native_gui_desk_Hide)
u32 native_gui_desk_Hide(u32 window)
{
    if(DRAWABLE(window)){
        if(W32(window,40)&8)native_gui_desk_HideTopmost(window);else native_gui_desk_HideNormal(window);
        u32 active=native_gui_desk_active;
        if(active==window){native_gui_desk_Activate(native_gui_desk_FallbackActive());return native_gui_desk_active;}
        return active;
    }
    return 0;
}
FN(native_gui_desk_DetachMain)
u32 native_gui_desk_DetachMain(u32 window)
{
    u32 host=W32(window,208);
    if(host==0xffffffffu)native_gui_desk_RootHostedRemove(native_gui_desk_host_root,window);
    else if(host)native_gui_desk_HostedRemove(host,window);
    if(DRAWABLE(window)){
        if(W32(window,40)&8)native_gui_desk_HideTopmost(window);else native_gui_desk_HideNormal(window);
        if(native_gui_desk_active==window){
            native_gui_desk_Activate(native_gui_desk_FallbackActive());if(native_gui_desk_active==window)native_gui_desk_active=0;
        }
    }
    native_gui_desk_ListRemove((W32(window,40)&8)?&native_gui_z_topmost:&native_gui_z_normal,window);return native_gui_desk_active;
}
FN(native_gui_desk_AttachChild)
u32 native_gui_desk_AttachChild(u32 parent,u32 window)
{
    u32 previous=W32(parent,192);W32(window,208)=0;
    if(!previous)W32(parent,192)=window;
    else{u32 next;while((next=W32(previous,208)))previous=next;W32(previous,208)=window;}
    W32(window,212)=previous;native_gui_desk_InitInvalid(window);
    if(W32(window,40)&0x40000000u){
        u32 node=W32(window,100);native_gui_desk_InitVisible(window);W32(node,0)=window;
        native_gui_desk_ListPush((W32(window,40)&8)?&native_gui_z_topmost:&native_gui_z_normal,(volatile ZNode*)node);
        if(DRAWABLE(window)){if(W32(window,40)&8)native_gui_desk_OccludeTopmost(window);else native_gui_desk_OccludeNormal(window);}
    }
    u32 record=W32(window,216);unsigned count=W32(record,32)+1;W32(record,32)=count;return count;
}
FN(native_gui_desk_DetachChild)
u32 native_gui_desk_DetachChild(u32 parent,u32 window)
{
    u32 current=W32(parent,192);unsigned removed=0;if(!current)return 0;
    if(current==window){u32 next=W32(window,208);W32(parent,192)=next;if(next)W32(next,212)=0;removed=1;}
    else for(;;current=W32(current,208)){
        u32 next=W32(current,208);if(!next)break;
        if(next==window){u32 after=W32(window,208);W32(current,208)=after;removed=1;if(after)W32(after,212)=W32(window,212);break;}
    }
    unsigned exstyle=W32(window,40);
    if(exstyle&0x40000000u){
        if(DRAWABLE(window)){if(exstyle&8)native_gui_desk_HideTopmost(window);else native_gui_desk_HideNormal(window);}
        native_gui_desk_ListRemove((W32(window,40)&8)?&native_gui_z_topmost:&native_gui_z_normal,window);
    }
    if(removed){u32 record=W32(window,216);W32(record,32)=W32(record,32)-1;}
    return removed;
}
