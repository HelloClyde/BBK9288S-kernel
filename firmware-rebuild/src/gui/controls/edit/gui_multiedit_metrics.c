/* SPDX-License-Identifier: Apache-2.0 - factory multiline metrics and wrapping. */
#include "paint_abi.h"
#include "basic_controls_abi.h"
#include "native_gui_edit_support.h"
#include "native_gui_multiedit_metrics.h"
#define ME_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define M_INT(s,n) (*(volatile int*)((volatile u8*)(s)+(n)))
#define M_PTR(s,n) (*(volatile u32*)((volatile u8*)(s)+(n)))
ME_FN(native_gui_multiedit_BreakPosition)
int native_gui_multiedit_BreakPosition(int window,volatile NativeMultiEditState *state,int start)
{
    Rect client;native_gui_GetClientRect((u32)window,(u32*)&client);
    int available=sub32(sub32(sub32(client.right,client.left),sub32(M_INT(state,ME_LEFT),1)),M_INT(state,ME_RIGHT));
    volatile int *advances=(volatile int*)M_PTR(state,ME_ADVANCES);
    if(!advances)return -1;
    int offset=advances[start];
    if(sub32(M_INT(state,ME_EXTENT_WIDTH),offset)<=available)return -1;
    int limit=add32(M_INT(state,ME_CHAR_COUNT),1);
    if(start>=limit)return -1;
    advances=(volatile int*)M_PTR(state,ME_ADVANCES);offset=advances[start];
    for(int index=start;index<limit;index=add32(index,1)){
        if(sub32(advances[index],offset)>=available)return sub32(index,1);
    }
    return -1;
}
ME_FN(native_gui_multiedit_MeasureNode)
void native_gui_multiedit_MeasureNode(int window,volatile NativeMultiEditState *state,volatile NativeMultiEditLine *node)
{
    volatile DC *dc=native_gui_GetClientDC((u32)window);
    if(!node){native_gui_ReleaseDC(dc);return;}
    if(!state)state=(volatile NativeMultiEditState*)native_gui_GetWindowAdditionalData2(window);
    TextLogFont *font=(TextLogFont*)M_PTR(state,ME_FONT);
    if(font)native_gui_SelectFont((int)(u32)dc,font);
    int maximum=(int)((u32)native_gui_GetMaxFontWidth((int)(u32)dc)*1000u);
    native_gui_multiedit_MeasureLine((int)(u32)dc,(const unsigned char*)node+ME_LINE_TEXT,M_INT(node,ME_LINE_BYTES),maximum,
        (int*)((u32)state+ME_CHAR_COUNT),(int*)M_PTR(state,ME_BYTE_POSITIONS),(int*)M_PTR(state,ME_ADVANCES),(TextExtent*)((u32)state+ME_EXTENT_WIDTH));
    native_gui_ReleaseDC(dc);
    volatile int *positions=(volatile int*)M_PTR(state,ME_BYTE_POSITIONS);
    if(positions)positions[M_INT(state,ME_CHAR_COUNT)]=M_INT(node,ME_LINE_BYTES);
    volatile int *advances=(volatile int*)M_PTR(state,ME_ADVANCES);
    if(advances)advances[M_INT(state,ME_CHAR_COUNT)]=M_INT(state,ME_EXTENT_WIDTH);
}
ME_FN(native_gui_multiedit_MeasureNodeCurrent)
void native_gui_multiedit_MeasureNodeCurrent(int window,volatile NativeMultiEditLine *node)
{native_gui_multiedit_MeasureNode(window,0,node);}
ME_FN(native_gui_multiedit_BuildWraps)
void native_gui_multiedit_BuildWraps(int window,volatile NativeMultiEditState *state,volatile NativeMultiEditLine *node)
{
    native_gui_multiedit_MeasureNode(window,state,node);
    volatile int *boundaries=(volatile int*)((u32)node+ME_BOUNDARIES);
    M_INT(node,ME_LINE_ROWS)=1;boundaries[0]=0;
    int start=0;
    for(;;){
        int next=native_gui_multiedit_BreakPosition(window,state,start);
        if(next<=0)break;
        boundaries[M_INT(node,ME_LINE_ROWS)]=next;M_INT(node,ME_LINE_ROWS)=add32(M_INT(node,ME_LINE_ROWS),1);start=next;
    }
    boundaries[M_INT(node,ME_LINE_ROWS)]=M_INT(state,ME_CHAR_COUNT);
}
ME_FN(native_gui_multiedit_ColumnCapacity)
unsigned native_gui_multiedit_ColumnCapacity(int window)
{
    volatile NativeMultiEditState *state=(volatile NativeMultiEditState*)native_gui_GetWindowAdditionalData2(window);
    Rect client;native_gui_GetClientRect((u32)window,(u32*)&client);
    unsigned width=(unsigned)sub32(sub32(sub32(client.right,client.left),M_INT(state,ME_RIGHT)),M_INT(state,ME_LEFT));
    return native_runtime_map_divide(width,(unsigned)native_gui_GetSysCharWidth());
}
ME_FN(native_gui_multiedit_MaximumLineWidth)
int native_gui_multiedit_MaximumLineWidth(int window,volatile NativeMultiEditState *state)
{
    volatile NativeMultiEditLine *line=(volatile NativeMultiEditLine*)M_PTR(state,ME_HEAD);int maximum=0;
    while(line){native_gui_multiedit_MeasureNodeCurrent(window,line);if(M_INT(state,ME_EXTENT_WIDTH)>maximum)maximum=M_INT(state,ME_EXTENT_WIDTH);line=line->next;}
    return maximum;
}
