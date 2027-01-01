/* SPDX-License-Identifier: Apache-2.0 - multiline vertical/horizontal scrolling. */
#include "native_gui_multiedit_private.h"
static void remember_anchor(volatile NativeMultiEditState *state)
{
    ME_I(state,ME_ANCHOR_ROW)=ME_I(state,ME_ROW);ME_I(state,ME_ANCHOR_COLUMN)=ME_I(state,ME_LEFT_COLUMN);
    ME_I(state,ME_SAVED_TOP)=ME_I(state,ME_TOP);ME_I(state,ME_SAVED_BOTTOM)=ME_I(state,ME_BOTTOM);ME_I(state,ME_ANCHOR_ACTIVE)=1;
}
int native_gui_multiedit_OnVScroll(int window,unsigned style,unsigned command,unsigned position)
{
    volatile NativeMultiEditState *state=me_state(window);if(!ME_I(state,ME_ANCHOR_ACTIVE))remember_anchor(state);
    Rect bounds;native_gui_GetClientRect((unsigned)window,(unsigned*)&bounds);
    int page=me_div(sub32(sub32(sub32(bounds.bottom,bounds.top),ME_I(state,ME_TOP_MARGIN)),ME_I(state,ME_BOTTOM_MARGIN)),ME_I(state,ME_LINE_HEIGHT));
    int total=(style&ME_WRAP)?ME_I(state,ME_WRAPPED_LINES):ME_I(state,ME_LINES);
    switch(command){
    case 1:
        if(!ME_I(state,ME_TOP))return 0;
        if(ME_I(state,ME_TOP)>0){ME_I(state,ME_TOP)=sub32(ME_I(state,ME_TOP),1);ME_I(state,ME_BOTTOM)=sub32(ME_I(state,ME_BOTTOM),1);}break;
    case 2:
        if(ME_I(state,ME_BOTTOM)==sub32(total,1))return 0;
        if(ME_I(state,ME_BOTTOM)<sub32(total,1)){ME_I(state,ME_BOTTOM)=add32(ME_I(state,ME_BOTTOM),1);ME_I(state,ME_TOP)=add32(ME_I(state,ME_TOP),1);}break;
    case 5:
        if(!ME_I(state,ME_TOP))return 0;
        if(ME_I(state,ME_TOP)>sub32(page,1)){ME_I(state,ME_BOTTOM)=sub32(ME_I(state,ME_TOP),1);ME_I(state,ME_TOP)=sub32(ME_I(state,ME_TOP),page);}
        else{ME_I(state,ME_BOTTOM)=sub32(page,1);ME_I(state,ME_TOP)=0;}break;
    case 6:
        if(ME_I(state,ME_BOTTOM)==sub32(total,1))return 0;
        if(sub32(sub32(total,ME_I(state,ME_BOTTOM)),1)>sub32(page,1)){
            int old_bottom=ME_I(state,ME_BOTTOM);ME_I(state,ME_TOP)=add32(old_bottom,1);ME_I(state,ME_BOTTOM)=add32(old_bottom,page);
        }else{ME_I(state,ME_BOTTOM)=sub32(total,1);ME_I(state,ME_TOP)=sub32(total,page);}break;
    case 10:{
        int requested=(int)position;
        if(requested>ME_I(state,ME_TOP) && ME_I(state,ME_BOTTOM)==sub32(total,1))return 0;
        if(requested==ME_I(state,ME_TOP))return 0;
        if(sub32(add32(requested,page),1)<total){
            int change=sub32(requested,ME_I(state,ME_TOP));ME_I(state,ME_BOTTOM)=add32(ME_I(state,ME_BOTTOM),change);ME_I(state,ME_TOP)=requested;
        }else if(style&ME_WRAP){ME_I(state,ME_TOP)=sub32(total,page);ME_I(state,ME_BOTTOM)=sub32(total,1);}
        break;
    }
    default:return 0;
    }
    if(ME_I(state,ME_ANCHOR_ROW)>=ME_I(state,ME_TOP) && ME_I(state,ME_ANCHOR_ROW)<=ME_I(state,ME_BOTTOM)){
        ME_I(state,ME_ANCHOR_ACTIVE)=0;ME_I(state,ME_ANCHOR_COLUMN)=ME_I(state,ME_LEFT_COLUMN);
    }else if(!(style&ME_READONLY))native_gui_HideCaret(window);
    native_gui_InvalidateRect((unsigned)window,0,1);native_gui_multiedit_UpdateScrollbars(window,state,1);
    /* 0201549E..020154B2: readonly scrolling follows the bottom row. */
    if(style&ME_READONLY){ME_I(state,ME_ROW)=ME_I(state,ME_BOTTOM);remember_anchor(state);}
    return native_gui_DefaultControlProc(window,0x43,command,position);
}
static int quarter(int value){return value/4;}
int native_gui_multiedit_OnHScroll(int window,unsigned style,unsigned command,unsigned position)
{
    Rect bounds;native_gui_GetClientRect((unsigned)window,(unsigned*)&bounds);
    volatile NativeMultiEditState *state=me_state(window);
    volatile NativeMultiEditLine *line=native_gui_multiedit_FindLine(state,(unsigned)ME_I(state,ME_ANCHOR_ROW));
    if(!ME_I(state,ME_ANCHOR_ACTIVE))remember_anchor(state);
    int width=sub32(sub32(sub32(bounds.right,bounds.left),ME_I(state,ME_LEFT)),ME_I(state,ME_RIGHT));
    int scroll=ME_I(state,ME_XSCROLL),answer;
    switch(command){
    case 4:
        if(add32(scroll,width)>=native_gui_multiedit_MaximumLineWidth(window,state))return 0;
        ME_I(state,ME_LEFT_COLUMN)=add32(ME_I(state,ME_LEFT_COLUMN),1);
        if(ME_I(state,ME_LEFT_COLUMN)<=ME_I(state,ME_CHAR_COUNT))goto from_column;
        ME_I(state,ME_LEFT_COLUMN)=ME_I(state,ME_CHAR_COUNT);
        ME_I(state,ME_XSCROLL)=add32(ME_I(state,ME_XSCROLL),me_div(width,10));
        if(ME_I(state,ME_XSCROLL)>native_gui_multiedit_MaximumLineWidth(window,state))ME_I(state,ME_XSCROLL)=native_gui_multiedit_MaximumLineWidth(window,state);
        break;
    case 3:
        if(!ME_I(state,ME_XSCROLL))return 0;
        if(scroll>ME_INDEX(state,ME_ADVANCES,ME_I(state,ME_CHAR_COUNT))){answer=sub32(scroll,me_div(width,10));goto from_pixels;}
        ME_I(state,ME_LEFT_COLUMN)=sub32(ME_I(state,ME_LEFT_COLUMN),1);
        if(ME_I(state,ME_LEFT_COLUMN)<0)ME_I(state,ME_LEFT_COLUMN)=0;goto from_column;
    case 8:
        if(add32(scroll,width)>=native_gui_multiedit_MaximumLineWidth(window,state))return 0;
        if(add32(add32(scroll,width),quarter(width))<=native_gui_multiedit_MaximumLineWidth(window,state)){
            ME_I(state,ME_LEFT_COLUMN)=native_gui_multiedit_ColumnAtX(window,line,add32(scroll,quarter(width)));
            if(ME_I(state,ME_LEFT_COLUMN)!=-2)goto from_column;
            ME_I(state,ME_LEFT_COLUMN)=ME_I(state,ME_CHAR_COUNT);answer=add32(ME_I(state,ME_XSCROLL),quarter(width));goto from_pixels;
        }
        answer=sub32(native_gui_multiedit_MaximumLineWidth(window,state),width);
        ME_I(state,ME_LEFT_COLUMN)=native_gui_multiedit_ColumnAtX(window,line,answer);
        if(ME_I(state,ME_LEFT_COLUMN)!=-2)goto from_column;
        ME_I(state,ME_LEFT_COLUMN)=ME_I(state,ME_CHAR_COUNT);answer=sub32(native_gui_multiedit_MaximumLineWidth(window,state),width);goto from_pixels;
    case 7:
        if(!ME_I(state,ME_XSCROLL))return 0;
        if(scroll>=quarter(width)){
            if(ME_I(state,ME_EXTENT_WIDTH)<sub32(scroll,quarter(width))){answer=sub32(ME_I(state,ME_XSCROLL),quarter(width));goto store_pixels;}
            ME_I(state,ME_LEFT_COLUMN)=native_gui_multiedit_ColumnAtX(window,line,sub32(scroll,quarter(width)));goto from_column;
        }
        ME_I(state,ME_LEFT_COLUMN)=0;answer=0;goto store_pixels;
    case 10:
        if(add32((int)position,width)>native_gui_multiedit_MaximumLineWidth(window,state) || (int)position<0)return 0;
        if(add32((int)position,width)<=native_gui_multiedit_MaximumLineWidth(window,state)){
            ME_I(state,ME_LEFT_COLUMN)=native_gui_multiedit_ColumnAtX(window,line,(int)position);
            if(ME_I(state,ME_LEFT_COLUMN)!=-2)goto from_column;
            ME_I(state,ME_LEFT_COLUMN)=ME_I(state,ME_CHAR_COUNT);answer=(int)position;goto store_pixels;
        }
        break;
    case 11:return 0;
    default:break;
    }
    goto finished;
from_column:
    answer=ME_INDEX(state,ME_ADVANCES,ME_I(state,ME_LEFT_COLUMN));goto store_pixels;
from_pixels:
    if(answer<0)answer=0;
store_pixels:
    ME_I(state,ME_XSCROLL)=answer;
finished:;
    int caret=ME_INDEX(state,ME_ADVANCES,ME_I(state,ME_COLUMN));
    if(caret>=ME_I(state,ME_XSCROLL) && caret<=add32(ME_I(state,ME_XSCROLL),width)){
        ME_I(state,ME_ANCHOR_ACTIVE)=0;ME_I(state,ME_ANCHOR_COLUMN)=ME_I(state,ME_LEFT_COLUMN);
        if(!(style&ME_READONLY))native_gui_multiedit_UpdateCaret(window);
    }else if(!(style&ME_READONLY))native_gui_HideCaret(window);
    native_gui_InvalidateRect((unsigned)window,0,1);native_gui_multiedit_UpdateScrollbars(window,state,1);
    return native_gui_DefaultControlProc(window,0x42,command,position);
}
int native_gui_multiedit_SetSelection(int window,unsigned style,unsigned first,unsigned count)
{
    volatile NativeMultiEditState *state=me_state(window);ME_I(state,ME_FULL_PAINT)=1;
    if(!(style&ME_WRAP) || (int)first<0){
        ME_I(state,ME_SEL_LEFT)=-1;ME_I(state,ME_DRAW_LEFT)=-1;native_gui_InvalidateRect((unsigned)window,0,1);return 0;
    }
    int first_row,last_row;
    int first_column=native_gui_multiedit_PositionToWrappedCell(window,state,(int)first,&first_row);
    int last_column=native_gui_multiedit_PositionToWrappedCell(window,state,sub32((int)(first+count),1),&last_row);
    if(first_column<0 || last_column<0)return 0;
    if(first_row>=ME_I(state,ME_TOP) && first_row<=ME_I(state,ME_BOTTOM) && last_row>=ME_I(state,ME_TOP) && last_row<=ME_I(state,ME_BOTTOM)){
        ME_I(state,ME_ROW)=first_row;ME_I(state,ME_FULL_PAINT)=1;
    }else{
        ME_I(state,ME_TOP)=first_row;ME_I(state,ME_ROW)=first_row;
        ME_I(state,ME_BOTTOM)=sub32(add32(first_row,ME_I(state,ME_VISIBLE)),1);
    }
    if(ME_I(state,ME_BOTTOM)>=ME_I(state,ME_WRAPPED_LINES))ME_I(state,ME_BOTTOM)=sub32(ME_I(state,ME_WRAPPED_LINES),1);
    ME_I(state,ME_LEFT_COLUMN)=0;ME_I(state,ME_XSCROLL)=ME_INDEX(state,ME_ADVANCES,0);
    int left=add32(me_mul(first_column,native_gui_GetSysCharWidth()),ME_I(state,ME_LEFT));
    int right=add32(me_mul(last_column,native_gui_GetSysCharWidth()),ME_I(state,ME_LEFT));
    int top=add32(me_mul(sub32(ME_I(state,ME_ROW),ME_I(state,ME_TOP)),ME_I(state,ME_LINE_HEIGHT)),ME_I(state,ME_TOP_MARGIN));
    int bottom=add32(top,me_mul(sub32(last_row,first_row),ME_I(state,ME_LINE_HEIGHT)));
    ME_I(state,ME_SEL_LEFT)=left;ME_I(state,ME_SEL_TOP)=top;ME_I(state,ME_SEL_RIGHT)=right;ME_I(state,ME_SEL_BOTTOM)=bottom;
    native_gui_InvalidateRect((unsigned)window,0,(unsigned)ME_I(state,ME_FULL_PAINT));return 0;
}
