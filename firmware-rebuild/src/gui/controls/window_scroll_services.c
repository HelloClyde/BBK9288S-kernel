/* SPDX-License-Identifier: Apache-2.0 - original scrollbar state and repaint policy. */
#include "native_window_fields.h"
#include "native_scroll_services.h"
#include "native_gui_messagebox.h"
#include "native_gui_caret.h"
#include "native_desktop_requests.h"
#include "native_recovered_calls.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
typedef struct scroll_window_prefix {
    unsigned type;
    native_gui_rectangle outer,client;
    unsigned style;
} scroll_window_prefix;
_Static_assert(offsetof(scroll_window_prefix,style)==36,"window style field");
unsigned native_gui_geometry_HScrollRect(unsigned,unsigned);
unsigned native_gui_geometry_VScrollRect(unsigned,unsigned);
void native_gui_geometry_UpdateThumb(unsigned,unsigned,unsigned);
void native_gui_InflateRect(volatile native_gui_rectangle*,int,int);
unsigned native_gui_update_client_state(unsigned);
int native_gui_InvalidateRect(unsigned,const volatile native_gui_rectangle*,unsigned);
enum { BBK_MWM_CYVSCROLL=26, BBK_MWM_CXHSCROLL=27 };
static int add(int a,int b){return (int)((unsigned)a+(unsigned)b);}
static int sub(int a,int b){return (int)((unsigned)a-(unsigned)b);}
static volatile scroll_window_prefix *window_at(int window)
{return (volatile scroll_window_prefix*)(unsigned)window;}

