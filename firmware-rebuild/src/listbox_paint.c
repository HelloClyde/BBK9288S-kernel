/* SPDX-License-Identifier: Apache-2.0 - original list row/text/icon drawing. */
#include "native_rom_tail_views.h"
#include "native_gui_core_resources.h"
#include "native_listbox.h"
#include "native_gui_font_cell.h"
#include "basic_controls_abi.h"
static int plus(int a,int b){return (int)((unsigned)a+(unsigned)b);}
static int minus(int a,int b){return (int)((unsigned)a-(unsigned)b);}
static int times(int a,int b){return (int)((unsigned)a*(unsigned)b);}
static int half_floor(int value){unsigned bits=(unsigned)value;return (int)((bits>>1)|(bits&0x80000000u));}
static int half_zero(int value){return half_floor((int)((unsigned)value+((unsigned)value>>31)));}
static int column_left(volatile lb_state *state,int index)
{
    int column=(int)native_runtime_signed_remainder((unsigned)index,(unsigned)state->columns);
    int width=state->column_width,gap=state->column_spacing;
    return plus(times(column,plus(width,gap)),gap);
}
static int centered_text(unsigned text,int height,int width)
{
    unsigned bytes=native_runtime_strlen(text);
    return (int)(((unsigned)width-((bytes*(unsigned)height)>>1))>>1);
}
static void row_colors(unsigned dc,int selected)
{
    unsigned color=native_gui_GetSysPixelIndex(selected?1:15);
    native_gui_SetBrushColor(dc,color);
    color=native_gui_GetSysPixelIndex(selected?1:15);native_gui_SetBkColor(dc,color);
    color=native_gui_GetSysPixelIndex(selected?15:16);native_gui_SetTextColor(dc,color);
}
LB_FN(native_gui_listbox_paint)
void native_gui_listbox_paint(unsigned dc,unsigned style,volatile lb_state *state,lb_rect client)
{
    int font_height=state->font?*(volatile int*)(GUI_FONT_SIZE_ADDR(state->font)):native_gui_GetSysCharHeight();
    int left_pad=0;
    if(style&BBK_STY_LB_CHECKBOX)left_pad=15;
    if(style&BBK_STY_LB_USEICON)left_pad=plus(left_pad,plus(state->item_height,2));
    int y=state->item_spacing;
    volatile lb_item *item=native_gui_listbox_item_at(state,state->top);
    for(int index=0;index<state->visible;++index){
        int selected=item && (item->flags&NATIVE_LIST_SELECTED);
        row_colors(dc,selected);
        if(selected){
            if(style&BBK_STY_LB_MULTICOLUMN){
                int x=column_left(state,index);
                if(style&BBK_STY_LB_USEICON){
                    lb_extent extent;lb_measure_text((const signed char*)item->text,&extent);
                    x=plus(x,centered_text((unsigned)item->text,font_height,state->column_width));
                    unsigned bytes=native_runtime_strlen((unsigned)item->text);
                    native_gui_FillBox((int)(dc),x,plus(y,34),(int)((bytes*(unsigned)font_height)>>1),font_height);
                }else{
                    unsigned bytes=native_runtime_strlen((unsigned)item->text);
                    native_gui_FillBox((int)(dc),x,y,(int)((bytes*(unsigned)font_height)>>1),font_height);
                }
            }else{
                int x=(style&BBK_STY_LB_USEICON)?plus(state->item_height,4):2;
                if(style&BBK_STY_LB_CHECKBOX)x=plus(x,11);
                int width=(int)((unsigned)client.right-(unsigned)client.left+~(unsigned)x);
                native_gui_FillBox((int)(dc),x,y,width,state->item_height);
            }
        }
        if(!item)break;
        if(style&BBK_STY_LB_MULTICOLUMN){
            int x=column_left(state,index);lb_extent extent;
            lb_measure_text((const signed char*)item->text,&extent);
            x=plus(x,centered_text((unsigned)item->text,font_height,state->column_width));
            if(state->font)native_gui_SelectFont((int)(dc),(struct T_GUI_LogFont*)(state->font));
            native_gui_TextOutLen((int)(dc),x,minus(plus(y,state->item_height),font_height),(const signed char*)((unsigned)item->text),-1);
        }else{
            int skip=state->horizontal_skip,x=left_pad,text_y=y;
            int item_height=state->item_height;
            if(item_height>font_height)text_y=plus(text_y,half_floor(minus(item_height,font_height)));
            int boundary=native_gui_text_ByteBoundary(item->text,state->horizontal_skip);
            if(boundary==1){x=minus(x,half_zero(font_height));skip=minus(skip,1);}
            if(boundary!=2){
                if(state->font)native_gui_SelectFont((int)(dc),(struct T_GUI_LogFont*)(state->font));
                native_gui_TextOutLen((int)(dc),x,text_y,(const signed char*)((unsigned)item->text+(unsigned)skip),-1);
            }
        }
        int icon_x=2;
        if(style&BBK_STY_LB_CHECKBOX){
            int check_offset=(item->flags&NATIVE_LIST_CHECKED)?0:((item->flags&NATIVE_LIST_PARTIAL)?22:11);
            native_gui_SetBrushColor(dc,0xffffffffu);
            native_gui_FillBox((int)(dc),icon_x,y,12,plus(state->item_height,state->item_spacing));
            native_gui_PutSubImageArea((int)dc,icon_x,plus(y,half_floor(minus(state->item_height,11))),11,11,(unsigned char*)GUI_CONTROL_IMAGE(list_checks),check_offset,0);
            icon_x=plus(icon_x,13);
        }
        if((style&BBK_STY_LB_USEICON) && item->icon){
            unsigned bitmap=item->icon;
            if(style&BBK_STY_LB_MULTICOLUMN){
                if(!native_gui_image_CheckFormat(bitmap,32,64,2))bitmap=BBK_ROM_EDIT(large_header);
                int width=state->column_width;
                icon_x=plus(column_left(state,index),half_floor(minus(width,32)));
                if(bitmap)native_gui_PutSubImageArea((int)dc,icon_x,y,32,32,(unsigned char*)bitmap,0,(item->flags&NATIVE_LIST_SELECTED)?32:0);
            }else{
                if(!native_gui_image_CheckFormat(bitmap,16,32,2))bitmap=BBK_ROM_EDIT(small_header);
                if(bitmap)native_gui_PutSubImageArea((int)dc,icon_x,y,16,16,(unsigned char*)bitmap,0,(item->flags&NATIVE_LIST_SELECTED)?16:0);
            }
        }
        item=item->next;
        if(style&BBK_STY_LB_MULTICOLUMN){
            int column=(int)native_runtime_signed_remainder((unsigned)index,(unsigned)state->columns);
            if(column==(int)((unsigned)state->columns-1u))y=plus(y,plus(state->item_height,state->item_spacing));
        }else y=plus(y,plus(state->item_height,state->item_spacing));
    }
}
