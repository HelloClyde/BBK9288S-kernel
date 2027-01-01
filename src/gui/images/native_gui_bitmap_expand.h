/* SPDX-License-Identifier: Apache-2.0 - SDK bitmap expansion interfaces. */
#ifndef NATIVE_GUI_BITMAP_EXPAND_H
#define NATIVE_GUI_BITMAP_EXPAND_H
#ifndef GUI_BITMAP_EXPAND_USE_SDK_TYPES
#include "native_gui_bitmap.h"
typedef struct {unsigned char r,g,b;} T_GUI_Rgb;
typedef struct T_GUI_MyBitmap {
    int depth,w,h,size,pitch,frames,flow,rgb_order,transparent;
    signed char *bits;
    signed long long flags;
} T_GUI_MyBitmap;
#endif
_Static_assert(sizeof(T_GUI_Rgb)==3,"RGB palette records have three bytes");
_Static_assert(sizeof(T_GUI_MyBitmap)==48 && __builtin_offsetof(T_GUI_MyBitmap,bits)==36 && __builtin_offsetof(T_GUI_MyBitmap,flags)==40,"SDK MyBitmap includes 64-bit flags");
int native_gui_bitmap_PixelStorageCompatible(const void*,int);
int native_gui_bitmap_Pitch(int,int,int*,int);
int native_gui_ExpandMyBitmap(int,const T_GUI_MyBitmap*,const T_GUI_Rgb*,T_GUI_Bitmap*);
void native_gui_ExpandMonoBitmap(int,int,int,const signed char*,int,int,signed char*,int,int);
void native_gui_Expand4CBitmap(int,int,int,const signed char*,int,int,signed char*,const T_GUI_Rgb*);
void native_gui_Expand16CBitmap(int,int,int,const signed char*,int,int,signed char*,const T_GUI_Rgb*);
void native_gui_Expand256CBitmap(int,int,int,const signed char*,int,int,signed char*,const T_GUI_Rgb*);
void native_gui_CompileRGBBitmap(int,int,int,const signed char*,int,int,signed char*,int);
#endif
