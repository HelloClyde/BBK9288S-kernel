/* SPDX-License-Identifier: Apache-2.0 - ListBox input policies. */
#ifndef LISTBOX_PROC_INPUT_H
#define LISTBOX_PROC_INPUT_H
#include "listbox_proc_properties.h"
#include "native_gui_font_cell.h"
static void lb_toggle_check(volatile lb_item *item)
{
    unsigned flags=item->flags;
    if((flags&NATIVE_LIST_CHECK_MASK)==NATIVE_LIST_CHECKED)item->flags=flags&~(unsigned)NATIVE_LIST_CHECK_MASK;
    else item->flags=(item->flags&~(unsigned)NATIVE_LIST_CHECK_MASK)|NATIVE_LIST_CHECKED;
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
    if(style&BBK_STY_LB_MULTICOLUMN){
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
    if((style&BBK_STY_LB_CHECKBOX) && (unsigned)(x-1)<=9){
        checked=1;lb_notice(window,control,BBK_SIG_LB_CLICKCHECKMARK);
        if(style&BBK_STY_LB_AUTOCHECK){
            lb_toggle_check(native_gui_listbox_item_at(state,index));
            native_gui_listbox_invalidate_item(window,state,index,1);
        }
    }
    lb_rect rectangle;native_gui_GetClientRect(window,(unsigned*)&rectangle);
    if(old>=0 && old>=state->top && old<=lb_plus(state->top,state->visible)){
        lb_repaint_selection(window,style,state,old,&rectangle,(style&BBK_STY_LB_MULTICOLUMN)?0:1);
    }
    lb_repaint_selection(window,style,state,index,&rectangle,(style&BBK_STY_LB_MULTICOLUMN)?0:1);
    state->current=index;native_gui_listbox_update_scrollbar(window,state,1);
    listbox_backend_WaitPainted((int)window);
    if(style&BBK_STY_LB_NOTIFY){if(!checked)lb_notice(window,control,BBK_SIG_LB_CLICKED);if(old!=index)lb_notice(window,control,BBK_SIG_LB_SELCHANGE);}
}
static int lb_key(unsigned window,unsigned key,unsigned style,volatile lb_control *control,lb_rect client)
{
    volatile lb_state *state=control->state;
    int top=state->top,index=state->current,old=0;
    if(!state->count)return LB_DEFAULT;
    switch(key){
    case BBK_SCANCODE_ENTER:{
        int checked=0;
        if(style&BBK_STY_LB_CHECKBOX){checked=1;lb_notice(window,control,BBK_SIG_LB_CLICKCHECKMARK);
            if(style&BBK_STY_LB_AUTOCHECK)lb_toggle_check(native_gui_listbox_item_at(state,state->current));}
        if((style&BBK_STY_LB_NOTIFY) && !checked)lb_notice(window,control,BBK_SIG_LB_CLICKED);break;
    }
    case 1:
        if(style&BBK_WS_CAPTION){native_gui_DestroyControl(window);return LB_DIRECT;}break;
    case BBK_SCANCODE_END:
        index=lb_minus(state->count,1);top=state->count>state->visible?lb_minus(state->count,state->visible):0;break;
    case BBK_SCANCODE_CURSORBLOCKLEFT:
        if(style&BBK_STY_LB_NOHSCROLL){
            if(!index)return LB_DIRECT;index=lb_minus(index,1);
            if(state->columns==1)return LB_DIRECT;
            if(index<state->top)top=lb_minus(top,state->columns);
        }else{
            if(state->horizontal_skip){state->horizontal_skip=lb_minus(state->horizontal_skip,1);lb_refresh_scroll(window,state);}
            else lb_notice(window,control,BBK_SIG_LB_MOVETOLEFT);
            return LB_DIRECT;
        }break;
    case BBK_SCANCODE_CURSORBLOCKRIGHT:
        index=lb_plus(index,1);
        if(style&BBK_STY_LB_NOHSCROLL){
            if(index==state->count || state->columns==1)return LB_DIRECT;
            if(index>lb_minus(lb_plus(state->top,state->visible),1))top=lb_plus(top,state->columns);
        }else{
            int padding=(style&BBK_STY_LB_CHECKBOX)?15:0;
            if(style&BBK_STY_LB_USEICON)padding=lb_plus(padding,lb_plus(2,state->item_height));
            native_gui_listbox_max_visible_text(state);
            int width;
            if(state->font){int h=((volatile struct T_GUI_LogFont *)state->font)->size;width=h/2;}
            else width=native_gui_GetSysCharWidth();
            unsigned char character_width=(unsigned char)width;
            int remaining=lb_minus(state->max_visible_text_length,state->horizontal_skip);
            int space=lb_minus(lb_minus(client.right,client.left),lb_minus(padding,1));
            int fits=lb_divide(space,character_width);
            if(remaining<=fits)return LB_DIRECT;
            state->horizontal_skip=lb_plus(state->horizontal_skip,1);lb_refresh_scroll(window,state);return LB_DIRECT;
        }break;
    case BBK_SCANCODE_CURSORBLOCKDOWN:{
        int row=lb_divide(index,state->columns);
        if(row==lb_divide(lb_minus(state->count,1),state->columns))return LB_DIRECT;
        if(index<lb_minus(state->count,state->columns))index=lb_plus(index,state->columns);
        else{if(index>=lb_minus(state->count,1))return LB_DIRECT;index=lb_minus(state->count,1);}
        int nextrow=lb_divide(index,state->columns),toprow=lb_divide(state->top,state->columns);
        if(nextrow>lb_minus(lb_plus(toprow,state->rows),1))top=lb_plus(top,state->columns);
        break;
    }
    case BBK_SCANCODE_CURSORBLOCKUP:
        if(!lb_divide(index,state->columns)||index<state->columns)return LB_DIRECT;
        index=lb_minus(index,state->columns);if(index<state->top)top=lb_minus(top,state->columns);break;
    case BBK_SCANCODE_PAGEDOWN:
        index=lb_plus(top,state->visible);if(index>=state->count)index=lb_minus(state->count,1);top=index;break;
    case BBK_SCANCODE_PAGEUP:
        index=top<state->visible?0:lb_minus(top,state->visible);top=index;break;
    case BBK_SCANCODE_HOME:index=0;top=0;break;
    default:return LB_DIRECT;
    }
    lb_rect rectangle;native_gui_GetClientRect(window,(unsigned*)&rectangle);
    if(state->current==index)return LB_DEFAULT;
    if(state->top!=top){
        if(!(style&BBK_STY_LB_MULTIPLESEL)){old=native_gui_listbox_select(style,state,index);if((style&BBK_STY_LB_NOTIFY)&&old!=index)lb_notice(window,control,BBK_SIG_LB_SELCHANGE);}
        state->top=top;state->current=index;lb_redraw(window);
    }else{
        if(style&BBK_STY_LB_MULTIPLESEL){native_gui_listbox_update_scrollbar(window,state,1);return LB_DEFAULT;}
        old=native_gui_listbox_select(style,state,index);if((style&BBK_STY_LB_NOTIFY)&&old!=index)lb_notice(window,control,BBK_SIG_LB_SELCHANGE);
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
    if((style&BBK_STY_LB_NOCHARFIND)||((character>>8)&255u))return;
    volatile lb_state *state=control->state;
    unsigned char text[2]={(unsigned char)character,0};
    if((signed char)character==0x20){
        if(style&BBK_STY_LB_MULTIPLESEL){
            lb_rect rectangle;native_gui_GetClientRect(window,(unsigned*)&rectangle);
            native_gui_listbox_select(style,state,state->current);
            lb_repaint_selection(window,style,state,state->current,&rectangle,1);
        }else if(style&BBK_STY_LB_CHECKBOX){
            lb_notice(window,control,BBK_SIG_LB_CLICKCHECKMARK);
            if(style&BBK_STY_LB_AUTOCHECK){lb_toggle_check(native_gui_listbox_item_at(state,state->current));
                native_gui_listbox_invalidate_item(window,state,state->current,1);}
        }
        return;
    }
    int found=native_gui_listbox_find(state,lb_plus(state->current,1),text,0);
    if(found<0){found=native_gui_listbox_find(state,0,text,0);if(found<0)return;}
    int top=found;
    if(lb_minus(state->count,found)<state->visible){top=lb_minus(state->count,state->visible);if(top<0)top=0;}
    if(!(style&BBK_STY_LB_MULTIPLESEL))native_gui_listbox_select(style,state,found);
    state->top=top;state->current=found;lb_redraw(window);
    native_gui_listbox_update_scrollbar(window,state,1);
}
#endif
