/* Private desktop/visible-region and z-order occlusion algorithms. */
#include "native_gui_control_messages.h"
#include "native_gui_window_style.h"
#include "native_window_fields.h"
#include "visible_abi.h"
#include "native_gui_menu_popup.h"
#define MENU_TRACK_WORD(base,field) W32((base),offsetof(native_gui_menu_track,field))
__attribute__((used,section(".bss.native_gui_desktop_outer")))
volatile native_gui_rectangle native_gui_desktop_outer;
__attribute__((used,section(".bss.native_gui_visible_desktop")))
volatile native_gui_rectangle native_gui_visible_desktop;
FN(native_gui_SetDesktopRect)
int native_gui_SetDesktopRect(int left,int top,int right,int bottom)
{
    native_gui_desktop_outer.left=0;native_gui_desktop_outer.top=0;
    native_gui_desktop_outer.right=add32(native_gui_GetGDCapability(0,3),1);
    native_gui_desktop_outer.bottom=add32(native_gui_GetGDCapability(0,4),1);
    native_gui_visible_desktop.left=left;native_gui_visible_desktop.top=top;
    native_gui_visible_desktop.right=right;native_gui_visible_desktop.bottom=bottom;
    native_gui_NormalizeRect(&native_gui_visible_desktop);
    native_gui_IntersectRect(&native_gui_visible_desktop,&native_gui_visible_desktop,&native_gui_desktop_outer);
    Rect desktop,unused[4];bytes_copy(&desktop,&native_gui_visible_desktop,16);
    volatile ClipNode *node=native_gui_screen_clip_state.region.head;
    if(node){
        BlockHeap *heap=native_gui_screen_clip_state.region.heap;
        do{volatile ClipNode *next=node->next;native_gui_block_free((u32)heap,(u32)node);node=next;}while(node);
    }
    native_gui_SubtractRect(unused,&native_gui_desktop_outer,&desktop);
    native_gui_InitClipRgn(&native_gui_screen_clip_state.region,(BlockHeap*)&native_gui_visible_clip_heap);
    native_gui_SetClipRgn(&native_gui_screen_clip_state.region,&native_gui_visible_desktop);native_gui_screen_clip_state.version=0;
    native_gui_SendMessage(0,BBK_MSG_STARTSESSION,0,0);native_gui_PostMessage(0,BBK_MSG_ERASEDESKTOP,0,0);return 1;
}
FN(native_gui_internal_OuterRectToScreen)
void native_gui_internal_OuterRectToScreen(u32 window,volatile Rect *out)
{
    out->left=(int)GUI_WINDOW_WORD(window,outer.left);out->top=(int)GUI_WINDOW_WORD(window,outer.top);out->right=(int)GUI_WINDOW_WORD(window,outer.right);out->bottom=(int)GUI_WINDOW_WORD(window,outer.bottom);
    while((window=GUI_WINDOW_WORD(window,parent))){
        out->left=add32(out->left,(int)GUI_WINDOW_WORD(window,client.left));out->top=add32(out->top,(int)GUI_WINDOW_WORD(window,client.top));
        out->right=add32(out->right,(int)GUI_WINDOW_WORD(window,client.left));out->bottom=add32(out->bottom,(int)GUI_WINDOW_WORD(window,client.top));
    }
}
FN(native_gui_internal_SetWindowVisible)
void native_gui_internal_SetWindowVisible(u32 window,const volatile Rect *rect)
{
    volatile ClipState *state=(void*)GUI_WINDOW_WORD(window,visible_clip);Rect intersection;
    native_gui_IntersectRect(&intersection,rect,&native_gui_visible_desktop);native_gui_SetClipRgn(&state->region,&intersection);
}
FN(native_gui_internal_SubtractAllWindows)
void native_gui_internal_SubtractAllWindows(const volatile ZList *list,u32 window)
{
    for(volatile ZNode *n=list->root;n;n=n->link){
        u32 other=n->window;
        if(GUI_WINDOW_WORD(other,style)&(unsigned)BBK_WS_VISIBLE){Rect rect;native_gui_internal_OuterRectToScreen(other,&rect);native_gui_SubtractClipRect((void*)GUI_WINDOW_WORD(window,visible_clip),&rect);}
    }
}
FN(native_gui_internal_SubtractFromList)
void native_gui_internal_SubtractFromList(const volatile ZList *list,const volatile Rect *rect)
{
    for(volatile ZNode *n=list->root;n;n=n->link){
        u32 window=n->window;if(GUI_WINDOW_WORD(window,style)&(unsigned)BBK_WS_VISIBLE){volatile ClipState *state=(void*)GUI_WINDOW_WORD(window,visible_clip);
            native_gui_SubtractClipRect(&state->region,rect);state->version=state->version+1;}
    }
}
FN(native_gui_internal_SubtractFromScreen)
void native_gui_internal_SubtractFromScreen(const volatile Rect *rect)
{ native_gui_SubtractClipRect(&native_gui_screen_clip_state.region,rect);native_gui_screen_clip_state.version=native_gui_screen_clip_state.version+1; }
FN(native_gui_internal_SubtractLowerWindows)
void native_gui_internal_SubtractLowerWindows(const volatile ZList *list,u32 window,const volatile Rect *rect)
{
    volatile ZNode *n=list->root;while(n->window!=window)n=n->link;
    while((n=n->link)){
        u32 other=n->window;if(GUI_WINDOW_WORD(other,style)&(unsigned)BBK_WS_VISIBLE){volatile ClipState *state=(void*)GUI_WINDOW_WORD(other,visible_clip);
            native_gui_SubtractClipRect(&state->region,rect);state->version=state->version+1;}
    }
}
FN(native_gui_internal_SubtractHigherWindows)
void native_gui_internal_SubtractHigherWindows(const volatile ZList *list,u32 window)
{
    volatile ClipState *state=(void*)GUI_WINDOW_WORD(window,visible_clip);
    for(volatile ZNode *n=list->root;n && n->window!=window;n=n->link){
        u32 other=n->window;
        if(GUI_WINDOW_WORD(other,style)&(unsigned)BBK_WS_VISIBLE){Rect rect;native_gui_internal_OuterRectToScreen(other,&rect);native_gui_SubtractClipRect(&state->region,&rect);}
    }
}
FN(native_gui_internal_RebuildScreenVisible)
void native_gui_internal_RebuildScreenVisible(u32 menu)
{
    native_gui_SetClipRgn(&native_gui_screen_clip_state.region,&native_gui_visible_desktop);
    for(volatile ZNode *n=native_gui_z_topmost.root;n;n=n->link){u32 window=n->window;
        if(GUI_WINDOW_WORD(window,style)&(unsigned)BBK_WS_VISIBLE){Rect rect;native_gui_internal_OuterRectToScreen(window,&rect);native_gui_SubtractClipRect(&native_gui_screen_clip_state.region,&rect);}}
    for(volatile ZNode *n=native_gui_z_normal.root;n;n=n->link){u32 window=n->window;
        if(GUI_WINDOW_WORD(window,style)&(unsigned)BBK_WS_VISIBLE){Rect rect;native_gui_internal_OuterRectToScreen(window,&rect);native_gui_SubtractClipRect(&native_gui_screen_clip_state.region,&rect);}}
    for(;menu;menu=MENU_TRACK_WORD(menu,next))native_gui_SubtractClipRect(&native_gui_screen_clip_state.region,(volatile Rect*)menu);
    native_gui_screen_clip_state.version=native_gui_screen_clip_state.version+1;
}
FN(native_gui_internal_RebuildAllVisible)
void native_gui_internal_RebuildAllVisible(void)
{
    for(volatile ZNode *n=native_gui_z_topmost.root;n;n=n->link){u32 window=n->window;
        if(GUI_WINDOW_WORD(window,style)&(unsigned)BBK_WS_VISIBLE){Rect rect;native_gui_internal_OuterRectToScreen(window,&rect);native_gui_internal_SetWindowVisible(window,&rect);
            native_gui_internal_SubtractHigherWindows(&native_gui_z_topmost,window);
            for(u32 menu=native_gui_desk_menu;menu;menu=MENU_TRACK_WORD(menu,next))native_gui_SubtractClipRect((void*)GUI_WINDOW_WORD(window,visible_clip),(volatile Rect*)menu);
            volatile ClipState *state=(void*)GUI_WINDOW_WORD(window,visible_clip);state->version=state->version+1;}}
    for(volatile ZNode *n=native_gui_z_normal.root;n;n=n->link){u32 window=n->window;
        if(GUI_WINDOW_WORD(window,style)&(unsigned)BBK_WS_VISIBLE){Rect rect;native_gui_internal_OuterRectToScreen(window,&rect);native_gui_internal_SetWindowVisible(window,&rect);
            native_gui_internal_SubtractAllWindows(&native_gui_z_topmost,window);native_gui_internal_SubtractHigherWindows(&native_gui_z_normal,window);
            for(u32 menu=native_gui_desk_menu;menu;menu=MENU_TRACK_WORD(menu,next))native_gui_SubtractClipRect((void*)GUI_WINDOW_WORD(window,visible_clip),(volatile Rect*)menu);
            volatile ClipState *state=(void*)GUI_WINDOW_WORD(window,visible_clip);state->version=state->version+1;}}
    native_gui_internal_RebuildScreenVisible(native_gui_desk_menu);
}

/* Existing GUI initialization owns all writes, including cold startup. */
__attribute__((used,aligned(4),section(".bss.native_gui_window_clip_heap")))
__typeof__(native_gui_window_clip_heap) native_gui_window_clip_heap;
_Static_assert(sizeof(native_gui_window_clip_heap)==16,"native_gui_window_clip_heap RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_visible_clip_heap")))
__typeof__(native_gui_visible_clip_heap) native_gui_visible_clip_heap;
_Static_assert(sizeof(native_gui_visible_clip_heap)==16,"native_gui_visible_clip_heap RAM extent");

/* Fixed uninitialized storage. Only existing GUI routines write it. */
__attribute__((used,aligned(4),section(".bss.native_gui_z_normal")))
__typeof__(native_gui_z_normal) native_gui_z_normal;
_Static_assert(sizeof(native_gui_z_normal)==12,"native_gui_z_normal RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_z_topmost")))
__typeof__(native_gui_z_topmost) native_gui_z_topmost;
_Static_assert(sizeof(native_gui_z_topmost)==12,"native_gui_z_topmost RAM extent");