FN(native_gui_scroll_select)
volatile native_scrollbar_state *native_gui_scroll_select(int window,int bar)
{
    if(bar==1){
        if(window_at(window)->style&0x40000u)return (volatile native_scrollbar_state*)GUI_WINDOW_ADDR(window,horizontal);
    }else if(bar==2){
        if(window_at(window)->style&0x80000u)return (volatile native_scrollbar_state*)GUI_WINDOW_ADDR(window,vertical);
    }
    return 0;
}
static void scroll_rect(int window,int bar,native_gui_rectangle *rect)
{
    if(bar==2)native_gui_geometry_VScrollRect((unsigned)window,(unsigned)rect);
    else native_gui_geometry_HScrollRect((unsigned)window,(unsigned)rect);
}
static void relative_rect(int window,native_gui_rectangle *rect,unsigned client)
{
    volatile scroll_window_prefix *w=window_at(window);
    int left=client?w->client.left:w->outer.left;
    int top=client?w->client.top:w->outer.top;
    rect->left=sub(rect->left,left);rect->top=sub(rect->top,top);
    rect->right=sub(rect->right,left);rect->bottom=sub(rect->bottom,top);
}
static void repaint_scroll(int window,int bar,unsigned thumb)
{
    native_gui_rectangle rect;scroll_rect(window,bar,&rect);relative_rect(window,&rect,0);
    if(thumb){
        native_gui_geometry_UpdateThumb((unsigned)window,bar==1?1u:0u,(unsigned)&rect);
        if(bar==2){rect.top=add(rect.top,native_gui_messagebox_GetMainWinMetrics(BBK_MWM_CYVSCROLL));rect.bottom=sub(rect.bottom,native_gui_messagebox_GetMainWinMetrics(BBK_MWM_CYVSCROLL));}
        else{rect.left=add(rect.left,native_gui_messagebox_GetMainWinMetrics(BBK_MWM_CXHSCROLL));rect.right=sub(rect.right,native_gui_messagebox_GetMainWinMetrics(BBK_MWM_CXHSCROLL));}
    }
    native_gui_SendMessage((unsigned)window,0xb2,0,(unsigned)&rect);
}
FN(native_gui_ScrollWindow)
void native_gui_ScrollWindow(int window,int dx,int dy)
{
    struct NativeScrollDelta offset={dx,dy};native_gui_HideCaret(window);
    native_gui_SendMessage(0,DESK_SCROLL_CLIENT,(unsigned)window,(unsigned)&offset);
    native_gui_ShowCaret(window);
}
FN(native_gui_EnableScrollBar)
unsigned native_gui_EnableScrollBar(int window,int bar,unsigned enabled)
{
    volatile native_scrollbar_state *state=native_gui_scroll_select(window,bar);
    if(!state)return 0;
    unsigned currently_enabled=(state->flags^1u)&1u;
    if(enabled){if(currently_enabled)return 0;state->flags&=(unsigned char)~1u;}
    else{if(!currently_enabled)return 0;state->flags|=1u;}
    repaint_scroll(window,bar,0);return 1;
}
FN(native_gui_GetScrollPos)
unsigned native_gui_GetScrollPos(int window,int bar,int *position)
{
    volatile native_scrollbar_state *state=native_gui_scroll_select(window,bar);
    if(!state)return 0;*(volatile int*)position=state->position;return 1;
}
FN(native_gui_GetScrollRange)
unsigned native_gui_GetScrollRange(int window,int bar,int *minimum,int *maximum)
{
    volatile native_scrollbar_state *state=native_gui_scroll_select(window,bar);
    if(!state)return 0;*(volatile int*)minimum=state->minimum;*(volatile int*)maximum=state->maximum;return 1;
}
FN(native_gui_SetScrollPos)
unsigned native_gui_SetScrollPos(int window,int bar,int position)
{
    volatile native_scrollbar_state *state=native_gui_scroll_select(window,bar);
    if(!state)return 0;
    if(position<state->minimum)state->position=state->minimum;else state->position=position;
    int maximum=state->maximum,page=state->page;
    if(sub(page,1)>0)maximum=sub(add(maximum,1),page);
    if(state->position>maximum)state->position=maximum;
    repaint_scroll(window,bar,1);return 1;
}
FN(native_gui_SetScrollRange)
unsigned native_gui_SetScrollRange(int window,int bar,int minimum,int maximum)
{
    volatile native_scrollbar_state *state=native_gui_scroll_select(window,bar);
    if(!state)return 0;
    if(minimum<maximum){state->minimum=minimum;state->maximum=maximum;}
    else{state->minimum=maximum;state->maximum=minimum;}
    if(state->position<state->minimum)state->position=state->minimum;
    if(state->page<=0)state->page=0;
    else{
        int capacity=add(sub(state->maximum,state->minimum),1);
        if(state->page>capacity)state->page=capacity;
    }
    int end=state->maximum,page=state->page;
    if(sub(page,1)>0)end=sub(add(end,1),page);
    if(state->position>end)state->position=end;
    repaint_scroll(window,bar,1);return 1;
}
FN(native_gui_SetScrollInfo)
unsigned native_gui_SetScrollInfo(int window,int bar,const T_GUI_ScrollInfo *source,unsigned redraw)
{
    volatile native_scrollbar_state *state=native_gui_scroll_select(window,bar);
    if(!state)return 0;
    const volatile T_GUI_ScrollInfo *info=source;
    if(info->fMask&1u){
        int minimum=info->nMin,maximum=info->nMax;
        if(minimum<maximum){state->minimum=minimum;state->maximum=info->nMax;}
        else{state->minimum=maximum;state->maximum=info->nMin;}
    }
    if(info->fMask&4u)state->position=info->nPos;
    if(info->fMask&2u)state->page=(int)info->nPage;
    if(state->position<state->minimum)state->position=state->minimum;
    if(state->page<=0)state->page=0;
    else{
        /* Factory SetScrollInfo uses max-min, unlike SetScrollRange's +1. */
        int capacity=sub(state->maximum,state->minimum);
        if(state->page>capacity)state->page=capacity;
    }
    int end=state->maximum,page=state->page;
    if(sub(page,1)>0)end=sub(add(end,1),page);
    if(state->position>end)state->position=end;
    if(redraw)repaint_scroll(window,bar,1);
    return 1;
}
FN(native_gui_GetScrollInfo)
unsigned native_gui_GetScrollInfo(int window,int bar,T_GUI_ScrollInfo *destination)
{
    volatile native_scrollbar_state *state=native_gui_scroll_select(window,bar);
    if(!state)return 0;
    volatile T_GUI_ScrollInfo *info=destination;
    if(info->fMask&1u){info->nMin=state->minimum;info->nMax=state->maximum;}
    if(info->fMask&4u)info->nPos=state->position;
    if(info->fMask&2u)info->nPage=(unsigned)state->page;
    return 1;
}
FN(native_gui_ShowScrollBar)
unsigned native_gui_ShowScrollBar(int window,int bar,unsigned shown)
{
    volatile native_scrollbar_state *state=native_gui_scroll_select(window,bar);
    if(!state)return 0;
    unsigned currently_shown=((state->flags>>1)^1u)&1u;
    if(shown){if(currently_shown)return 0;state->flags&=(unsigned char)~2u;}
    else{if(!currently_shown)return 0;state->flags|=2u;}
    native_gui_SendMessage((unsigned)window,0x22,0,0);
    native_gui_rectangle rect;scroll_rect(window,bar,&rect);native_gui_InflateRect(&rect,1,1);
    native_gui_update_client_state((unsigned)window);
    if(shown)native_gui_SendMessage((unsigned)window,0xb2,0,0);
    else{
        relative_rect(window,&rect,1);native_gui_SendMessage((unsigned)window,0xb2,0,0);
        native_gui_InvalidateRect((unsigned)window,&rect,1);
    }
    return 1;
}
