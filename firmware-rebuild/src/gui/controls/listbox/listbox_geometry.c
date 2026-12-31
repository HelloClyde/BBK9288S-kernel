/* SPDX-License-Identifier: Apache-2.0 - original ListBox metrics/invalidation. */
#include "native_listbox.h"
#include "native_gui_font_cell.h"
static int add(int a,int b){return (int)((unsigned)a+(unsigned)b);}
static int sub(int a,int b){return (int)((unsigned)a-(unsigned)b);}
static int mul(int a,int b){return (int)((unsigned)a*(unsigned)b);}
static int divide(int a,int b){return (int)native_runtime_map_divide((unsigned)a,(unsigned)b);}
LB_FN(native_gui_listbox_metrics)
void native_gui_listbox_metrics(volatile lb_state *state,unsigned style,lb_rect client)
{
    int height=state->font?((volatile struct T_GUI_LogFont *)state->font)->size:native_gui_GetSysCharHeight();
    state->item_height=height;
    if(style&BBK_STY_LB_MULTICOLUMN){
        state->column_width=64;
        volatile lb_item *item=state->items;
        while(item){state->column_width=64;state->item_height=add(height,2);item=item->next;}
        if(style&BBK_STY_LB_USEICON){if(state->column_width<32)state->column_width=32;height=add(height,34);}
        if(state->item_height<height)state->item_height=height;
        state->columns=2;
        int width=sub(sub(client.right,client.left),sub(mul(state->column_width,2),1));
        state->column_spacing=width;
        state->column_spacing=divide(width,3);
        state->item_spacing=6;
        if(state->item_height)state->rows=divide(add(sub(client.bottom,client.top),1),add(state->item_height,2));
    }else{
        state->item_spacing=0;
        if(style&BBK_STY_LB_USEICON){int minimum=height<16?16:height;if(state->item_height<minimum)state->item_height=minimum;}
        else if(state->item_height<height)state->item_height=height;
        state->columns=1;state->item_spacing=2;
        if(state->item_height)state->rows=divide(add(sub(client.bottom,client.top),2),add(state->item_height,2));
    }
    state->visible=mul(state->rows,state->columns);
}
LB_FN(native_gui_listbox_item_rect)
void native_gui_listbox_item_rect(volatile lb_state *state,int first,int last,volatile lb_rect *out,unsigned style)
{
    if(first<0)first=0;
    if(style&BBK_STY_LB_MULTICOLUMN){
        int column=(int)native_runtime_signed_remainder((unsigned)first,(unsigned)state->columns);
        int column_width=state->column_width,spacing=state->column_spacing;
        int left=add(mul(column,add(column_width,spacing)),spacing);out->left=left;
        int first_row=divide(first,state->columns);
        /* The move into R0 is the second CALL.d's delay slot: it captures
         * the FIRST quotient before divide(top,columns) returns into R4. */
        int top_row=divide(state->top,state->columns);
        int height=state->item_height,gap=state->item_spacing;
        int top=add(mul(sub(first_row,top_row),add(height,gap)),gap);
        out->top=top;out->right=add(left,column_width);out->bottom=add(top,height);
    }else{
        int top=state->top,height=state->item_height,gap=state->item_spacing;
        int stride=add(height,gap);out->top=add(mul(sub(first,top),stride),gap);
        if(last>=0)out->bottom=add(mul(add(sub(last,top),1),stride),gap);
    }
}
LB_FN(native_gui_listbox_invalidate_item)
void native_gui_listbox_invalidate_item(unsigned window,volatile lb_state *state,int index,unsigned erase)
{
    int top=state->top;
    if(index<top || index>add(top,state->visible))return;
    lb_rect rectangle;native_gui_GetClientRect(window,(unsigned*)&rectangle);
    int position=sub(index,state->top),height=state->item_height,gap=state->item_spacing;
    rectangle.top=mul(position,add(height,gap));rectangle.bottom=add(add(rectangle.top,height),gap);
    native_gui_InvalidateRect(window,&rectangle,erase);
}
LB_FN(native_gui_listbox_invalidate_from)
int native_gui_listbox_invalidate_from(unsigned window,volatile lb_state *state,int first,unsigned style)
{
    if(first>add(state->top,state->visible))return 0;
    if(first<=state->top){native_gui_InvalidateRect(window,0,1);return 1;}
    lb_rect rectangle;native_gui_GetClientRect(window,(unsigned*)&rectangle);
    native_gui_listbox_item_rect(state,first,-1,&rectangle,style);
    if(add(sub(rectangle.bottom,rectangle.top),1)>0)native_gui_InvalidateRect(window,&rectangle,1);
    return 1;
}
