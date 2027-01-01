/* SPDX-License-Identifier: Apache-2.0 - structured WndProc item policies. */
#ifndef LISTBOX_PROC_ITEMS_H
#define LISTBOX_PROC_ITEMS_H
#include "native_listbox.h"
#include "native_gui_selection_messages.h"
#include "native_control_notify.h"
_Static_assert(offsetof(struct NativeWindowFields,vertical.flags)==152 &&
               offsetof(struct NativeWindowFields,id)==offsetof(lb_control,identifier),
               "listbox vertical flags and notification id");
#include "basic_controls_abi.h"
static int lb_plus(int a,int b){return (int)((unsigned)a+(unsigned)b);}
static int lb_minus(int a,int b){return (int)((unsigned)a-(unsigned)b);}
static int lb_times(int a,int b){return (int)((unsigned)a*(unsigned)b);}
static int lb_divide(int a,int b){return (int)native_runtime_map_divide((unsigned)a,(unsigned)b);}
static int lb_remainder(int a,int b){return (int)native_runtime_signed_remainder((unsigned)a,(unsigned)b);}
static void lb_notice(unsigned window,volatile lb_control *control,int code)
{
    unsigned parent=native_gui_GetParent(window);
    native_gui_SendNotifyMessage(parent,GUI_NOTIFY_COMMAND,gui_notify_parameter((unsigned)control,(unsigned)code),window);
}
static void lb_redraw(unsigned window){native_gui_InvalidateRect(window,0,1);}
static void lb_refresh_scroll(unsigned window,volatile lb_state *state)
{native_gui_listbox_update_scrollbar(window,state,1);lb_redraw(window);}
static int lb_add_item(unsigned window,unsigned message,unsigned wp,unsigned lp,
                       unsigned style,volatile lb_control *control,lb_rect client)
{
    volatile lb_item_info *info=0;unsigned text;
    if(style&(BBK_STY_LB_CHECKBOX|BBK_STY_LB_USEICON)){if(!lp)return -1;info=(volatile lb_item_info*)lp;text=(unsigned)info->string;}
    else{text=lp;if(!text || !*(volatile unsigned char*)text)return -1;}
    volatile lb_state *state=control->state;
    volatile lb_item *item=native_gui_listbox_item_allocate(state);
    /* Factory calls memset(item,0,4) before testing malloc failure. This
     * explicit safe OOM candidate sends its intended error notification and
     * returns-2; original NULL-write prefix is recorded separately. */
    if(!item){lb_notice(window,control,BBK_SIG_LB_ERRSPACE);return -2;}
    native_runtime_memset((unsigned)item,0,4);
    int length=(int)native_runtime_strlen(text);
    item->text=(unsigned char*)native_gui_caption_alloc(length);
    if(!item->text){native_gui_listbox_item_release(state,item);return -2;}
    if(length>0)native_runtime_strcpy((unsigned)item->text,text);
    item->flags=0;
    if(info){
        int check=info->check_mark;
        if(check==BBK_FLAG_CM_CHECKED)item->flags|=NATIVE_LIST_CHECKED;else if(check==BBK_FLAG_CM_PARTCHECKED)item->flags|=NATIVE_LIST_PARTIAL;
        item->data.image=0;if(style&BBK_STY_LB_USEICON)item->data.image=(unsigned char *)info->icon;
    } /* Simple text mode retains the allocated node's existing data word. */
    item->additional_data=0;
    int position=native_gui_listbox_item_insert(style,state,item,message==BBK_MSG_LB_ADDSTRING?-1:(int)wp);
    if(message!=BBK_MSG_LB_ADDSTRING)lb_redraw(window);
    if(position<=state->current && state->count>1)state->current=lb_plus(state->current,1);
    if(style&BBK_STY_LB_MANUALPAINT)return position;
    native_gui_listbox_metrics(state,style,client);
    native_gui_listbox_update_scrollbar(window,state,1);
    /* The guard tests the embedded bar's address, not the window.
     * Unsigned address addition preserves the wrapped zero sentinel. */
    if(GUI_WINDOW_ADDR(window,vertical) &&
       !*(volatile signed char*)GUI_WINDOW_ADDR(window,vertical.flags))lb_redraw(window);
    return position;
}
static int lb_delete_item(unsigned window,int position,unsigned style,volatile lb_state *state)
{
    volatile lb_item *item=native_gui_listbox_item_remove(state,&position);
    int old_current=state->current;
    if(position<=old_current && old_current!=0){
        state->current=lb_minus(old_current,1);
        if(position==old_current){
            volatile lb_item *previous=native_gui_listbox_item_at(state,lb_minus(old_current,1));
            previous->flags|=NATIVE_LIST_SELECTED;lb_redraw(window);
        }
    }
    if(!item)return -1;
    native_gui_caption_free((unsigned)item->text);native_gui_listbox_item_release(state,item);
    state->count=lb_minus(state->count,1);
    if(state->top && state->count<=state->visible){
        state->top=0;if(!(style&BBK_STY_LB_MANUALPAINT))lb_redraw(window);
    }else{
        if(!(style&BBK_STY_LB_MANUALPAINT))native_gui_listbox_invalidate_from(window,state,position,style);
        if(position<=state->top){state->top=lb_minus(state->top,1);if(state->top<0)state->top=0;}
    }
    if(state->current>=state->count){state->current=lb_minus(state->count,1);if(state->current<0)state->current=0;}
    if(state->current<state->top)state->current=state->top;
    int bottom=lb_minus(lb_plus(state->top,state->visible),1);
    if(state->current>bottom)state->current=bottom;
    if(!(style&BBK_STY_LB_MANUALPAINT))native_gui_listbox_update_scrollbar(window,state,1);
    return 0;
}
static int lb_set_current(unsigned window,int requested,unsigned style,volatile lb_state *state)
{
    if(requested<0 || requested>=state->count)return -1;
    int old=state->current,top=state->top;
    if(requested<top || requested>=lb_plus(top,state->visible)){
        int count=state->count;
        int missing=lb_minus(state->columns,lb_remainder(count,state->columns));
        int fit=lb_minus(state->visible,missing);
        top=lb_minus(count,fit);
        if(lb_plus(requested,fit)<=count)top=lb_times(lb_divide(requested,state->columns),state->columns);
    }
    if(!(style&BBK_STY_LB_MULTIPLESEL))native_gui_listbox_select(style,state,requested);
    state->top=top;state->current=requested;lb_refresh_scroll(window,state);return old;
}
static int lb_set_top(unsigned window,int requested,volatile lb_state *state)
{
    if(requested<0)requested=0;
    else{int last=lb_minus(state->count,state->visible);if(requested>last)requested=last;if(requested<0)requested=0;}
    if(state->top==requested)return 0;
    state->top=requested;if(state->current<requested)state->current=requested;
    int bottom=lb_minus(lb_plus(state->top,state->visible),1);
    if(state->current>bottom)state->current=bottom;
    lb_refresh_scroll(window,state);return 0;
}
static int lb_last_page(volatile lb_state *state)
{
    int page=lb_minus(lb_divide(state->count,state->columns),state->rows);
    if(lb_remainder(state->count,state->columns))page=lb_plus(page,1);
    return lb_times(page,state->columns);
}
/* Return1 for an early direct0 result,0 for DefaultControlProc continuation,
 * and2 after the original scroll/update/invalidate path (also direct0). */
