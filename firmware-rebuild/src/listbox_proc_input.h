/* SPDX-License-Identifier: Apache-2.0 - ListBox input policies. */
#ifndef LISTBOX_PROC_INPUT_H
#define LISTBOX_PROC_INPUT_H
#include "listbox_proc_properties.h"
static void lb_toggle_check(volatile lb_item *item)
{
    unsigned flags=item->flags;
    if((flags&0xf0u)==0x10u)item->flags=flags&0xffffff0fu;
    else item->flags=(item->flags&0xffffff0fu)|0x10u;
}
static void lb_repaint_selection(unsigned window,unsigned style,volatile lb_state *state,
                                 int index,lb_rect *rectangle,unsigned erase)
{
    native_gui_listbox_item_rect(state,index,index,rectangle,style);
    native_gui_InvalidateRect(window,rectangle,erase);
}
static void lb_mouse(unsigned window,unsigned lp,unsigned style,volatile lb_control *control)
{
    volatile lb_state *state=control->state;
    if(!state->count)return;
    int x=(short)lp,y=(short)(lp>>16),row,column=0;
    int stride=lb_plus(state->item_height,state->item_spacing);
    for(row=0;row<state->rows;++row){
        int first=lb_plus(lb_times(row,stride),state->item_spacing);
        if(y>=first && y<=lb_plus(lb_times(row,stride),stride))break;
    }
    if(row>=state->rows)return;
    int index=lb_times(row,state->columns);
    if(style&0x200u){
        int step=lb_plus(state->column_width,state->column_spacing);
        for(column=0;column<state->columns;++column){
            int first=lb_plus(lb_times(column,step),state->column_spacing);
            if(x>=first && x<=lb_plus(lb_times(column,step),step))break;
        }
        if(column>=state->columns)return;
        index=lb_plus(index,column);
    }
    index=lb_plus(index,state->top);if(index>=state->count)return;
    int old=native_gui_listbox_select(style,state,index),checked=0;
    if((style&0x1000u) && (unsigned)(x-1)<=9){
        checked=1;lb_notice(window,control,6);
        if(style&0x4000u){
            lb_toggle_check(native_gui_listbox_item_at(state,index));
            native_gui_listbox_invalidate_item(window,state,index,1);
        }
    }
    lb_rect rectangle;native_gui_GetClientRect(window,(unsigned*)&rectangle);
    if(old>=0 && old>=state->top && old<=lb_plus(state->top,state->visible)){
        lb_repaint_selection(window,style,state,old,&rectangle,(style&0x200u)?0:1);
    }
    lb_repaint_selection(window,style,state,index,&rectangle,(style&0x200u)?0:1);
    state->current=index;native_gui_listbox_update_scrollbar(window,state,1);
    listbox_backend_WaitPainted((int)window);
    if(style&1u){if(!checked)lb_notice(window,control,7);if(old!=index)lb_notice(window,control,1);}
}
static int lb_key(unsigned window,unsigned key,unsigned style,volatile lb_control *control,lb_rect client)
{
    volatile lb_state *state=control->state;
    int top=state->top,index=state->current,old=0;
    if(!state->count)return LB_DEFAULT;
    switch(key){
    case 0x1c:{
        int checked=0;
        if(style&0x1000u){checked=1;lb_notice(window,control,6);
            if(style&0x4000u)lb_toggle_check(native_gui_listbox_item_at(state,state->current));}
        if((style&1u) && !checked)lb_notice(window,control,7);break;
    }
    case 1:
        if(style&0x20000000u){native_gui_DestroyControl(window);return LB_DIRECT;}break;
    case 0x6b:
        index=lb_minus(state->count,1);top=state->count>state->visible?lb_minus(state->count,state->visible):0;break;
    case 0x69:
        if(style&0x20000u){
            if(!index)return LB_DIRECT;index=lb_minus(index,1);
            if(state->columns==1)return LB_DIRECT;
            if(index<state->top)top=lb_minus(top,state->columns);
        }else{
            if(state->horizontal_skip){state->horizontal_skip=lb_minus(state->horizontal_skip,1);lb_refresh_scroll(window,state);}
            else lb_notice(window,control,8);
            return LB_DIRECT;
        }break;
    case 0x6a:
        index=lb_plus(index,1);
        if(style&0x20000u){
            if(index==state->count || state->columns==1)return LB_DIRECT;
            if(index>lb_minus(lb_plus(state->top,state->visible),1))top=lb_plus(top,state->columns);
        }else{
            int padding=(style&0x1000u)?15:0;
            if(style&0x2000u)padding=lb_plus(padding,lb_plus(2,state->item_height));
            native_gui_listbox_max_visible_text(state);
            int width;
            if(state->font){int h=*(volatile int*)(state->font+56);width=h/2;}
            else width=listbox_backend_default_font_width();
            unsigned char character_width=(unsigned char)width;
            int remaining=lb_minus(state->max_visible_text_length,state->horizontal_skip);
            int space=lb_minus(lb_minus(client.right,client.left),lb_minus(padding,1));
            int fits=lb_divide(space,character_width);
            if(remaining<=fits)return LB_DIRECT;
            state->horizontal_skip=lb_plus(state->horizontal_skip,1);lb_refresh_scroll(window,state);return LB_DIRECT;
        }break;
    case 0x6c:{
        int row=lb_divide(index,state->columns);
        if(row==lb_divide(lb_minus(state->count,1),state->columns))return LB_DIRECT;
        if(index<lb_minus(state->count,state->columns))index=lb_plus(index,state->columns);
        else{if(index>=lb_minus(state->count,1))return LB_DIRECT;index=lb_minus(state->count,1);}
        int nextrow=lb_divide(index,state->columns),toprow=lb_divide(state->top,state->columns);
        if(nextrow>lb_minus(lb_plus(toprow,state->rows),1))top=lb_plus(top,state->columns);
        break;
    }
    case 0x67:
        if(!lb_divide(index,state->columns)||index<state->columns)return LB_DIRECT;
        index=lb_minus(index,state->columns);if(index<state->top)top=lb_minus(top,state->columns);break;
    case 0x6d:
        index=lb_plus(top,state->visible);if(index>=state->count)index=lb_minus(state->count,1);top=index;break;
    case 0x68:
        index=top<state->visible?0:lb_minus(top,state->visible);top=index;break;
    case 0x66:index=0;top=0;break;
    default:return LB_DIRECT;
    }
    lb_rect rectangle;native_gui_GetClientRect(window,(unsigned*)&rectangle);
    if(state->current==index)return LB_DEFAULT;
    if(state->top!=top){
        if(!(style&8u)){old=native_gui_listbox_select(style,state,index);if((style&1u)&&old!=index)lb_notice(window,control,1);}
        state->top=top;state->current=index;lb_redraw(window);
    }else{
        if(style&8u){native_gui_listbox_update_scrollbar(window,state,1);return LB_DEFAULT;}
        old=native_gui_listbox_select(style,state,index);if((style&1u)&&old!=index)lb_notice(window,control,1);
        if(old>=0 && old>=state->top && old<=lb_plus(state->top,state->visible)){
            native_gui_listbox_item_rect(state,old,old,&rectangle,style);
            if(index<top)state->current=index;
            native_gui_InvalidateRect(window,&rectangle,1);
        }
        if(index<top){state->current=index;return LB_DEFAULT;}
        state->current=index;lb_repaint_selection(window,style,state,index,&rectangle,1);
    }
    native_gui_listbox_update_scrollbar(window,state,1);return LB_DEFAULT;
}
static void lb_character(unsigned window,unsigned character,unsigned style,volatile lb_control *control)
{
    if((style&0x10000u)||((character>>8)&255u))return;
    volatile lb_state *state=control->state;
    unsigned char text[2]={(unsigned char)character,0};
    if((signed char)character==0x20){
        if(style&8u){
            lb_rect rectangle;native_gui_GetClientRect(window,(unsigned*)&rectangle);
            native_gui_listbox_select(style,state,state->current);
            lb_repaint_selection(window,style,state,state->current,&rectangle,1);
        }else if(style&0x1000u){
            lb_notice(window,control,6);
            if(style&0x4000u){lb_toggle_check(native_gui_listbox_item_at(state,state->current));
                native_gui_listbox_invalidate_item(window,state,state->current,1);}
        }
        return;
    }
    int found=native_gui_listbox_find(state,lb_plus(state->current,1),text,0);
    if(found<0){found=native_gui_listbox_find(state,0,text,0);if(found<0)return;}
    int top=found;
    if(lb_minus(state->count,found)<state->visible){top=lb_minus(state->count,state->visible);if(top<0)top=0;}
    if(!(style&8u))native_gui_listbox_select(style,state,found);
    state->top=top;state->current=found;lb_redraw(window);
    native_gui_listbox_update_scrollbar(window,state,1);
}
#endif
