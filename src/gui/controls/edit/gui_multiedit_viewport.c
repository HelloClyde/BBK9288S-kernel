/* SPDX-License-Identifier: Apache-2.0 - multiline viewport and scrollbar policy. */
#include "native_gui_multiedit_private.h"
ME_FN(native_gui_multiedit_LeftColumnForEnd)
int native_gui_multiedit_LeftColumnForEnd(int window,volatile NativeMultiEditLine *line)
{
    volatile NativeMultiEditState *state=me_state(window);
    native_gui_multiedit_MeasureNodeCurrent(window,line);
    volatile NativeMultiEditState *current=me_state(window);Rect bounds;
    native_gui_GetClientRect((unsigned)window,(unsigned*)&bounds);
    int available=sub32(sub32(sub32(bounds.right,bounds.left),sub32(ME_I(current,ME_LEFT),1)),ME_I(current,ME_RIGHT));
    if(ME_I(state,ME_EXTENT_WIDTH)<=available)return 0;
    int best=10000;
    for(int index=0;index<sub32(ME_I(state,ME_CHAR_COUNT),1);index=add32(index,1)){
        current=me_state(window);native_gui_GetClientRect((unsigned)window,(unsigned*)&bounds);
        available=sub32(sub32(sub32(bounds.right,bounds.left),sub32(ME_I(current,ME_LEFT),1)),ME_I(current,ME_RIGHT));
        int remaining=sub32(sub32(ME_I(state,ME_EXTENT_WIDTH),available),ME_INDEX(state,ME_ADVANCES,index));
        if(remaining<0 || remaining>=best)return index;
        best=remaining;if(!remaining)return index;
    }
    return 0;
}
ME_FN(native_gui_multiedit_ColumnAtX)
int native_gui_multiedit_ColumnAtX(int window,volatile NativeMultiEditLine *line,int x)
{
    volatile NativeMultiEditState *state=me_state(window);
    native_gui_multiedit_MeasureNodeCurrent(window,line);
    if(x<0)return -1;
    if(x>ME_I(state,ME_EXTENT_WIDTH))return -2;
    int best=10000;
    for(int index=0;index<add32(ME_I(state,ME_CHAR_COUNT),1);index=add32(index,1)){
        int delta=sub32(x,ME_INDEX(state,ME_ADVANCES,index));
        if(delta<=0 || delta>=best)return index;
        best=delta;
    }
    return 0;
}
ME_FN(native_gui_multiedit_UpdateScrollbars)
void native_gui_multiedit_UpdateScrollbars(int window,volatile NativeMultiEditState *state,unsigned redraw)
{
    Rect bounds;native_gui_GetClientRect((unsigned)window,(unsigned*)&bounds);
    int rows=me_div(sub32(sub32(sub32(bounds.bottom,bounds.top),ME_I(state,ME_TOP_MARGIN)),ME_I(state,ME_BOTTOM_MARGIN)),ME_I(state,ME_LINE_HEIGHT));
    native_gui_multiedit_ColumnCapacity(window);
    T_GUI_ScrollInfo info;
    info.cbSize=sizeof(info);info.fMask=7;info.nMin=0;info.nTrackPos=0;
    info.nMax=(native_gui_GetWindowStyle((unsigned)window)&ME_WRAP)?ME_I(state,ME_WRAPPED_LINES):ME_I(state,ME_LINES);
    int count=add32(sub32(ME_I(state,ME_BOTTOM),ME_I(state,ME_TOP)),1);
    info.nPage=rows<count?rows:count;info.nPos=ME_I(state,ME_TOP);
    if(info.nMax<=rows && !info.nPos){
        info.nMax=100;info.nMin=0;info.nPage=100;
        native_gui_SetScrollInfo(window,2,&info,redraw);native_gui_EnableScrollBar(window,2,0);
    }else{
        native_gui_EnableScrollBar(window,2,1);native_gui_SetScrollInfo(window,2,&info,redraw);
    }
    if(native_gui_GetWindowStyle((unsigned)window)&ME_WRAP){native_gui_EnableScrollBar(window,1,0);return;}
    volatile NativeMultiEditLine *line=native_gui_multiedit_FindLine(state,(unsigned)ME_I(state,ME_ROW));
    info.nMax=sub32(native_gui_multiedit_MaximumLineWidth(window,state),1);info.nMin=0;
    volatile NativeMultiEditState *current=me_state(window);
    native_gui_GetClientRect((unsigned)window,(unsigned*)&bounds);
    info.nPage=sub32(sub32(sub32(bounds.right,bounds.left),sub32(ME_I(current,ME_LEFT),1)),ME_I(current,ME_RIGHT));
    native_gui_multiedit_MeasureNodeCurrent(window,line);info.nPos=ME_I(state,ME_XSCROLL);
    if(info.nMax<info.nPage && !info.nPos){
        info.nMax=100;info.nMin=0;info.nPage=100;
        native_gui_SetScrollInfo(window,1,&info,redraw);native_gui_EnableScrollBar(window,1,0);
    }else{
        native_gui_EnableScrollBar(window,1,1);native_gui_SetScrollInfo(window,1,&info,redraw);
    }
}
