/* SPDX-License-Identifier: Apache-2.0 - private original multiline text records. */
#ifndef NATIVE_GUI_MULTIEDIT_LINES_H
#define NATIVE_GUI_MULTIEDIT_LINES_H
#include <stddef.h>
/* MultiEdit keeps one state record per window and one line record per
 * logical line. Byte count at +4 and wrapped row count at +1020 are
 * independent. Text is limited to 1000 bytes plus a terminating zero.
 * The last three bytes preceding the row count have no proven use.
 * The wrap list includes an end sentinel, not 100 complete rows.
 */
typedef struct NativeMultiEditLine {
    unsigned number;
    int text_bytes;
    struct NativeMultiEditLine *previous, *next;
    unsigned char text[1001], reserved1017[3];
    int wrapped_rows;
    int boundaries[100];
} NativeMultiEditLine;
typedef struct NativeMultiEditState {
    unsigned flags;
    int row, xscroll, top, bottom, visible, lines, page;
    int sel_left, sel_top, sel_right, sel_bottom;
    unsigned mask_character;
    int left, top_margin, right, bottom_margin;
    int line_height, limit, text_length, line_limit, caret_x, caret_y;
    unsigned unknown92, unknown96;
    int buffer_capacity;
    unsigned char buffer[1024];
    NativeMultiEditLine *head, *tail;
    int char_count, *byte_positions, *advances;
    int extent_width, extent_height, column, left_column;
    int anchor_row, anchor_column, saved_top, saved_bottom, anchor_active;
    unsigned unknown1184;
    int wrapped_lines;
    struct T_GUI_LogFont *font;
    int draw_left, draw_top, draw_right, draw_bottom, full_paint;
} NativeMultiEditState;
_Static_assert(sizeof(NativeMultiEditState)==1216 && sizeof(NativeMultiEditLine)==1424,
               "C33 MultiEdit allocator sizes");
enum {
    ME_LINE_NUMBER=offsetof(NativeMultiEditLine,number),
    ME_LINE_BYTES=offsetof(NativeMultiEditLine,text_bytes),
    ME_LINE_PREV=offsetof(NativeMultiEditLine,previous),
    ME_LINE_TEXT=offsetof(NativeMultiEditLine,text),
    ME_LINE_ROWS=offsetof(NativeMultiEditLine,wrapped_rows),
    ME_BOUNDARIES=offsetof(NativeMultiEditLine,boundaries),
    ME_SECOND_BOUNDARY=offsetof(NativeMultiEditLine,boundaries[1])
};
_Static_assert(ME_LINE_NUMBER==0 && ME_LINE_BYTES==4 && ME_LINE_PREV==8 &&
               offsetof(NativeMultiEditLine,next)==12 && ME_LINE_TEXT==16 &&
               ME_LINE_ROWS==1020 && ME_BOUNDARIES==1024 && ME_SECOND_BOUNDARY==1028,
               "C33 line links and layout");
