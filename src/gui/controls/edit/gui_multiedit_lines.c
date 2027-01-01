/* SPDX-License-Identifier: Apache-2.0 - original finite line-list operations. */
#include "native_gui_multiedit_lines.h"
#include "native_runtime.h"
#include "native_runtime_integer.h"
#include "basic_controls_abi.h"
#define ME_FN(n) __attribute__((used,noinline,section(".c_" #n)))
static volatile unsigned *state_word(volatile NativeMultiEditState *state,unsigned offset)
{return (volatile unsigned*)((volatile unsigned char*)state+offset);}
static NativeMultiEditLine *head(volatile NativeMultiEditState *state)
{return *(NativeMultiEditLine *volatile*)((volatile unsigned char*)state+ME_HEAD);}
ME_FN(native_gui_multiedit_LineIndexAtY)
int native_gui_multiedit_LineIndexAtY(volatile NativeMultiEditState *state,int y)
{
    if(y<0)return -1;
    int row=(int)native_runtime_map_divide((unsigned)y,*state_word(state,ME_LINE_HEIGHT));
    return row<=(int)*state_word(state,ME_VISIBLE)?row:-1;
}
ME_FN(native_gui_multiedit_FreeLines)
unsigned native_gui_multiedit_FreeLines(volatile NativeMultiEditState *state)
{
    NativeMultiEditLine *line=head(state);
    while(line){NativeMultiEditLine *next=((volatile NativeMultiEditLine*)line)->next;native_runtime_free((unsigned)line);line=next;}
    *state_word(state,ME_HEAD)=0;
    return 0;
}
ME_FN(native_gui_multiedit_FindLine)
NativeMultiEditLine *native_gui_multiedit_FindLine(volatile NativeMultiEditState *state,unsigned number)
{
    volatile NativeMultiEditLine *line=head(state);
    while(line){if(line->number==number)return (NativeMultiEditLine*)line;line=line->next;}
    return 0;
}
ME_FN(native_gui_multiedit_PositionToLine)
int native_gui_multiedit_PositionToLine(volatile NativeMultiEditState *state,int position,unsigned *number,int *column)
{
    volatile NativeMultiEditLine *line=head(state);
    if(!position){*number=0;*column=0;return 0;}
    int consumed=0;
    while(line){
        int end=add32(consumed,line->wrapped_rows);
        if(sub32(end,1)>=position){*number=line->number;*column=sub32(position,consumed);return 0;}
        consumed=end;line=line->next;
    }
    return -1;
}
