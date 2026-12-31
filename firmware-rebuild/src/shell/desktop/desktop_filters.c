/* SPDX-License-Identifier: Apache-2.0 - native desktop event filters and broadcasts. */
#include "native_desktop_requests.h"
#define BROADCAST_WORD(record,field) W32((record),offsetof(native_message,field))
#include "desktop_abi.h"
FN(native_gui_desk_InitFilters)
void native_gui_desk_InitFilters(void)
{
    for(unsigned i=0;i<DESK_FILTER_COUNT;i++){
        native_gui_desk_filters[i].owner=0;
        native_gui_desk_filters[i].callback=0;
    }
    for(unsigned i=0;i<DESK_FILTER_COUNT;i++){
        native_gui_desk_input_filters[i].owner=0;
        native_gui_desk_input_filters[i].callback=0;
    }
}
FN(native_gui_desk_SetPreprocessor)
u32 native_gui_desk_SetPreprocessor(u32 hook)
{
    /* The original internal setter exchanges raw C33 addresses. Only this
     * boundary converts them to or from the actual window procedure. */
    native_proc4 previous=native_gui_desk_preprocessor;
    native_gui_desk_preprocessor=(native_proc4)hook;
    return (u32)previous;
}
FN(native_gui_desk_FindInputFilter)
unsigned native_gui_desk_FindInputFilter(void)
{
    for(volatile ZNode *n=native_gui_z_topmost.root;n;n=n->link){
        if(DRAWABLE(n->window))for(unsigned i=0;i<DESK_FILTER_COUNT;++i)if(n->window==native_gui_desk_input_filters[i].owner)return i;
    }
    return DESK_NO_INPUT_FILTER;
}
FN(native_gui_desk_RegisterFilter)
u32 native_gui_desk_RegisterFilter(u32 owner,native_proc4 callback)
{
    for(unsigned i=0;i<DESK_FILTER_COUNT;++i)if(!native_gui_desk_filters[i].owner){
        native_gui_desk_filters[i].owner=owner;
        native_gui_desk_filters[i].callback=callback;return i;}
    return 0xffffffffu;
}
FN(native_gui_desk_RegisterInputFilter)
u32 native_gui_desk_RegisterInputFilter(u32 owner,native_proc4 callback)
{
    for(unsigned i=0;i<DESK_FILTER_COUNT;++i){
        if(!native_gui_desk_input_filters[i].owner){
            native_gui_desk_input_filters[i].owner=owner;
            native_gui_desk_input_filters[i].callback=callback;
            native_gui_desk_input_selected=(u8)native_gui_desk_FindInputFilter();return i+DESK_INPUT_FILTER_BASE;}
        if(native_gui_desk_input_filters[i].owner==owner)return i+DESK_INPUT_FILTER_BASE;
    }
    return 0xffffffffu;
}
/* The two banks are disjoint objects. Validate the handle first, then
 * subtract the input bank's byte base before computing its entry pointer. */
