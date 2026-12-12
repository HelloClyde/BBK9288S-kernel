/* SPDX-License-Identifier: Apache-2.0 - original caret window-owned record. */
#ifndef NATIVE_GUI_CARET_H
#define NATIVE_GUI_CARET_H
#include <stddef.h>
#include "native_gui_bitmap.h"
typedef struct NativeCaret {
    int x,y;
    unsigned char *saved_pixels,*inverted_pixels;
    T_GUI_Bitmap *bitmap;
    int width,height;
    unsigned image_bytes;
    int full_width,full_height;
    unsigned visible,drawn;
    int owner;
    unsigned blink_interval;
} NativeCaret;
_Static_assert(sizeof(NativeCaret)==56 && offsetof(NativeCaret,saved_pixels)==8 && offsetof(NativeCaret,bitmap)==16,"original caret allocation/bitmap");
_Static_assert(offsetof(NativeCaret,image_bytes)==28 && offsetof(NativeCaret,visible)==40 && offsetof(NativeCaret,owner)==48 && offsetof(NativeCaret,blink_interval)==52,"original caret fields");
unsigned native_gui_CreateCaret(int,T_GUI_Bitmap*,int,int);
unsigned native_gui_DestroyCaret(int);
unsigned native_gui_ActiveCaret(int);
unsigned native_gui_SetCaretBlinkTime(int,unsigned);
unsigned native_gui_HideCaret(int);
unsigned native_gui_ShowCaret(int);
unsigned native_gui_SetCaretPos(int,int,int);
#endif
