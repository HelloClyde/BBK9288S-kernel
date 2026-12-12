/* SPDX-License-Identifier: Apache-2.0 - BMP byte-stream and memory front doors. */
#ifndef NATIVE_GUI_BITMAP_MEMORY_H
#define NATIVE_GUI_BITMAP_MEMORY_H
#include "native_gui_bitmap_expand.h"
typedef struct native_bmp_file_header {unsigned short signature,padding;unsigned size;unsigned short reserved1,reserved2;unsigned offset;} NativeBmpFileHeader;
typedef struct native_bmp_info {int width,height;unsigned short bits,padding;unsigned compression;} NativeBmpInfo;
_Static_assert(sizeof(NativeBmpFileHeader)==16&&__builtin_offsetof(NativeBmpFileHeader,offset)==12,"padded BMP file header16");
_Static_assert(sizeof(NativeBmpInfo)==16&&__builtin_offsetof(NativeBmpInfo,bits)==8,"BMP width/height/depth/compression16");
int native_gui_bmp_ReadFileHeader(const unsigned char*,NativeBmpFileHeader*);
int native_gui_bmp_ReadInfoHeader(const unsigned char*,NativeBmpInfo*);
int native_gui_bmp_ReadPalette(int,T_GUI_Rgb*,const unsigned char*,int);
int native_gui_LoadMyBitmapFromBmpMemory(const unsigned char*,T_GUI_MyBitmap*,T_GUI_Rgb*);
int native_gui_LoadBitmapFromBmpMemory(int,T_GUI_Bitmap*,const unsigned char*);
#endif