static inline volatile native_gui_hook *desk_hook_at(
    volatile NativeGuiFilterBank *bank,unsigned offset)
{
    return (volatile native_gui_hook *)((volatile unsigned char *)bank+offset);
}
FN(native_gui_desk_UnregisterFilter)
u32 native_gui_desk_UnregisterFilter(unsigned index)
{
    if(index>=DESK_INPUT_FILTER_BASE+DESK_FILTER_COUNT)return 0xffffffffu;
    unsigned offset=index*sizeof(native_gui_hook);
    if(index>=DESK_INPUT_FILTER_BASE){
        offset-=sizeof(NativeGuiFilterBank);
        volatile native_gui_hook *entry=desk_hook_at(&native_gui_desk_input_filters,offset);
        if(!entry->owner)return 0xffffffffu;
        entry->owner=0;
        entry->callback=0;
        native_gui_desk_input_selected=(u8)native_gui_desk_FindInputFilter();
        return 0;
    }
    volatile native_gui_hook *entry=desk_hook_at(&native_gui_desk_filters,offset);
    if(!entry->owner)return 0xffffffffu;
    entry->owner=0;
    entry->callback=0;
    return 0;
}
FN(native_gui_desk_NotifyFilters)
void native_gui_desk_NotifyFilters(u32 unused,u32 message,u32 wp,u32 lp)
{
    (void)unused;
    for(unsigned i=0;i<DESK_FILTER_COUNT;++i){u32 owner=native_gui_desk_filters[i].owner;
        if(owner){
            native_proc4 callback=native_gui_desk_filters[i].callback;
            callback(owner,message,wp,lp);
        }
    }
}
FN(native_gui_desk_InputFilter)
unsigned native_gui_desk_InputFilter(u32 unused,u32 message,u32 wp,u32 lp)
{
    (void)unused;unsigned index=native_gui_desk_input_selected;if(index==DESK_NO_INPUT_FILTER)return 1;
    native_proc4 callback=native_gui_desk_input_filters[index].callback;
    return callback(native_gui_desk_input_filters[index].owner,message,wp,lp)==1;
}
FN(native_gui_desk_WindowAt)
u32 native_gui_desk_WindowAt(int x,int y)
{
    for(volatile ZNode *n=native_gui_z_topmost.root;n;n=n->link){u32 window=n->window;Rect rect;
        native_gui_internal_OuterRectToScreen(window,&rect);if(native_gui_PtInRect(&rect,x,y)&&DRAWABLE(window))return window;}
    for(volatile ZNode *n=native_gui_z_normal.root;n;n=n->link){u32 window=n->window;Rect rect;
        native_gui_internal_OuterRectToScreen(window,&rect);if(native_gui_PtInRect(&rect,x,y)&&DRAWABLE(window))return window;}
    return 0;
}
FN(native_gui_desk_CheckQuit)
u32 native_gui_desk_CheckQuit(u32 key)
{ if(key==14){native_gui_TerminateGUI();native_runtime_ExitProcess(-1);}return 0; }
FN(native_gui_desk_Keyboard)
u32 native_gui_desk_Keyboard(unsigned message,u32 wp,u32 lp)
{
    if(message==0x10 && (lp&12) && (lp&0x30))return native_gui_desk_CheckQuit(wp);
    u32 window=native_gui_desk_pinned;
    if(window){native_gui_desk_NotifyFilters(window,message,wp,lp);native_gui_PostMessage(native_gui_desk_pinned,message,wp,lp);return 0;}
    window=native_gui_desk_active;
    if(window){native_gui_desk_NotifyFilters(window,message,wp,lp);native_gui_PostMessage(native_gui_desk_active,message,wp,lp);return 0;}
    native_gui_desk_NotifyFilters(0,message,wp,lp);native_gui_SendMessage(0,message+0xda,wp,lp);return 0;
}
FN(native_gui_desk_PostBroadcast)
u32 native_gui_desk_PostBroadcast(u32 message)
{
    unsigned count=0;
    for(volatile ZNode *n=native_gui_z_topmost.root;n;n=n->link){u32 window=n->window;
        if(KIND(window)!=DESKTOP_CONTROL_KIND){
            native_gui_PostMessage(window,BROADCAST_WORD(message,message),
                                   BROADCAST_WORD(message,wp),BROADCAST_WORD(message,lp));
            ++count;
        }
    }
    for(volatile ZNode *n=native_gui_z_normal.root;n;n=n->link){u32 window=n->window;
        if(KIND(window)!=DESKTOP_CONTROL_KIND){
            native_gui_PostMessage(window,BROADCAST_WORD(message,message),
                                   BROADCAST_WORD(message,wp),BROADCAST_WORD(message,lp));
            ++count;
        }
    }
    return count;
}

/* Fixed uninitialized storage. Only existing GUI routines write it. */
__attribute__((used,aligned(4),section(".bss.native_gui_desk_filters")))
volatile NativeGuiFilterBank native_gui_desk_filters;
_Static_assert(sizeof(native_gui_desk_filters)==40,"native_gui_desk_filters RAM extent");
__attribute__((used,aligned(4),section(".bss.native_gui_desk_input_filters")))
volatile NativeGuiFilterBank native_gui_desk_input_filters;
_Static_assert(sizeof(native_gui_desk_input_filters)==40,"native_gui_desk_input_filters RAM extent");

__attribute__((used,aligned(1),section(".bss.native_gui_desk_input_selected")))
__typeof__(native_gui_desk_input_selected) native_gui_desk_input_selected;
_Static_assert(sizeof(native_gui_desk_input_selected)==1,"native_gui_desk_input_selected RAM extent");
