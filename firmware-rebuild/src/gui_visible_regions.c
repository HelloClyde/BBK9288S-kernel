/* Private desktop/visible-region and z-order occlusion algorithms. */
#include "visible_abi.h"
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
    native_gui_SendMessage(0,0xd0,0,0);native_gui_PostMessage(0,0xe0,0,0);return 1;
}
FN(native_gui_internal_OuterRectToScreen)
void native_gui_internal_OuterRectToScreen(u32 window,volatile Rect *out)
{
    out->left=(int)W32(window,4);out->top=(int)W32(window,8);out->right=(int)W32(window,12);out->bottom=(int)W32(window,16);
    while((window=W32(window,188))){
        out->left=add32(out->left,(int)W32(window,20));out->top=add32(out->top,(int)W32(window,24));
        out->right=add32(out->right,(int)W32(window,20));out->bottom=add32(out->bottom,(int)W32(window,24));
    }
}
FN(native_gui_internal_SetWindowVisible)
void native_gui_internal_SetWindowVisible(u32 window,const volatile Rect *rect)
{
    volatile ClipState *state=(void*)W32(window,96);Rect intersection;
    native_gui_IntersectRect(&intersection,rect,&native_gui_visible_desktop);native_gui_SetClipRgn(&state->region,&intersection);
}
FN(native_gui_internal_SubtractAllWindows)
void native_gui_internal_SubtractAllWindows(const volatile ZList *list,u32 window)
{
    for(volatile ZNode *n=list->root;n;n=n->link){
        u32 other=n->window;
        if(W32(other,36)&0x08000000u){Rect rect;native_gui_internal_OuterRectToScreen(other,&rect);native_gui_SubtractClipRect((void*)W32(window,96),&rect);}
    }
}
FN(native_gui_internal_SubtractFromList)
void native_gui_internal_SubtractFromList(const volatile ZList *list,const volatile Rect *rect)
{
    for(volatile ZNode *n=list->root;n;n=n->link){
        u32 window=n->window;if(W32(window,36)&0x08000000u){volatile ClipState *state=(void*)W32(window,96);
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
        u32 other=n->window;if(W32(other,36)&0x08000000u){volatile ClipState *state=(void*)W32(other,96);
            native_gui_SubtractClipRect(&state->region,rect);state->version=state->version+1;}
    }
}
FN(native_gui_internal_SubtractHigherWindows)
void native_gui_internal_SubtractHigherWindows(const volatile ZList *list,u32 window)
{
    volatile ClipState *state=(void*)W32(window,96);
    for(volatile ZNode *n=list->root;n && n->window!=window;n=n->link){
        u32 other=n->window;
        if(W32(other,36)&0x08000000u){Rect rect;native_gui_internal_OuterRectToScreen(other,&rect);native_gui_SubtractClipRect(&state->region,&rect);}
    }
}
FN(native_gui_internal_RebuildScreenVisible)
void native_gui_internal_RebuildScreenVisible(u32 menu)
{
    native_gui_SetClipRgn(&native_gui_screen_clip_state.region,&native_gui_visible_desktop);
    for(volatile ZNode *n=native_gui_z_topmost.root;n;n=n->link){u32 window=n->window;
        if(W32(window,36)&0x08000000u){Rect rect;native_gui_internal_OuterRectToScreen(window,&rect);native_gui_SubtractClipRect(&native_gui_screen_clip_state.region,&rect);}}
    for(volatile ZNode *n=native_gui_z_normal.root;n;n=n->link){u32 window=n->window;
        if(W32(window,36)&0x08000000u){Rect rect;native_gui_internal_OuterRectToScreen(window,&rect);native_gui_SubtractClipRect(&native_gui_screen_clip_state.region,&rect);}}
    for(;menu;menu=W32(menu,48))native_gui_SubtractClipRect(&native_gui_screen_clip_state.region,(volatile Rect*)menu);
    native_gui_screen_clip_state.version=native_gui_screen_clip_state.version+1;
}
FN(native_gui_internal_RebuildAllVisible)
void native_gui_internal_RebuildAllVisible(void)
{
    for(volatile ZNode *n=native_gui_z_topmost.root;n;n=n->link){u32 window=n->window;
        if(W32(window,36)&0x08000000u){Rect rect;native_gui_internal_OuterRectToScreen(window,&rect);native_gui_internal_SetWindowVisible(window,&rect);
            native_gui_internal_SubtractHigherWindows(&native_gui_z_topmost,window);
            for(u32 menu=native_gui_menu_chain;menu;menu=W32(menu,48))native_gui_SubtractClipRect((void*)W32(window,96),(volatile Rect*)menu);
            volatile ClipState *state=(void*)W32(window,96);state->version=state->version+1;}}
    for(volatile ZNode *n=native_gui_z_normal.root;n;n=n->link){u32 window=n->window;
        if(W32(window,36)&0x08000000u){Rect rect;native_gui_internal_OuterRectToScreen(window,&rect);native_gui_internal_SetWindowVisible(window,&rect);
            native_gui_internal_SubtractAllWindows(&native_gui_z_topmost,window);native_gui_internal_SubtractHigherWindows(&native_gui_z_normal,window);
            for(u32 menu=native_gui_menu_chain;menu;menu=W32(menu,48))native_gui_SubtractClipRect((void*)W32(window,96),(volatile Rect*)menu);
            volatile ClipState *state=(void*)W32(window,96);state->version=state->version+1;}}
    native_gui_internal_RebuildScreenVisible(native_gui_menu_chain);
}