static int lb_vertical_scroll(unsigned window,unsigned command,unsigned position,
                              volatile lb_state *state)
{
    int top=state->top,current=state->current,dy=0;
    switch(command){
    case 1:
        if(state->top<state->columns)break;
        top=lb_minus(top,state->columns);dy=lb_plus(state->item_height,state->item_spacing);
        {int bottom=lb_minus(lb_plus(top,state->visible),1);if(current>bottom)current=bottom;}break;
    case 2:
        if(lb_plus(state->top,state->visible)>=state->count)break;
        top=lb_plus(top,state->columns);dy=lb_minus(0,lb_plus(state->item_height,state->item_spacing));
        if(current<top)current=top;break;
    case 5:{
        int visible=state->visible;top=top<visible?0:lb_minus(top,visible);
        current=lb_minus(lb_plus(top,visible),1);
        /* Page-up uses this exact native quotient order. */
        dy=lb_times(lb_minus(lb_divide(top,state->columns),lb_divide(state->top,state->columns)),lb_plus(state->item_height,state->item_spacing));break;
    }
    case 6:
        top=lb_plus(top,state->visible);
        if(lb_plus(state->top,lb_times(state->visible,2))>state->count)top=lb_last_page(state);
        if(top<0)return 1;
        current=top;
        dy=lb_times(lb_minus(lb_divide(state->top,state->columns),lb_divide(top,state->columns)),lb_plus(state->item_height,state->item_spacing));break;
    case 10:{
        top=lb_last_page(state);int requested=lb_times((int)position,state->columns);if(top>requested)top=requested;
        int translated=lb_minus(lb_plus(top,current),state->top),last=lb_minus(state->count,1);
        current=translated>last?last:translated;
        dy=lb_times(lb_minus(lb_divide(state->top,state->columns),lb_divide(top,state->columns)),lb_plus(state->item_height,state->item_spacing));break;
    }
    case 11:return 1;
    default:break;
    }
    if(!dy)return 0;
    state->top=top;native_gui_ScrollWindow((int)window,0,dy);
    native_gui_listbox_change_focus(window,current,top);
    lb_refresh_scroll(window,state);return 2;
}
#endif
