/* SPDX-License-Identifier: Apache-2.0 - MultiEdit ordinary character messages. */
#include "native_gui_multiedit_private.h"
static int viewport_width(int window)
{
    volatile NativeMultiEditState *state=me_state(window);Rect bounds;
    native_gui_GetClientRect((unsigned)window,(unsigned*)&bounds);
    return sub32(sub32(sub32(bounds.right,bounds.left),sub32(ME_I(state,ME_LEFT),1)),ME_I(state,ME_RIGHT));
}
static int row_y(volatile NativeMultiEditState *state)
{return add32(me_mul(sub32(ME_I(state,ME_ROW),ME_I(state,ME_TOP)),ME_I(state,ME_LINE_HEIGHT)),ME_I(state,ME_TOP_MARGIN));}
static void expand_dirty_up(Rect *dirty,volatile NativeMultiEditState *state)
{if(dirty->top>=add32(ME_I(state,ME_LINE_HEIGHT),ME_I(state,ME_TOP_MARGIN)))dirty->top=sub32(dirty->top,ME_I(state,ME_LINE_HEIGHT));}
/* Keep the next entry in the shared ROM code block word-aligned. */
__attribute__((aligned(4)))
int native_gui_multiedit_OnCharacter(int window,unsigned style,unsigned character,unsigned modifiers)
{
    if(style&ME_READONLY)return 0;
    unsigned char input[2]={(unsigned char)character,(unsigned char)(character>>8)};
    int count=((unsigned short)character>>8)?2:1;
    if(count==1){int ch=(signed char)input[0];if((ch>=7 && ch<=13) || !ch || ch==27)return 0;}
    volatile NativeMultiEditState *state=me_state(window);
    if(!ME_U(state,ME_HEAD))return native_gui_DefaultControlProc(window,0x11,character,modifiers);
    Rect dirty;native_gui_GetClientRect((unsigned)window,(unsigned*)&dirty);dirty.left=sub32(ME_I(state,ME_LEFT),1);
    native_gui_multiedit_SetActiveCaret(window,1);
    unsigned logical=(unsigned)ME_I(state,ME_ROW);int subline=0;
    if(style&ME_WRAP)native_gui_multiedit_PositionToLine(state,ME_I(state,ME_ROW),&logical,&subline);
    volatile NativeMultiEditLine *line=native_gui_multiedit_FindLine(state,logical);
    int delta=count;
    if((ME_U(state,ME_FLAGS)&8u) && ME_I(state,ME_COLUMN)!=ME_I(state,ME_CHAR_COUNT))
        delta=sub32(delta,sub32(ME_INDEX(state,ME_BYTE_POSITIONS,add32(ME_I(state,ME_COLUMN),1)),ME_INDEX(state,ME_BYTE_POSITIONS,ME_I(state,ME_COLUMN))));
    if(add32(ME_I(line,ME_LINE_BYTES),delta)>ME_I(state,ME_LINE_LIMIT)){me_notify(window,0x800);me_notify(window,0x501);return 0;}
    if(ME_I(state,ME_LIMIT)>=0 && add32(add32(ME_I(state,ME_TEXT_LENGTH),ME_I(state,ME_LINES)),sub32(delta,1))>ME_I(state,ME_LIMIT)){
        me_notify(window,0x501);return 0;
    }
    if(!line){me_notify(window,0x501);return 0;}
    ME_I(state,ME_TEXT_LENGTH)=add32(ME_I(state,ME_TEXT_LENGTH),delta);
    int old_rows=0;
    if(style&ME_WRAP){old_rows=line->wrapped_rows;ME_I(state,ME_WRAPPED_LINES)=sub32(ME_I(state,ME_WRAPPED_LINES),old_rows);}
    native_gui_multiedit_MeasureNodeCurrent(window,line);
    int before_x=sub32(ME_INDEX(state,ME_ADVANCES,ME_I(state,ME_COLUMN)),ME_INDEX(state,ME_ADVANCES,ME_I(state,ME_LEFT_COLUMN)));
    int byte_position=ME_INDEX(state,ME_BYTE_POSITIONS,ME_I(state,ME_COLUMN));
    if(delta==-1){
        for(int at=byte_position;at<sub32(ME_I(line,ME_LINE_BYTES),1);at=add32(at,1))ME_TEXT(line)[at]=ME_TEXT(line)[add32(at,1)];
    }else if(delta>0){
        for(int at=sub32(add32(ME_I(line,ME_LINE_BYTES),delta),1);at>sub32(add32(delta,byte_position),1);at=sub32(at,1))
            ME_TEXT(line)[at]=ME_TEXT(line)[sub32(at,delta)];
    }
    for(int i=0;i<count;i++)ME_TEXT(line)[add32(byte_position,i)]=input[i];
    ME_I(state,ME_COLUMN)=add32(ME_I(state,ME_COLUMN),1);
    ME_I(line,ME_LINE_BYTES)=add32(ME_I(line,ME_LINE_BYTES),delta);ME_TEXT(line)[ME_I(line,ME_LINE_BYTES)]=0;
    native_gui_multiedit_MeasureNodeCurrent(window,line);
    int scroll_changed=0;
    if(style&ME_WRAP){
        native_gui_multiedit_BuildWraps(window,state,line);
        ME_I(state,ME_WRAPPED_LINES)=add32(ME_I(state,ME_WRAPPED_LINES),line->wrapped_rows);
        int moves_down=(subline==sub32(line->wrapped_rows,1) && ME_I(state,ME_COLUMN)>ME_I(line,ME_BOUNDARIES+(unsigned)line->wrapped_rows*4u));
        if(subline<sub32(line->wrapped_rows,1) && ME_I(state,ME_COLUMN)>=ME_I(line,ME_BOUNDARIES+(unsigned)add32(subline,1)*4u))moves_down=1;
        if(moves_down){
            if(ME_I(state,ME_ROW)==sub32(add32(ME_I(state,ME_TOP),ME_I(state,ME_PAGE)),1)){
                ME_I(state,ME_TOP)=add32(ME_I(state,ME_TOP),1);scroll_changed=1;
            }else dirty.top=row_y(state);
            ME_I(state,ME_ROW)=add32(ME_I(state,ME_ROW),1);
            int visible=sub32(ME_I(state,ME_WRAPPED_LINES),ME_I(state,ME_TOP));
            if(ME_I(state,ME_PAGE)<visible)visible=ME_I(state,ME_PAGE);
            ME_I(state,ME_VISIBLE)=visible;ME_I(state,ME_BOTTOM)=sub32(add32(ME_I(state,ME_TOP),visible),1);
        }else{
            dirty.left=sub32(ME_I(state,ME_LEFT),1);dirty.top=row_y(state);
            if(old_rows==line->wrapped_rows)dirty.bottom=add32(dirty.top,me_mul(sub32(old_rows,subline),ME_I(state,ME_LINE_HEIGHT)));
            if(line->wrapped_rows==add32(old_rows,1) && add32(sub32(ME_I(state,ME_BOTTOM),ME_I(state,ME_TOP)),1)!=ME_I(state,ME_PAGE))
                ME_I(state,ME_BOTTOM)=add32(ME_I(state,ME_BOTTOM),1);
        }
        native_gui_HideCaret(window);expand_dirty_up(&dirty,state);
        native_gui_InvalidateRect((unsigned)window,&dirty,1);me_notify(window,0x300);
        if(ME_I(state,ME_BOTTOM)<line->wrapped_rows)scroll_changed=1;
        if(scroll_changed)native_gui_multiedit_UpdateScrollbars(window,state,1);
        if(ME_I(state,ME_UNKNOWN1184))native_gui_InvalidateRect((unsigned)window,0,1);
        return 0;
    }
    int distance=sub32(ME_INDEX(state,ME_ADVANCES,ME_I(state,ME_COLUMN)),ME_INDEX(state,ME_ADVANCES,ME_I(state,ME_LEFT_COLUMN)));
    if(distance>=viewport_width(window)){
        int prior=sub32(ME_INDEX(state,ME_ADVANCES,sub32(ME_I(state,ME_COLUMN),1)),ME_INDEX(state,ME_ADVANCES,ME_I(state,ME_LEFT_COLUMN)));
        if(prior<viewport_width(window)){
            scroll_changed=1;int width=viewport_width(window);
            int fraction=me_div(me_mul(width,3),4);
            ME_I(state,ME_LEFT_COLUMN)=native_gui_multiedit_ColumnAtX(window,line,sub32(ME_INDEX(state,ME_ADVANCES,ME_I(state,ME_COLUMN)),fraction));
        }
    }
    native_gui_HideCaret(window);
    if(!scroll_changed){dirty.left=sub32(add32(before_x,ME_I(state,ME_LEFT)),1);dirty.top=row_y(state);dirty.bottom=add32(dirty.top,ME_I(state,ME_LINE_HEIGHT));}
    ME_I(state,ME_XSCROLL)=ME_INDEX(state,ME_ADVANCES,ME_I(state,ME_LEFT_COLUMN));
    expand_dirty_up(&dirty,state);native_gui_InvalidateRect((unsigned)window,&dirty,1);
    if(ME_I(state,ME_UNKNOWN1184))native_gui_InvalidateRect((unsigned)window,0,1);
    me_notify(window,0x300);native_gui_multiedit_UpdateScrollbars(window,state,1);return 0;
}
