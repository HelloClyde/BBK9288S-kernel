/* Hosted ownership, z-order attachment, visibility and activation sequencing. */
#include "native_gui_class_records.h"
#include "desktop_abi.h"
#include "native_window_fields.h"
FN(native_gui_desk_OffsetSiblings)
void native_gui_desk_OffsetSiblings(u32 window,int dx,int dy)
{
    do{
        if(window){
            GUI_WINDOW_WORD(window,client.left)=(u32)add32((int)GUI_WINDOW_WORD(window,client.left),dx);GUI_WINDOW_WORD(window,client.right)=(u32)add32((int)GUI_WINDOW_WORD(window,client.right),dx);
            GUI_WINDOW_WORD(window,client.top)=(u32)add32((int)GUI_WINDOW_WORD(window,client.top),dy);GUI_WINDOW_WORD(window,client.bottom)=(u32)add32((int)GUI_WINDOW_WORD(window,client.bottom),dy);
            GUI_WINDOW_WORD(window,outer.left)=(u32)add32((int)GUI_WINDOW_WORD(window,outer.left),dx);GUI_WINDOW_WORD(window,outer.right)=(u32)add32((int)GUI_WINDOW_WORD(window,outer.right),dx);
            GUI_WINDOW_WORD(window,outer.top)=(u32)add32((int)GUI_WINDOW_WORD(window,outer.top),dy);GUI_WINDOW_WORD(window,outer.bottom)=(u32)add32((int)GUI_WINDOW_WORD(window,outer.bottom),dy);
        }
        window=GUI_WINDOW_WORD(window,link.control.next);
    }while(window);
}
FN(native_gui_desk_Raise)
u32 native_gui_desk_Raise(u32 window,unsigned operation,u32 extra)
{
    if(!window)return native_gui_desk_active;
    volatile ZNode *head=(GUI_WINDOW_WORD(window,extra_style)&8)?native_gui_z_topmost.root:native_gui_z_normal.root;
    u32 front=W32((u32)head,offsetof(ZNode,window));
    if(front && KIND(front)==DESKTOP_CONTROL_KIND && DRAWABLE(front)){
        native_gui_desk_Hide(front);native_gui_desk_SetAncestorFocus(front,0);native_gui_SendNotifyMessage(GUI_WINDOW_WORD(front,parent),0x34,operation,extra);
    }
    if(native_gui_desk_IsFront(window) && DRAWABLE(window))return native_gui_desk_active;
    Rect rect;native_gui_internal_OuterRectToScreen(window,&rect);native_gui_internal_SetWindowVisible(window,&rect);
    if(!(GUI_WINDOW_WORD(window,extra_style)&8))native_gui_internal_SubtractAllWindows(&native_gui_z_topmost,window);
    volatile ClipState *state=(void*)GUI_WINDOW_WORD(window,visible_clip);state->version=state->version+1;
    if(!DRAWABLE(window)){
        native_gui_desk_MoveToFront((GUI_WINDOW_WORD(window,extra_style)&8)?&native_gui_z_topmost:&native_gui_z_normal,window);
        if(GUI_WINDOW_WORD(window,extra_style)&8)native_gui_desk_OccludeTopmost(window);else native_gui_desk_OccludeNormal(window);
        GUI_WINDOW_WORD(window,style)=GUI_WINDOW_WORD(window,style)|0x08000000u;native_gui_SendMessage(window,0xb2,0,0);native_gui_InvalidateRect(window,0,1);
    }else{
        native_gui_SendMessage(window,0xb2,0,0);
        if(GUI_WINDOW_WORD(window,extra_style)&8)native_gui_desk_InvalidateTopmostCovered(window);else native_gui_desk_InvalidateNormalCovered(window);
        native_gui_desk_MoveToFront((GUI_WINDOW_WORD(window,extra_style)&8)?&native_gui_z_topmost:&native_gui_z_normal,window);
    }
    return operation==4?native_gui_desk_active:native_gui_desk_Activate(window);
}
FN(native_gui_desk_InsertNormal)
void native_gui_desk_InsertNormal(u32 window)
{
    Rect rect;native_gui_internal_OuterRectToScreen(window,&rect);native_gui_internal_SetWindowVisible(window,&rect);
    native_gui_internal_SubtractAllWindows(&native_gui_z_topmost,window);native_gui_internal_SubtractHigherWindows(&native_gui_z_normal,window);
    volatile ClipState *state=(void*)GUI_WINDOW_WORD(window,visible_clip);state->version=state->version+1;
    native_gui_internal_SubtractLowerWindows(&native_gui_z_normal,window,&rect);native_gui_internal_SubtractFromScreen(&rect);
}
FN(native_gui_desk_InsertTopmost)
void native_gui_desk_InsertTopmost(u32 window)
{
    Rect rect;native_gui_internal_OuterRectToScreen(window,&rect);native_gui_internal_SetWindowVisible(window,&rect);
    native_gui_internal_SubtractHigherWindows(&native_gui_z_topmost,window);
    volatile ClipState *state=(void*)GUI_WINDOW_WORD(window,visible_clip);state->version=state->version+1;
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
    if(GUI_WINDOW_WORD(window,extra_style)&8)native_gui_desk_InsertTopmost(window);else native_gui_desk_InsertNormal(window);
    GUI_WINDOW_WORD(window,style)=GUI_WINDOW_WORD(window,style)|0x08000000u;native_gui_SendMessage(window,0xb2,0,0);native_gui_InvalidateRect(window,0,1);
    if((GUI_WINDOW_WORD(window,extra_style)&8) || (activate && native_gui_desk_NormalAbove(window,native_gui_desk_active)))return native_gui_desk_Activate(window);
    return 0;
}
FN(native_gui_desk_HostedAppend)
void native_gui_desk_HostedAppend(u32 host,u32 window)
{
    GUI_WINDOW_WORD(window,link.main.next_hosted)=0;u32 head=GUI_WINDOW_WORD(host,link.main.first_hosted);
    if(!head){GUI_WINDOW_WORD(host,link.main.first_hosted)=window;return;}
    u32 next;while((next=GUI_WINDOW_WORD(head,link.main.next_hosted)))head=next;GUI_WINDOW_WORD(head,link.main.next_hosted)=window;
}
FN(native_gui_desk_HostedRemove)
void native_gui_desk_HostedRemove(u32 host,u32 window)
{
    u32 current=GUI_WINDOW_WORD(host,link.main.first_hosted);
    if(current==window){GUI_WINDOW_WORD(host,link.main.first_hosted)=GUI_WINDOW_WORD(current,link.main.next_hosted);return;}
    for(;current;){u32 next=GUI_WINDOW_WORD(current,link.main.next_hosted);if(next==window){GUI_WINDOW_WORD(current,link.main.next_hosted)=GUI_WINDOW_WORD(next,link.main.next_hosted);return;}current=next;}
}
FN(native_gui_desk_RootHostedAppend)
void native_gui_desk_RootHostedAppend(u32 root,u32 window)
{
    if(!GUI_WINDOW_WORD(root,link.main.next_hosted)){
        if(root!=window){GUI_WINDOW_WORD(window,link.main.next_hosted)=0;GUI_WINDOW_WORD(root,link.main.next_hosted)=window;}return;
    }
    u32 current=GUI_WINDOW_WORD(root,link.main.next_hosted);GUI_WINDOW_WORD(window,link.main.next_hosted)=0;
    u32 last=0;while(current){last=current;current=GUI_WINDOW_WORD(last,link.main.next_hosted);}GUI_WINDOW_WORD(last,link.main.next_hosted)=window;
}
FN(native_gui_desk_RootHostedRemove)
void native_gui_desk_RootHostedRemove(u32 root,u32 window)
{
    if(window==native_gui_desk_host_root){native_gui_desk_host_root=GUI_WINDOW_WORD(root,link.main.next_hosted);return;}
    for(u32 next;(next=GUI_WINDOW_WORD(root,link.main.next_hosted));root=next){if(next==window){GUI_WINDOW_WORD(root,link.main.next_hosted)=GUI_WINDOW_WORD(next,link.main.next_hosted);return;}}
}
FN(native_gui_desk_AttachMain)
u32 native_gui_desk_AttachMain(u32 window,u32 node)
{
    if(!native_gui_desk_host_root)native_gui_desk_host_root=window;
    u32 host=GUI_WINDOW_WORD(window,link.main.host);
    if(host==0xffffffffu)native_gui_desk_RootHostedAppend(native_gui_desk_host_root,window);
    else if(host)native_gui_desk_HostedAppend(host,window);
    native_gui_desk_InitVisible(window);native_gui_desk_InitInvalid(window);W32(node,offsetof(ZNode,window))=window;
    volatile ZList *list=(GUI_WINDOW_WORD(window,extra_style)&8)?&native_gui_z_topmost:&native_gui_z_normal;
    native_gui_desk_ListPush(list,(volatile ZNode*)node);
    if(!DRAWABLE(window))return 0;
    if(GUI_WINDOW_WORD(window,extra_style)&8)native_gui_desk_OccludeTopmost(window);else native_gui_desk_OccludeNormal(window);
    native_gui_SendMessage(window,0xb2,0,0);native_gui_SendNotifyMessage(window,0xa0,0x100,0);
    native_gui_InvalidateRect(window,0,1);return native_gui_desk_Activate(window);
}
FN(native_gui_desk_HideNormal)
u32 native_gui_desk_HideNormal(u32 window)
{
    Rect rect,intersection;GUI_WINDOW_WORD(window,style)=GUI_WINDOW_WORD(window,style)&~0x08000000u;native_gui_internal_OuterRectToScreen(window,&rect);
    native_gui_desk_RebuildLower(&native_gui_z_normal,window,&rect);native_gui_internal_RebuildScreenVisible(0);
    native_gui_IntersectRect(&intersection,&rect,&native_gui_visible_desktop);return (unsigned)native_gui_desktop_proc(0,0xe0,0,(u32)&intersection);
}
FN(native_gui_desk_HideTopmost)
u32 native_gui_desk_HideTopmost(u32 window)
{
    Rect rect,intersection;GUI_WINDOW_WORD(window,style)=GUI_WINDOW_WORD(window,style)&~0x08000000u;native_gui_internal_OuterRectToScreen(window,&rect);
    native_gui_desk_RebuildLower(&native_gui_z_topmost,window,&rect);native_gui_desk_RebuildNormal(&native_gui_z_normal,&rect);
    native_gui_internal_RebuildScreenVisible(0);native_gui_IntersectRect(&intersection,&rect,&native_gui_visible_desktop);
    return (unsigned)native_gui_desktop_proc(0,0xe0,0,(u32)&intersection);
}
FN(native_gui_desk_Hide)
u32 native_gui_desk_Hide(u32 window)
{
    if(DRAWABLE(window)){
        if(GUI_WINDOW_WORD(window,extra_style)&8)native_gui_desk_HideTopmost(window);else native_gui_desk_HideNormal(window);
        u32 active=native_gui_desk_active;
        if(active==window){native_gui_desk_Activate(native_gui_desk_FallbackActive());return native_gui_desk_active;}
        return active;
    }
    return 0;
}
FN(native_gui_desk_DetachMain)
u32 native_gui_desk_DetachMain(u32 window)
{
    u32 host=GUI_WINDOW_WORD(window,link.main.host);
    if(host==0xffffffffu)native_gui_desk_RootHostedRemove(native_gui_desk_host_root,window);
    else if(host)native_gui_desk_HostedRemove(host,window);
    if(DRAWABLE(window)){
        if(GUI_WINDOW_WORD(window,extra_style)&8)native_gui_desk_HideTopmost(window);else native_gui_desk_HideNormal(window);
        if(native_gui_desk_active==window){
            native_gui_desk_Activate(native_gui_desk_FallbackActive());if(native_gui_desk_active==window)native_gui_desk_active=0;
        }
    }
    native_gui_desk_ListRemove((GUI_WINDOW_WORD(window,extra_style)&8)?&native_gui_z_topmost:&native_gui_z_normal,window);return native_gui_desk_active;
}
FN(native_gui_desk_AttachChild)
u32 native_gui_desk_AttachChild(u32 parent,u32 window)
{
    u32 previous=GUI_WINDOW_WORD(parent,first_child);GUI_WINDOW_WORD(window,link.control.next)=0;
    if(!previous)GUI_WINDOW_WORD(parent,first_child)=window;
    else{u32 next;while((next=GUI_WINDOW_WORD(previous,link.control.next)))previous=next;GUI_WINDOW_WORD(previous,link.control.next)=window;}
    GUI_WINDOW_WORD(window,link.control.previous)=previous;native_gui_desk_InitInvalid(window);
    if(GUI_WINDOW_WORD(window,extra_style)&0x40000000u){
        u32 node=GUI_WINDOW_WORD(window,z_node);native_gui_desk_InitVisible(window);W32(node,offsetof(ZNode,window))=window;
        native_gui_desk_ListPush((GUI_WINDOW_WORD(window,extra_style)&8)?&native_gui_z_topmost:&native_gui_z_normal,(volatile ZNode*)node);
        if(DRAWABLE(window)){if(GUI_WINDOW_WORD(window,extra_style)&8)native_gui_desk_OccludeTopmost(window);else native_gui_desk_OccludeNormal(window);}
    }
    u32 record=GUI_WINDOW_WORD(window,link.control.class_record);
    unsigned count=W32(record,offsetof(native_gui_class_record,use_count))+1;
    W32(record,offsetof(native_gui_class_record,use_count))=count;
    return count;
}
FN(native_gui_desk_DetachChild)
u32 native_gui_desk_DetachChild(u32 parent,u32 window)
{
    u32 current=GUI_WINDOW_WORD(parent,first_child);unsigned removed=0;if(!current)return 0;
    if(current==window){u32 next=GUI_WINDOW_WORD(window,link.control.next);GUI_WINDOW_WORD(parent,first_child)=next;if(next)GUI_WINDOW_WORD(next,link.control.previous)=0;removed=1;}
    else for(;;current=GUI_WINDOW_WORD(current,link.control.next)){
        u32 next=GUI_WINDOW_WORD(current,link.control.next);if(!next)break;
        if(next==window){u32 after=GUI_WINDOW_WORD(window,link.control.next);GUI_WINDOW_WORD(current,link.control.next)=after;removed=1;if(after)GUI_WINDOW_WORD(after,link.control.previous)=GUI_WINDOW_WORD(window,link.control.previous);break;}
    }
    unsigned exstyle=GUI_WINDOW_WORD(window,extra_style);
    if(exstyle&0x40000000u){
        if(DRAWABLE(window)){if(exstyle&8)native_gui_desk_HideTopmost(window);else native_gui_desk_HideNormal(window);}
        native_gui_desk_ListRemove((GUI_WINDOW_WORD(window,extra_style)&8)?&native_gui_z_topmost:&native_gui_z_normal,window);
    }
    if(removed){
        u32 record=GUI_WINDOW_WORD(window,link.control.class_record);
        W32(record,offsetof(native_gui_class_record,use_count))=
            W32(record,offsetof(native_gui_class_record,use_count))-1;
    }
    return removed;
}

