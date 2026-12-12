/* SPDX-License-Identifier: Apache-2.0 - private original multiline text records. */
#ifndef NATIVE_GUI_MULTIEDIT_LINES_H
#define NATIVE_GUI_MULTIEDIT_LINES_H
#include <stddef.h>
typedef struct NativeMultiEditState NativeMultiEditState;
typedef struct NativeMultiEditLine {
    unsigned number;
    unsigned private4,private8;
    struct NativeMultiEditLine *next;
    unsigned char unclassified_payload16[1004];
    int length;
    unsigned char unclassified_tail1024[400];
} NativeMultiEditLine;
_Static_assert(sizeof(NativeMultiEditLine)==1424,"original EXT22/imm16 malloc size");
_Static_assert(offsetof(NativeMultiEditLine,next)==12 && offsetof(NativeMultiEditLine,length)==1020,"original line fields");
int native_gui_multiedit_LineIndexAtY(volatile NativeMultiEditState*,int);
unsigned native_gui_multiedit_FreeLines(volatile NativeMultiEditState*);
NativeMultiEditLine *native_gui_multiedit_FindLine(volatile NativeMultiEditState*,unsigned);
int native_gui_multiedit_PositionToLine(volatile NativeMultiEditState*,int,unsigned*,int*);
#endif
