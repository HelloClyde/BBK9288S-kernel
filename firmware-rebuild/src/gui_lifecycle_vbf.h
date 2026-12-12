/* SPDX-License-Identifier: Apache-2.0 */
#ifndef GUI_LIFECYCLE_VBF_H
#define GUI_LIFECYCLE_VBF_H
#include "gui_lifecycle_internal.h"
typedef struct {
    const signed char *name;
    signed char max_width,average_width,reserved6,reserved7;
    int height,descent;
    unsigned char first,last,default_char,reserved19;
    const unsigned short *offsets;
    const unsigned char *widths,*bitmap;
    unsigned reserved32;
} LifecycleVBF;
_Static_assert(sizeof(LifecycleVBF)==36 && offsetof(LifecycleVBF,bitmap)==28,"VBF data asset");
int native_gui_vbf_CharWidth(TextLogFont*,TextDevFont*,const unsigned char*,int);
int native_gui_vbf_StringWidth(TextLogFont*,TextDevFont*,const unsigned char*,int,int);
int native_gui_vbf_AverageWidth(TextLogFont*,TextDevFont*);
int native_gui_vbf_MaxWidth(TextLogFont*,TextDevFont*);
int native_gui_vbf_Height(TextLogFont*,TextDevFont*);
int native_gui_vbf_Size(TextLogFont*,TextDevFont*,int);
int native_gui_vbf_Ascent(TextLogFont*,TextDevFont*);
int native_gui_vbf_Descent(TextLogFont*,TextDevFont*);
unsigned native_gui_vbf_BitmapSize(TextLogFont*,TextDevFont*,const unsigned char*,int);
unsigned native_gui_vbf_MaxBitmapSize(TextLogFont*,TextDevFont*);
const void *native_gui_vbf_Bitmap(TextLogFont*,TextDevFont*,const unsigned char*,int);
TextCharsetOps *native_gui_vbf_NameCharset(const LifecycleVBF*);
#endif
