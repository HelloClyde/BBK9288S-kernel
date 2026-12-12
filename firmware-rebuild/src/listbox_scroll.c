/* SPDX-License-Identifier: Apache-2.0 - scrollbar and owner notification policy. */
#include "native_listbox.h"
LB_FN(native_gui_listbox_update_scrollbar)
void native_gui_listbox_update_scrollbar(unsigned window,volatile lb_state *state,unsigned redraw)
{
    if(state->visible>=state->count){
        listbox_backend_SetScrollPos((int)window,2,0);
        listbox_backend_EnableScrollBar((int)window,2,0);
        listbox_backend_ShowScrollBar((int)window,2,0);
    }else{
        /* Native SetScrollInfo consumes mask/range/page/position. cbSize and
         * track_position are unused with mask7, and never read by the factory
         * consumer on this path; use initialized storage in maintainable C. */
        lb_scroll_info info;native_runtime_memset((unsigned)&info,0,sizeof(info));info.fMask=7;info.nMax=state->count;
        int page=state->count,visible=state->visible;if(page>visible)page=visible;
        info.nPage=(unsigned)page;info.nPos=state->top;
        listbox_backend_ShowScrollBar((int)window,2,1);
        listbox_backend_EnableScrollBar((int)window,2,1);
        listbox_backend_SetScrollInfo((int)window,2,&info,redraw);
    }
}
static void selection_notice(unsigned window,volatile lb_control *control)
{
    unsigned owner=native_gui_GetParent(window);
    unsigned wp=control->identifier|0x10000u;
    native_gui_SendNotifyMessage(owner,0x120,wp,window);
}
LB_FN(native_gui_listbox_change_focus)
void native_gui_listbox_change_focus(unsigned window,int current,int top)
{
    volatile lb_control *control=(volatile lb_control*)native_gui_internal_ControlByKind(window);
    unsigned style=control->style;volatile lb_state *state=control->state;
    if(state->current==current)return;
    if(state->top!=top){
        if(!(style&8)){
            int previous=native_gui_listbox_select(style,state,current);
            if((style&1) && previous!=current)selection_notice(window,control);
        }
        state->top=top;
    }else{
        if(style&8)return;
        int previous=native_gui_listbox_select(style,state,current);
        if((style&1) && previous!=current)selection_notice(window,control);
        if(previous>=0 && previous>=state->top && previous<=(int)((unsigned)state->top+(unsigned)state->visible) && current<top)
            state->current=current;
    }
    state->current=current;
}
