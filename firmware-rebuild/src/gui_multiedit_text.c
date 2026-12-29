/* SPDX-License-Identifier: Apache-2.0 - factory multiline text-list construction. */
#include "native_gui_multiedit_private.h"
ME_FN(native_gui_multiedit_SetText)
void native_gui_multiedit_SetText(int window,volatile NativeMultiEditState *state,const unsigned char *text,unsigned style)
{
    int remaining=(int)native_runtime_strlen((unsigned)text),number=0;
    volatile NativeMultiEditLine *line=(volatile NativeMultiEditLine*)native_runtime_malloc(sizeof(NativeMultiEditLine));
    ME_U(state,ME_HEAD)=(unsigned)line;if(!line)return;
    ME_U(line,ME_LINE_PREV)=0;line->next=0;ME_I(state,ME_WRAPPED_LINES)=0;
    while(remaining){
        int limit=remaining;if(limit>1000)limit=1000;
        int count=0;while(count<limit && text[count]!=10)count=add32(count,1);
        int trimmed=count;
        /* The factory reads text[-1] for an empty segment. Its value cannot
         * form a valid positive length there; avoid that out-of-object read.
         * Original unsafe preceding-CR input is outside equivalence tests. */
        if(count>0 && text[count-1]==13)trimmed=sub32(trimmed,1);
        if(trimmed>1000)trimmed=1000;
        int total=add32(trimmed,ME_I(state,ME_TEXT_LENGTH));
        if(total>=ME_I(state,ME_LIMIT) && ME_I(state,ME_LIMIT)!=-1)goto final_segment;
        native_runtime_memcpy((unsigned)ME_TEXT(line),(unsigned)text,(unsigned)count);
        if(count>0 && ME_TEXT(line)[count-1]==13)ME_TEXT(line)[count-1]=0;
        else ME_TEXT(line)[count]=0;
        if(count<limit){text+=add32(count,1);remaining=sub32(remaining,1);}
        else text+=count;
        remaining=sub32(remaining,count);line->number=(unsigned)number;number=add32(number,1);
        ME_I(line,ME_LINE_BYTES)=(int)native_runtime_strlen((unsigned)ME_TEXT(line));
        if(!ME_I(line,ME_LINE_BYTES)){line->wrapped_rows=1;ME_I(line,ME_BOUNDARIES)=0;ME_I(line,ME_SECOND_BOUNDARY)=0;}
        ME_I(state,ME_WRAPPED_LINES)=add32(ME_I(state,ME_WRAPPED_LINES),line->wrapped_rows);
        ME_I(state,ME_TEXT_LENGTH)=add32(ME_I(state,ME_TEXT_LENGTH),ME_I(line,ME_LINE_BYTES));
        if(ME_I(state,ME_TEXT_LENGTH)==ME_I(state,ME_LIMIT)){line->next=0;goto segment_done;}
        volatile NativeMultiEditLine *next=(volatile NativeMultiEditLine*)native_runtime_malloc(sizeof(NativeMultiEditLine));
        line->next=(NativeMultiEditLine*)next;if(!next)goto allocation_failed;
        ME_U(next,ME_LINE_PREV)=(unsigned)line;next->next=0;line=next;
        if(remaining)continue;
segment_done:
        if(remaining)goto final_segment;
        if(ME_NODE(state,ME_HEAD)==line)goto final_segment;
        ME_NODE(line,8)->next=0;native_runtime_free((unsigned)line);goto finished;
    }
final_segment:;
    unsigned rest=native_runtime_strlen((unsigned)text);
    int count=rest<=999u?(int)native_runtime_strlen((unsigned)text):1000;
    int trimmed=count;
    if(count>0 && text[count-1]==13)trimmed=sub32(trimmed,1);
    if(trimmed>1000)trimmed=1000;
    int wanted=add32(trimmed,ME_I(state,ME_TEXT_LENGTH));
    if(wanted>=ME_I(state,ME_LIMIT)){
        int bytes=sub32(ME_I(state,ME_LIMIT),ME_I(state,ME_TEXT_LENGTH));
        ME_I(line,ME_LINE_BYTES)=bytes;
        if(sub32(bytes,2)>0 && text[bytes-2]==13)ME_I(line,ME_LINE_BYTES)=sub32(bytes,2);
        else if(sub32(bytes,1)>0 && text[bytes-1]==10)ME_I(line,ME_LINE_BYTES)=sub32(bytes,1);
        native_runtime_memcpy((unsigned)ME_TEXT(line),(unsigned)text,(unsigned)ME_I(line,ME_LINE_BYTES));
        ME_TEXT(line)[ME_I(line,ME_LINE_BYTES)]=0;
    }else{
        native_runtime_memcpy((unsigned)ME_TEXT(line),(unsigned)text,(unsigned)count);
        if(count>0 && ME_TEXT(line)[count-1]==13)ME_TEXT(line)[count-1]=0;
        else ME_TEXT(line)[count]=0;
        ME_I(line,ME_LINE_BYTES)=(int)native_runtime_strlen((unsigned)ME_TEXT(line));line->next=0;
    }
    ME_I(state,ME_TEXT_LENGTH)=add32(ME_I(state,ME_TEXT_LENGTH),ME_I(line,ME_LINE_BYTES));
    if(ME_I(state,ME_TEXT_LENGTH)==sub32(ME_I(state,ME_LIMIT),1))ME_I(state,ME_TEXT_LENGTH)=ME_I(state,ME_LIMIT);
    if(!ME_I(line,ME_LINE_BYTES)){line->wrapped_rows=1;ME_I(line,ME_BOUNDARIES)=0;ME_I(line,ME_SECOND_BOUNDARY)=0;}
    ME_I(state,ME_WRAPPED_LINES)=add32(ME_I(state,ME_WRAPPED_LINES),line->wrapped_rows);
    line->number=(unsigned)number;number=add32(number,1);
finished:
    ME_I(state,ME_LINES)=number;
    int visible=(style&ME_WRAP)?ME_I(state,ME_WRAPPED_LINES):number;
    if(ME_I(state,ME_PAGE)<visible)visible=ME_I(state,ME_PAGE);
    ME_I(state,ME_VISIBLE)=visible;
    ME_I(state,ME_BOTTOM)=sub32(add32(ME_I(state,ME_TOP),visible),1);
    return;
allocation_failed:
    native_gui_multiedit_FreeLines(state);me_notify(window,0x900);return;
}
