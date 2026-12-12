/* SPDX-License-Identifier: Apache-2.0 - original finite multiline navigation. */
#include "paint_abi.h"
#include "basic_controls_abi.h"
#include "native_gui_edit_support.h"
#include "native_gui_multiedit_metrics.h"
#include "native_gui_multiedit_navigation.h"
#include "native_gui_caret.h"
#include "native_runtime_integer.h"
#define NAV_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define N_INT(s,n) (*(volatile int*)((volatile u8*)(s)+(n)))
#define N_PTR(s,n) (*(volatile u32*)((volatile u8*)(s)+(n)))
static volatile NativeMultiEditLine *first_line(volatile NativeMultiEditState *state)
{return (volatile NativeMultiEditLine*)N_PTR(state,1128);}
static int boundary(volatile NativeMultiEditLine *line,int index)
{return *(volatile int*)((volatile u8*)line+1024+(u32)index*4u);}
static int advance(volatile NativeMultiEditState *state,int index)
{return ((volatile int*)N_PTR(state,1144))[index];}

NAV_FN(native_gui_multiedit_CountCharactersBeforeByte)
int native_gui_multiedit_CountCharactersBeforeByte(const unsigned char *text,int bytes)
{
    int count=0;
    if(!*text||bytes<=0)return 0;
    int offset=0;
    do{
        unsigned byte=text[offset];count=add32(count,1);
        if(byte&0x80u)offset=add32(offset,1);
        offset=add32(offset,1);
        if(!text[offset])break;
    }while(offset<bytes);
    return count;
}

NAV_FN(native_gui_multiedit_PositionToWrappedCell)
int native_gui_multiedit_PositionToWrappedCell(int window,volatile NativeMultiEditState *state,int position,int *visual_row)
{
    volatile NativeMultiEditLine *line=first_line(state);int rows_before=0,consumed=0;
    while(line){
        int bytes=N_INT(line,4),end=add32(consumed,bytes),next=add32(end,2);
        if(next<=position){consumed=next;rows_before=add32(rows_before,N_INT(line,1020));line=line->next;continue;}
        int offset=sub32(position,consumed),extra=0;
        if(offset>=bytes){offset=sub32(bytes,1);extra=native_gui_GetSysCharWidth();}
        native_gui_multiedit_MeasureNode(window,state,line);
        int character=native_gui_multiedit_CountCharactersBeforeByte((const unsigned char*)line+16,offset);
        int x=add32(extra,advance(state,character)),row=1;
        while(row<N_INT(line,1020)){
            if(character<boundary(line,row))break;
            row=add32(row,1);
        }
        int left=advance(state,boundary(line,sub32(row,1)));
        int width=native_gui_GetSysCharWidth();
        int result=(int)native_runtime_map_divide((unsigned)sub32(x,left),(unsigned)width);
        rows_before=sub32(add32(rows_before,row),1);*visual_row=rows_before;
        return result;
    }
    return -1;
}

NAV_FN(native_gui_multiedit_SetColumnsFromX)
int native_gui_multiedit_SetColumnsFromX(int window,int visual_row,int left_x,int caret_x)
{
    volatile NativeMultiEditState *state=(volatile NativeMultiEditState*)native_gui_GetWindowAdditionalData2(window);
    if(native_gui_GetWindowStyle((unsigned)window)&0x2000u){
        unsigned number;int wrap;
        native_gui_multiedit_PositionToLine(state,visual_row,&number,&wrap);
        volatile NativeMultiEditLine *line=native_gui_multiedit_FindLine(state,number);
        native_gui_multiedit_MeasureNodeCurrent(window,line);
        int first=boundary(line,wrap),last=boundary(line,add32(wrap,1));
        int width=sub32(advance(state,last),advance(state,first));
        if(caret_x>=width){
            N_INT(state,1156)=wrap<sub32(N_INT(line,1020),1)?sub32(last,1):last;
            return 0;
        }
        int goal=add32(caret_x,advance(state,first)),best=10000;
        for(int column=first;column<add32(boundary(line,add32(wrap,1)),1);column=add32(column,1)){
            int delta=sub32(goal,advance(state,column));
            if(delta>0&&delta<best)best=delta;
            else{N_INT(state,1156)=column;return 0;}
        }
        return 0;
    }
    volatile NativeMultiEditLine *line=native_gui_multiedit_FindLine(state,(unsigned)visual_row);
    native_gui_multiedit_MeasureNodeCurrent(window,line);
    if(left_x>N_INT(state,1148)){
        N_INT(state,1156)=N_INT(state,1136);
        N_INT(state,1160)=native_gui_multiedit_LeftColumnForEnd(window,line);
        return 1;
    }
    int column=native_gui_multiedit_ColumnAtX(window,line,caret_x);
    N_INT(state,1156)=column;
    if(column==-2)N_INT(state,1156)=N_INT(state,1136);
    N_INT(state,1160)=native_gui_multiedit_ColumnAtX(window,line,left_x);
    return left_x!=advance(state,N_INT(state,1160));
}

NAV_FN(native_gui_multiedit_UpdateCaret)
void native_gui_multiedit_UpdateCaret(int window)
{
    volatile NativeMultiEditState *state=(volatile NativeMultiEditState*)native_gui_GetWindowAdditionalData2(window);
    int left;unsigned number=0;int wrap=0;
    if(native_gui_GetWindowStyle((unsigned)window)&0x2000u){
        native_gui_multiedit_PositionToLine(state,N_INT(state,4),&number,&wrap);
        volatile NativeMultiEditLine *line=native_gui_multiedit_FindLine(state,number);
        native_gui_multiedit_MeasureNodeCurrent(window,line);
        left=boundary(line,wrap);
    }else{
        volatile NativeMultiEditLine *line=native_gui_multiedit_FindLine(state,(unsigned)N_INT(state,4));
        native_gui_multiedit_MeasureNodeCurrent(window,line);left=N_INT(state,1160);
    }
    int x=add32(sub32(advance(state,N_INT(state,1156)),advance(state,left)),N_INT(state,52));
    int y=add32((int)((unsigned)sub32(N_INT(state,4),N_INT(state,12))*(unsigned)N_INT(state,68)),N_INT(state,56));
    native_gui_SetCaretPos(window,x,y);native_gui_ShowCaret(window);
}

NAV_FN(native_gui_multiedit_SetActiveCaret)
void native_gui_multiedit_SetActiveCaret(int window,unsigned activate)
{
    volatile NativeMultiEditState *state=(volatile NativeMultiEditState*)native_gui_GetWindowAdditionalData2(window);
    int changed=0;
    if(N_INT(state,1180)){
        N_INT(state,4)=N_INT(state,1164);N_INT(state,1160)=N_INT(state,1168);
        N_INT(state,8)=advance(state,N_INT(state,1160));
        N_INT(state,12)=N_INT(state,1172);N_INT(state,16)=N_INT(state,1176);N_INT(state,1180)=0;
        unsigned number;int wrap;
        if(native_gui_GetWindowStyle((unsigned)window)&0x2000u){
            native_gui_multiedit_PositionToLine(state,N_INT(state,4),&number,&wrap);
        }else number=(unsigned)N_INT(state,4);
        volatile NativeMultiEditLine *line=native_gui_multiedit_FindLine(state,number);
        native_gui_multiedit_MeasureNodeCurrent(window,line);
        if(activate&255u)native_gui_ActiveCaret(window);
        changed=1;
    }
    N_INT(state,1184)=changed;
}
