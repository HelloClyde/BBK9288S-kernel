/* SPDX-License-Identifier: Apache-2.0 - scrollbar and owner notification policy. */
#include "native_listbox.h"
enum {
    LB_SB_VERT=2,
    LB_SIF_RANGE=1, LB_SIF_PAGE=2, LB_SIF_POS=4
};
LB_FN(native_gui_listbox_update_scrollbar)
void native_gui_listbox_update_scrollbar(unsigned window,volatile lb_state *state,unsigned redraw)
{
    if(state->visible>=state->count){
        native_gui_SetScrollPos((int)window,LB_SB_VERT,0);
        native_gui_EnableScrollBar((int)window,LB_SB_VERT,0);
        native_gui_ShowScrollBar((int)window,LB_SB_VERT,0);
    }else{
        /* The stock path sets range, page and position, leaving
         * cbSize and nTrackPos outside the consumed fields. */
        T_GUI_ScrollInfo info;
        native_runtime_memset((unsigned)&info,0,sizeof(info));
        info.fMask=LB_SIF_RANGE|LB_SIF_PAGE|LB_SIF_POS;
        info.nMax=state->count;
        int page=state->count,visible=state->visible;if(page>visible)page=visible;
        info.nPage=(unsigned)page;info.nPos=state->top;
        native_gui_ShowScrollBar((int)window,LB_SB_VERT,1);
        native_gui_EnableScrollBar((int)window,LB_SB_VERT,1);
        native_gui_SetScrollInfo((int)window,LB_SB_VERT,&info,redraw);
    }
}
static void selection_notice(unsigned window,volatile lb_control *control)
{
    unsigned owner=native_gui_GetParent(window);
    unsigned wp=control->identifier|((unsigned)BBK_SIG_LB_SELCHANGE<<16);
    native_gui_SendNotifyMessage(owner,BBK_MSG_COMMAND,wp,window);
}
LB_FN(native_gui_listbox_change_focus)
void native_gui_listbox_change_focus(unsigned window,int current,int top)
{
    volatile lb_control *control=(volatile lb_control*)native_gui_internal_ControlByKind(window);
    unsigned style=control->style;volatile lb_state *state=control->state;
    if(state->current==current)return;
    if(state->top!=top){
        if(!(style&BBK_STY_LB_MULTIPLESEL)){
            int previous=native_gui_listbox_select(style,state,current);
            if((style&BBK_STY_LB_NOTIFY) && previous!=current)selection_notice(window,control);
        }
        state->top=top;
    }else{
        if(style&BBK_STY_LB_MULTIPLESEL)return;
        int previous=native_gui_listbox_select(style,state,current);
        if((style&BBK_STY_LB_NOTIFY) && previous!=current)selection_notice(window,control);
        if(previous>=0 && previous>=state->top && previous<=(int)((unsigned)state->top+(unsigned)state->visible) && current<top)
            state->current=current;
    }
    state->current=current;
}