enum {
    ME_FLAGS=offsetof(NativeMultiEditState,flags),
    ME_ROW=offsetof(NativeMultiEditState,row),
    ME_XSCROLL=offsetof(NativeMultiEditState,xscroll),
    ME_TOP=offsetof(NativeMultiEditState,top),
    ME_BOTTOM=offsetof(NativeMultiEditState,bottom),
    ME_VISIBLE=offsetof(NativeMultiEditState,visible),
    ME_LINES=offsetof(NativeMultiEditState,lines),
    ME_PAGE=offsetof(NativeMultiEditState,page),
    ME_SEL_LEFT=offsetof(NativeMultiEditState,sel_left),
    ME_SEL_TOP=offsetof(NativeMultiEditState,sel_top),
    ME_SEL_RIGHT=offsetof(NativeMultiEditState,sel_right),
    ME_SEL_BOTTOM=offsetof(NativeMultiEditState,sel_bottom),
    ME_PASSWORD=offsetof(NativeMultiEditState,mask_character),
    ME_LEFT=offsetof(NativeMultiEditState,left),
    ME_TOP_MARGIN=offsetof(NativeMultiEditState,top_margin),
    ME_RIGHT=offsetof(NativeMultiEditState,right),
    ME_BOTTOM_MARGIN=offsetof(NativeMultiEditState,bottom_margin),
    ME_LINE_HEIGHT=offsetof(NativeMultiEditState,line_height),
    ME_LIMIT=offsetof(NativeMultiEditState,limit),
    ME_TEXT_LENGTH=offsetof(NativeMultiEditState,text_length),
    ME_LINE_LIMIT=offsetof(NativeMultiEditState,line_limit),
    ME_CARET_X=offsetof(NativeMultiEditState,caret_x),
    ME_CARET_Y=offsetof(NativeMultiEditState,caret_y),
    ME_UNKNOWN92=offsetof(NativeMultiEditState,unknown92),
    ME_UNKNOWN96=offsetof(NativeMultiEditState,unknown96),
    ME_BUFFER_CAPACITY=offsetof(NativeMultiEditState,buffer_capacity),
    ME_BUFFER=offsetof(NativeMultiEditState,buffer),
    ME_HEAD=offsetof(NativeMultiEditState,head),
    ME_TAIL=offsetof(NativeMultiEditState,tail),
    ME_CHAR_COUNT=offsetof(NativeMultiEditState,char_count),
    ME_BYTE_POSITIONS=offsetof(NativeMultiEditState,byte_positions),
    ME_ADVANCES=offsetof(NativeMultiEditState,advances),
    ME_EXTENT_WIDTH=offsetof(NativeMultiEditState,extent_width),
    ME_EXTENT_HEIGHT=offsetof(NativeMultiEditState,extent_height),
    ME_COLUMN=offsetof(NativeMultiEditState,column),
    ME_LEFT_COLUMN=offsetof(NativeMultiEditState,left_column),
    ME_ANCHOR_ROW=offsetof(NativeMultiEditState,anchor_row),
    ME_ANCHOR_COLUMN=offsetof(NativeMultiEditState,anchor_column),
    ME_SAVED_TOP=offsetof(NativeMultiEditState,saved_top),
    ME_SAVED_BOTTOM=offsetof(NativeMultiEditState,saved_bottom),
    ME_ANCHOR_ACTIVE=offsetof(NativeMultiEditState,anchor_active),
    ME_UNKNOWN1184=offsetof(NativeMultiEditState,unknown1184),
    ME_WRAPPED_LINES=offsetof(NativeMultiEditState,wrapped_lines),
    ME_FONT=offsetof(NativeMultiEditState,font),
    ME_DRAW_LEFT=offsetof(NativeMultiEditState,draw_left),
    ME_DRAW_TOP=offsetof(NativeMultiEditState,draw_top),
    ME_DRAW_RIGHT=offsetof(NativeMultiEditState,draw_right),
    ME_DRAW_BOTTOM=offsetof(NativeMultiEditState,draw_bottom),
    ME_FULL_PAINT=offsetof(NativeMultiEditState,full_paint),
};
_Static_assert(ME_FLAGS==0 && ME_ROW==4 && ME_XSCROLL==8 && ME_TOP==12,
               "MultiEdit state offset 0");
_Static_assert(ME_BOTTOM==16 && ME_VISIBLE==20 && ME_LINES==24 && ME_PAGE==28,
               "MultiEdit state offset 16");
_Static_assert(ME_SEL_LEFT==32 && ME_SEL_TOP==36 && ME_SEL_RIGHT==40 && ME_SEL_BOTTOM==44,
               "MultiEdit state offset 32");
_Static_assert(ME_PASSWORD==48 && ME_LEFT==52 && ME_TOP_MARGIN==56 && ME_RIGHT==60,
               "MultiEdit state offset 48");
_Static_assert(ME_BOTTOM_MARGIN==64 && ME_LINE_HEIGHT==68 && ME_LIMIT==72 && ME_TEXT_LENGTH==76,
               "MultiEdit state offset 64");
_Static_assert(ME_LINE_LIMIT==80 && ME_CARET_X==84 && ME_CARET_Y==88 && ME_UNKNOWN92==92,
               "MultiEdit state offset 80");
_Static_assert(ME_UNKNOWN96==96 && ME_BUFFER_CAPACITY==100 && ME_BUFFER==104 && ME_HEAD==1128,
               "MultiEdit state offset 96");
_Static_assert(ME_TAIL==1132 && ME_CHAR_COUNT==1136 && ME_BYTE_POSITIONS==1140 && ME_ADVANCES==1144,
               "MultiEdit state offset 1132");
_Static_assert(ME_EXTENT_WIDTH==1148 && ME_EXTENT_HEIGHT==1152 && ME_COLUMN==1156 && ME_LEFT_COLUMN==1160,
               "MultiEdit state offset 1148");
_Static_assert(ME_ANCHOR_ROW==1164 && ME_ANCHOR_COLUMN==1168 && ME_SAVED_TOP==1172 && ME_SAVED_BOTTOM==1176,
               "MultiEdit state offset 1164");
_Static_assert(ME_ANCHOR_ACTIVE==1180 && ME_UNKNOWN1184==1184 && ME_WRAPPED_LINES==1188 && ME_FONT==1192,
               "MultiEdit state offset 1180");
_Static_assert(ME_DRAW_LEFT==1196 && ME_DRAW_TOP==1200 && ME_DRAW_RIGHT==1204 && ME_DRAW_BOTTOM==1208,
               "MultiEdit state offset 1196");
_Static_assert(ME_FULL_PAINT==1212,
               "MultiEdit state offset 1212");
int native_gui_multiedit_LineIndexAtY(volatile NativeMultiEditState*,int);
unsigned native_gui_multiedit_FreeLines(volatile NativeMultiEditState*);
NativeMultiEditLine *native_gui_multiedit_FindLine(volatile NativeMultiEditState*,unsigned);
int native_gui_multiedit_PositionToLine(volatile NativeMultiEditState*,int,unsigned*,int*);
#endif
