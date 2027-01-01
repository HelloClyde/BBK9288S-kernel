/* SPDX-License-Identifier: Apache-2.0 - multiline background and selection. */
#include "native_gui_multiedit_private.h"
ME_FN(native_gui_multiedit_RepaintBackground)
void native_gui_multiedit_RepaintBackground(int window,unsigned style,unsigned supplied_dc,const Rect *clip)
{
    unsigned dc=supplied_dc;int acquired=0;
    volatile NativeMultiEditState *state=me_state(window);
    if(!dc){dc=(unsigned)native_gui_GetClientDC((unsigned)window);acquired=1;}
    Rect bounds;native_gui_GetClientRect((unsigned)window,(unsigned*)&bounds);
    if(clip)native_gui_ClipRectIntersect((volatile DC*)dc,clip);
    native_gui_SetBrushColor(dc,native_gui_GetSysPixelIndex((style&ME_DISABLED)?8:15));
    native_gui_FillBox((int)dc,bounds.left,bounds.top,add32(sub32(bounds.right,bounds.left),1),add32(sub32(bounds.bottom,bounds.top),1));
    if(style&ME_BASELINES){
        native_gui_SetPenColor(dc,native_gui_GetSysPixelIndex(16));
        for(int row=0;row<ME_I(state,ME_PAGE);row=add32(row,1)){
            int y=sub32(add32(me_mul(add32(row,1),ME_I(state,ME_LINE_HEIGHT)),ME_I(state,ME_TOP_MARGIN)),1);
            int length=sub32(sub32(sub32(bounds.right,bounds.left),sub32(ME_I(state,ME_LEFT),1)),ME_I(state,ME_RIGHT));
            native_gui_DrawHVDotLine((int)dc,ME_I(state,ME_LEFT),y,length,1);
        }
    }
    if(acquired)native_gui_ReleaseDC((volatile DC*)dc);
}
ME_FN(native_gui_multiedit_ReverseSelection)
void native_gui_multiedit_ReverseSelection(int dc,volatile NativeMultiEditState *state,Rect bounds)
{
    int left=ME_I(state,ME_DRAW_LEFT),top=ME_I(state,ME_DRAW_TOP);
    int right=ME_I(state,ME_DRAW_RIGHT),bottom=ME_I(state,ME_DRAW_BOTTOM);
    int inner_left=ME_I(state,ME_LEFT),inner_top=ME_I(state,ME_TOP_MARGIN);
    int inner_right=sub32(bounds.right,ME_I(state,ME_RIGHT));
    int inner_bottom=sub32(bounds.bottom,ME_I(state,ME_BOTTOM_MARGIN));
    int height=ME_I(state,ME_LINE_HEIGHT);
    if(left<inner_left)left=inner_left;if(top<inner_top)top=inner_top;
    if(right>inner_right)right=inner_right;
    if(add32(bottom,height)>inner_bottom){bottom=sub32(sub32(inner_bottom,height),1);right=inner_right;}
    if(top>bottom)return;
    if(top==bottom){native_gui_ReverseScr(dc,left,top,right,sub32(add32(bottom,height),1));return;}
    bottom=add32(bottom,height);
    int next=add32(top,height);
    native_gui_ReverseScr(dc,left,top,inner_right,sub32(next,1));
    if(add32(next,height)<bottom)native_gui_ReverseScr(dc,inner_left,next,inner_right,sub32(sub32(bottom,height),1));
    if(sub32(right,inner_left)>4)native_gui_ReverseScr(dc,inner_left,sub32(bottom,height),right,bottom);
}
