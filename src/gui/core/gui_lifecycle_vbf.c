/* SPDX-License-Identifier: Apache-2.0 */
#include "gui_lifecycle_vbf.h"
static unsigned character(const LifecycleVBF *font,unsigned c)
{return c<font->first || c>font->last?font->default_char:c;}
LIFE_FN(native_gui_vbf_CharWidth)
int native_gui_vbf_CharWidth(TextLogFont *log,TextDevFont *dev,const unsigned char *text,int length)
{
    (void)log;(void)length;const LifecycleVBF *font=dev->data;
    if(!font->widths)return font->max_width;
    return font->widths[character(font,*text)-font->first];
}
LIFE_FN(native_gui_vbf_MaxWidth)
int native_gui_vbf_MaxWidth(TextLogFont *log,TextDevFont *dev)
{(void)log;const LifecycleVBF *f=dev->data;return f->max_width;}
LIFE_FN(native_gui_vbf_StringWidth)
int native_gui_vbf_StringWidth(TextLogFont *log,TextDevFont *dev,const unsigned char *text,int length,int extra)
{
    (void)log;const LifecycleVBF *font=dev->data;
    if(!font->widths)return (int)(((unsigned)(int)font->max_width+(unsigned)extra)*(unsigned)length);
    unsigned sum=0;
    for(int i=0;i<length;++i)sum+=font->widths[character(font,text[i])-font->first]+(unsigned)extra;
    return (int)sum;
}
LIFE_FN(native_gui_vbf_AverageWidth)
int native_gui_vbf_AverageWidth(TextLogFont *log,TextDevFont *dev)
{(void)log;const LifecycleVBF *f=dev->data;return f->average_width;}
LIFE_FN(native_gui_vbf_Height)
int native_gui_vbf_Height(TextLogFont *log,TextDevFont *dev)
{(void)log;const LifecycleVBF *f=dev->data;return f->height;}
LIFE_FN(native_gui_vbf_Size)
int native_gui_vbf_Size(TextLogFont *log,TextDevFont *dev,int expected)
{(void)log;(void)expected;const LifecycleVBF *f=dev->data;return f->height;}
LIFE_FN(native_gui_vbf_Ascent)
int native_gui_vbf_Ascent(TextLogFont *log,TextDevFont *dev)
{(void)log;const LifecycleVBF *f=dev->data;return (int)((unsigned)f->height-(unsigned)f->descent);}
LIFE_FN(native_gui_vbf_Descent)
int native_gui_vbf_Descent(TextLogFont *log,TextDevFont *dev)
{(void)log;const LifecycleVBF *f=dev->data;return f->descent;}
LIFE_FN(native_gui_vbf_BitmapSize)
unsigned native_gui_vbf_BitmapSize(TextLogFont *log,TextDevFont *dev,const unsigned char *text,int length)
{
    (void)log;(void)length;const LifecycleVBF *f=dev->data;
    int width=f->widths?f->widths[character(f,*text)-f->first]:f->max_width;
    return (unsigned)((int)((unsigned)width+7u)>>3)*(unsigned)f->height;
}
LIFE_FN(native_gui_vbf_MaxBitmapSize)
unsigned native_gui_vbf_MaxBitmapSize(TextLogFont *log,TextDevFont *dev)
{(void)log;const LifecycleVBF *f=dev->data;return (((unsigned)(int)f->max_width+7u)>>3)*(unsigned)f->height;}
LIFE_FN(native_gui_vbf_Bitmap)
const void *native_gui_vbf_Bitmap(TextLogFont *log,TextDevFont *dev,const unsigned char *text,int length)
{
    (void)log;(void)length;const LifecycleVBF *f=dev->data;
    unsigned index=character(f,*text)-f->first;
    unsigned offset=f->offsets?f->offsets[index]:((((unsigned)(int)f->max_width+7u)>>3)*(unsigned)f->height)*index;
    return f->bitmap+offset;
}
LIFE_FN(native_gui_vbf_NameCharset)
TextCharsetOps *native_gui_vbf_NameCharset(const LifecycleVBF *font)
{
    const signed char *name=font->name;unsigned separators=0;
    while(*name){if(*name=='-')++separators;if(separators==4)break;++name;}
    return *name=='-'?native_gui_font_FindCharset((const unsigned char*)name+1):0;
}
LIFE_FN(native_gui_lifecycle_InitVBF)
unsigned native_gui_lifecycle_InitVBF(void)
{
    TextDevFont *dev=(TextDevFont*)native_runtime_malloc(108);
    native_gui_vbf_device=dev;if(!dev)return 0;
    const LifecycleVBF *font=native_gui_vbf_definition;
    dev->charset_ops=native_gui_vbf_NameCharset(font);
    if(!dev->charset_ops){native_runtime_free((unsigned)dev);return 0;}
    native_runtime_strncpy((unsigned)dev->name,(unsigned)font->name,79);dev->name[79]=0;
    dev->font_ops=&native_gui_vbf_methods;dev->data=(void*)font;
    native_gui_font_RegisterSBC(dev);return 1;
}

/* Preserve the existing startup copy, allocator and failure paths. */
__attribute__((used,aligned(4),section(".bss.native_gui_vbf_device")))
__typeof__(native_gui_vbf_device) native_gui_vbf_device;
_Static_assert(sizeof(native_gui_vbf_device)==4,"native_gui_vbf_device extent");
__attribute__((used,aligned(4),section(".bss.native_gui_vbf_methods")))
__typeof__(native_gui_vbf_methods) native_gui_vbf_methods;
_Static_assert(sizeof(native_gui_vbf_methods)==68,"native_gui_vbf_methods extent");
__attribute__((used,aligned(4),section(".bss.native_gui_vbf_definition")))
__typeof__(native_gui_vbf_definition) native_gui_vbf_definition;
_Static_assert(sizeof(native_gui_vbf_definition)==4,"native_gui_vbf_definition extent");
