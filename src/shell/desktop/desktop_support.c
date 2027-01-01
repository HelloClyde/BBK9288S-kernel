/* Coordinate, invalid/visible setup, intrusive ownership and activation. */
#include "native_gui_rom_views.h"
#include "desktop_abi.h"
#include "native_window_fields.h"
#include "native_desktop_ime.h"
#include "native_window_input.h"
#include "native_shell_windows.h"
FN(native_gui_desk_InitZList)
void native_gui_desk_InitZList(volatile ZList *list,BlockHeap *heap)
{list->count=0;W32((u32)list,offsetof(ZList,heap))=(u32)heap;list->root=0;}
FN(native_gui_desk_NextEnabledMain)
u32 native_gui_desk_NextEnabledMain(u32 window)
{
    volatile ZNode *node=window?((volatile ZNode*)GUI_WINDOW_WORD(window,z_node))->link:native_gui_z_normal.root;
    for(;node;node=node->link){u32 candidate=node->window;
        if(KIND(candidate)!=DESKTOP_CONTROL_KIND && (GUI_WINDOW_WORD(candidate,style)&(DEFAULT_WS_VISIBLE|DEFAULT_WS_DISABLED))==DEFAULT_WS_VISIBLE)return candidate;}
    return 0;
}
FN(native_gui_desk_ClientRectToScreen)
void native_gui_desk_ClientRectToScreen(u32 window,const volatile Rect *source,volatile Rect *out)
{
    out->top=add32(source->top,(int)GUI_WINDOW_WORD(window,client.top));out->left=add32(source->left,(int)GUI_WINDOW_WORD(window,client.left));
    out->right=add32(source->right,(int)GUI_WINDOW_WORD(window,client.left));out->bottom=add32(source->bottom,(int)GUI_WINDOW_WORD(window,client.top));
    while((window=GUI_WINDOW_WORD(window,parent))){
        out->top=add32(out->top,(int)GUI_WINDOW_WORD(window,client.top));out->left=add32(out->left,(int)GUI_WINDOW_WORD(window,client.left));
        out->right=add32(out->right,(int)GUI_WINDOW_WORD(window,client.left));out->bottom=add32(out->bottom,(int)GUI_WINDOW_WORD(window,client.top));
    }
}
FN(native_gui_desk_ClientBoundsToScreen)
void native_gui_desk_ClientBoundsToScreen(u32 window,volatile Rect *out)
{
    out->left=(int)GUI_WINDOW_WORD(window,client.left);out->top=(int)GUI_WINDOW_WORD(window,client.top);out->right=(int)GUI_WINDOW_WORD(window,client.right);out->bottom=(int)GUI_WINDOW_WORD(window,client.bottom);
    while((window=GUI_WINDOW_WORD(window,parent))){
        out->left=add32(out->left,(int)GUI_WINDOW_WORD(window,client.left));out->top=add32(out->top,(int)GUI_WINDOW_WORD(window,client.top));
        out->right=add32(out->right,(int)GUI_WINDOW_WORD(window,client.left));out->bottom=add32(out->bottom,(int)GUI_WINDOW_WORD(window,client.top));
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
    u32 parent=GUI_WINDOW_WORD(window,parent);
    if(enabled){for(;parent;parent=GUI_WINDOW_WORD(parent,parent)){GUI_WINDOW_WORD(parent,focused_child)=window;window=parent;}}
    else for(;parent;parent=GUI_WINDOW_WORD(parent,parent))GUI_WINDOW_WORD(parent,focused_child)=0;
}
FN(native_gui_desk_FallbackActive)
u32 native_gui_desk_FallbackActive(void)
{
    for(volatile ZNode *n=native_gui_z_normal.root;n;n=n->link){u32 window=n->window;if(KIND(window)!=DESKTOP_CONTROL_KIND && DRAWABLE(window))return window;}
    for(volatile ZNode *n=native_gui_z_topmost.root;n;n=n->link){u32 window=n->window;if(KIND(window)!=DESKTOP_CONTROL_KIND && DRAWABLE(window))return window;}
    return 0;
}
FN(native_gui_desk_Pin)
u32 native_gui_desk_Pin(u32 window)
{
    if(native_gui_desk_pinned)return (u32)DESKTOP_IME_ALREADY_PINNED;
    if(!native_gui_internal_CheckedMainWindow(window))return 0xffffffffu;
    native_gui_desk_pinned=window;native_gui_SendNotifyMessage(window,TARGET_MSG_IME_SETTARGET,native_gui_desk_active,0);return 0;
}
FN(native_gui_desk_Unpin)
u32 native_gui_desk_Unpin(u32 window)
{ if(native_gui_desk_pinned!=window)return (u32)DESKTOP_IME_OWNER_MISMATCH;native_gui_desk_pinned=0;return 0; }
FN(native_gui_desk_PinnedDialog)
u32 native_gui_desk_PinnedDialog(u32 wp,u32 lp)
{ u32 window=native_gui_desk_pinned;if(!window)return (u32)DESKTOP_IME_NOT_REGISTERED;native_gui_SendMessage(window,DESK_MSG_IME_SETSTATUS,wp,lp);return 0; }
FN(native_gui_desk_PinnedAction)
u32 native_gui_desk_PinnedAction(u32 wp)
{ u32 window=native_gui_desk_pinned;return window?(unsigned)native_gui_SendMessage(window,DESK_MSG_IME_GETSTATUS,wp,0):(u32)DESKTOP_IME_NOT_REGISTERED; }
FN(native_gui_desk_ScreenRectToClient)
void native_gui_desk_ScreenRectToClient(u32 window,const volatile Rect *source,volatile Rect *out)
{
    out->top=sub32(source->top,(int)GUI_WINDOW_WORD(window,client.top));out->left=sub32(source->left,(int)GUI_WINDOW_WORD(window,client.left));
    out->right=sub32(source->right,(int)GUI_WINDOW_WORD(window,client.left));out->bottom=sub32(source->bottom,(int)GUI_WINDOW_WORD(window,client.top));
    while((window=GUI_WINDOW_WORD(window,parent))){
        out->top=sub32(out->top,(int)GUI_WINDOW_WORD(window,client.top));out->left=sub32(out->left,(int)GUI_WINDOW_WORD(window,client.left));
        out->right=sub32(out->right,(int)GUI_WINDOW_WORD(window,client.left));out->bottom=sub32(out->bottom,(int)GUI_WINDOW_WORD(window,client.top));
    }
}
FN(native_gui_desk_ScreenRectToOuter)
void native_gui_desk_ScreenRectToOuter(u32 window,const volatile Rect *source,volatile Rect *out)
{
    out->top=sub32(source->top,(int)GUI_WINDOW_WORD(window,outer.top));out->left=sub32(source->left,(int)GUI_WINDOW_WORD(window,outer.left));
    out->right=sub32(source->right,(int)GUI_WINDOW_WORD(window,outer.left));out->bottom=sub32(source->bottom,(int)GUI_WINDOW_WORD(window,outer.top));
    while((window=GUI_WINDOW_WORD(window,parent))){
        out->top=sub32(out->top,(int)GUI_WINDOW_WORD(window,client.top));out->left=sub32(out->left,(int)GUI_WINDOW_WORD(window,client.left));
        out->right=sub32(out->right,(int)GUI_WINDOW_WORD(window,client.left));out->bottom=sub32(out->bottom,(int)GUI_WINDOW_WORD(window,client.top));
    }
}
FN(native_gui_desk_OccludeNormal)
void native_gui_desk_OccludeNormal(u32 window)
{
    Rect rect;native_gui_internal_OuterRectToScreen(window,&rect);native_gui_internal_SubtractAllWindows(&native_gui_z_topmost,window);
    volatile ClipState *state=(void*)GUI_WINDOW_WORD(window,visible_clip);state->version=state->version+1;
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
    volatile ZNode *node=(GUI_WINDOW_WORD(window,extra_style)&TARGET_WS_EX_TOPMOST)?native_gui_z_topmost.root:native_gui_z_normal.root;
    return W32((u32)node,offsetof(ZNode,window))==window;
}
FN(native_gui_desk_Activate)
u32 native_gui_desk_Activate(u32 window)
{
    u32 locked=native_gui_desk_pinned;
    if(locked && locked==window)return native_gui_desk_active;
    if(window==native_gui_desk_active)return window;
    u32 old=native_gui_desk_active,pinned=native_gui_desk_pinned;
    if(pinned)native_gui_SendNotifyMessage(pinned,TARGET_MSG_IME_SETTARGET,window,0);
    native_gui_desk_active=window;
    if(window){
        native_gui_SendMessage(window,DEFAULT_MSG_NCACTIVATE,1,0);
        native_gui_SendNotifyMessage(window,WIN_MSG_ACTIVE,1,0);
        native_gui_SendNotifyMessage(window,WIN_MSG_SETFOCUS,0,0);
    }
    if(old && DRAWABLE(old)){
        native_gui_SendMessage(old,DEFAULT_MSG_NCACTIVATE,0,0);
        /* Factory sends the inactive notification to the incoming window.
         * Only the focus-loss request is sent to the old one here. */
        native_gui_SendNotifyMessage(window,WIN_MSG_ACTIVE,0,0);
        native_gui_SendNotifyMessage(old,WIN_MSG_KILLFOCUS,0,0);
    }
    return old;
}
FN(native_gui_desk_InitVisible)
void native_gui_desk_InitVisible(u32 window)
{
    Rect outer,intersection;native_gui_internal_OuterRectToScreen(window,&outer);((volatile ClipState*)GUI_WINDOW_WORD(window,visible_clip))->version=0;
    native_gui_InitClipRgn((void*)GUI_WINDOW_WORD(window,visible_clip),(BlockHeap*)&native_gui_visible_clip_heap);
    native_gui_IntersectRect(&intersection,&outer,&native_gui_visible_desktop);native_gui_SetClipRgn((void*)GUI_WINDOW_WORD(window,visible_clip),&intersection);
}
FN(native_gui_desk_InitInvalid)
void native_gui_desk_InitInvalid(u32 window)
{ GUI_WINDOW_WORD(window,paint_depth)=0;native_gui_InitClipRgn(INVALID(window),(BlockHeap*)&native_gui_window_clip_heap);native_gui_EmptyClipRgn(INVALID(window)); }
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
{ return window==native_gui_desk_excluded[SHELL_HOME_INDEX] || window==native_gui_desk_excluded[SHELL_STATUS_INDEX] || window==native_gui_desk_excluded[SHELL_START_INDEX]; }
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
void native_gui_UnloadBitmap(u32 bitmap){native_runtime_free(W32(bitmap,offsetof(struct NativeDesktopBitmapPrefix,pixels)));}
/* Original 02033204. The historical entry name is kept for callers.
 * This routine selects message labels, separately from desktop bitmap data.
 * The final store is unconditional, including after a failed comparison. */
FN(native_gui_desk_InitBackground)
void native_gui_desk_InitBackground(void)
{
    const signed char *charset=native_gui_GetSysCharset();
    native_gui_locale_active=native_gui_locale_original;
    if(!native_runtime_strcmp((u32)charset,(u32)GUI_GB2312_LABEL))
        native_gui_locale_active=native_gui_locale_gb;
    native_gui_locale_active=native_gui_locale_gb;
}

/* Fixed uninitialized storage. Only existing GUI routines write it. */
__attribute__((used,aligned(4),section(".bss.native_gui_locale_active")))
__typeof__(native_gui_locale_active) native_gui_locale_active;
_Static_assert(sizeof(native_gui_locale_active)==4,"native_gui_locale_active RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_desk_bitmap_payload")))
__typeof__(native_gui_desk_bitmap_payload) native_gui_desk_bitmap_payload;
_Static_assert(sizeof(native_gui_desk_bitmap_payload)==24,"native_gui_desk_bitmap_payload RAM extent");

__attribute__((used,aligned(4),section(".bss.native_gui_desk_excluded")))
__typeof__(native_gui_desk_excluded) native_gui_desk_excluded;
_Static_assert(sizeof(native_gui_desk_excluded)==12,"native_gui_desk_excluded RAM extent");

/* Initialized through the runtime data copy at 0x2380504. */
__attribute__((used,aligned(4),section(".bss.native_gui_locale_original")))
__typeof__(native_gui_locale_original) native_gui_locale_original;
_Static_assert(sizeof(native_gui_locale_original)==84,"native_gui_locale_original RAM extent");

/* Initialized through the runtime data copy at 0x2380558. */
__attribute__((used,aligned(4),section(".bss.native_gui_locale_gb")))
__typeof__(native_gui_locale_gb) native_gui_locale_gb;
_Static_assert(sizeof(native_gui_locale_gb)==84,"native_gui_locale_gb RAM extent");