/* Existing GUI initialization owns all writes, including cold startup. */
__attribute__((used,aligned(4),section(".bss.native_gui_desk_active")))
__typeof__(native_gui_desk_active) native_gui_desk_active;
_Static_assert(sizeof(native_gui_desk_active)==4,"native_gui_desk_active RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_desk_capture")))
__typeof__(native_gui_desk_capture) native_gui_desk_capture;
_Static_assert(sizeof(native_gui_desk_capture)==4,"native_gui_desk_capture RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_desk_host_root")))
__typeof__(native_gui_desk_host_root) native_gui_desk_host_root;
_Static_assert(sizeof(native_gui_desk_host_root)==4,"native_gui_desk_host_root RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_desk_help_window")))
__typeof__(native_gui_desk_help_window) native_gui_desk_help_window;
_Static_assert(sizeof(native_gui_desk_help_window)==4,"native_gui_desk_help_window RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_desk_help_timeout")))
__typeof__(native_gui_desk_help_timeout) native_gui_desk_help_timeout;
_Static_assert(sizeof(native_gui_desk_help_timeout)==4,"native_gui_desk_help_timeout RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_desk_preprocessor")))
__typeof__(native_gui_desk_preprocessor) native_gui_desk_preprocessor;
_Static_assert(sizeof(native_gui_desk_preprocessor)==4,"native_gui_desk_preprocessor RAM extent");

/* Fixed uninitialized storage. Only existing GUI routines write it. */
__attribute__((used,aligned(4),section(".bss.native_gui_desk_pinned")))
__typeof__(native_gui_desk_pinned) native_gui_desk_pinned;
_Static_assert(sizeof(native_gui_desk_pinned)==4,"native_gui_desk_pinned RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_desk_menu")))
__typeof__(native_gui_desk_menu) native_gui_desk_menu;
_Static_assert(sizeof(native_gui_desk_menu)==4,"native_gui_desk_menu RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_desk_tick_now")))
__typeof__(native_gui_desk_tick_now) native_gui_desk_tick_now;
_Static_assert(sizeof(native_gui_desk_tick_now)==4,"native_gui_desk_tick_now RAM extent");
