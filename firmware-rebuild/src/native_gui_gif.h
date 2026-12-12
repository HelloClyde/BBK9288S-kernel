/* SPDX-License-Identifier: Apache-2.0 - original GIF control and decoder ABI. */
#ifndef NATIVE_GUI_GIF_H
#define NATIVE_GUI_GIF_H
#include "native_gui_bitmap_expand.h"
#include "raster_pixel.h"
typedef struct {
    const u8 *start,*cursor;
    int unused8,timer,needs_header,transparent,delay,user_input,disposal,width,height;
    u8 palette_planes[768];
    int global_colors,color_resolution,background,aspect,gray;
} NativeGifState;
_Static_assert(sizeof(NativeGifState)==832 && __builtin_offsetof(NativeGifState,palette_planes)==44 && __builtin_offsetof(NativeGifState,global_colors)==812 && __builtin_offsetof(NativeGifState,gray)==828,"native GIF control allocation and fields");
typedef struct {
    u8 extension[256],bits[280];
    int current_bit,last_bit,done,last_byte;
    int code_size,set_code_size,max_code,max_code_size,first_code,old_code,clear_code,end_code;
    int prefix[4096],suffix[4096],stack[8192],*stack_pointer;
} NativeGifDecoder;
_Static_assert(__builtin_offsetof(NativeGifDecoder,current_bit)==536 && __builtin_offsetof(NativeGifDecoder,prefix)==584 && __builtin_offsetof(NativeGifDecoder,suffix)==16968 && __builtin_offsetof(NativeGifDecoder,stack)==33352 && __builtin_offsetof(NativeGifDecoder,stack_pointer)==66120 && sizeof(NativeGifDecoder)==66124,"fixed native shared GIF decoder RAM");
extern volatile NativeGifDecoder native_gui_gif_decoder;
extern volatile int native_gui_gif_zero_block,native_gui_gif_fresh;
int native_gui_gif_ReadPalette(const u8**,int,u8*,int*);
int native_gui_gif_ReadBlock(const u8**,u8*);
int native_gui_gif_ReadExtension(const u8**,int,NativeGifState*);
int native_gui_gif_GetCode(const u8**,int,int);
int native_gui_gif_LZWByte(const u8**,int,int);
int native_gui_gif_ReadImage(const u8**,T_GUI_MyBitmap*,T_GUI_Rgb*,int,int,int,const u8*,int,int,int);
int native_gui_gif_PaintNextFrame(int,int,int,int,int,NativeGifState*);
int native_gui_gif_proc(int,int,unsigned,unsigned);
#endif
