/* SPDX-License-Identifier: Apache-2.0 - original raw-font registration data. */
#include "native_gui_font_rom.h"
#include "native_gui_font_lifecycle.h"
#include "native_subsystems.h"
enum {
    RAW_FONT_COUNT = sizeof(native_gui_font_names)/sizeof(*native_gui_font_names),
    RAW_MBC_COUNT = 3
};
_Static_assert(RAW_FONT_COUNT==sizeof(native_gui_font_bitmaps)/sizeof(*native_gui_font_bitmaps)
               && RAW_MBC_COUNT<RAW_FONT_COUNT, "parallel raw font arrays");
_Static_assert(sizeof(((TextDevFont *)0)->name)==80 && sizeof(((TextLogFont *)0)->charset)==16,
               "SDK font name storage");

FONT_FN(native_gui_font_SetDefaultCharset)
unsigned native_gui_font_SetDefaultCharset(const unsigned char *charset)
{
    int index=0;
    while(index<native_gui_font_count &&
          native_gui_font_raw_records[index].charset_ops->is_this_charset(charset)!=1)
        ++index;
    if(index==native_gui_font_count)return 0;
    native_gui_font_system_logfont.sbc_devfont=native_gui_font_dev_records;
    if(index==0)native_gui_font_system_logfont.mbc_devfont=0;
    else native_gui_font_system_logfont.mbc_devfont=native_gui_font_dev_records+index;
    for(int i=0;i<index;++i){
        if(native_gui_font_raw_records[i].height==native_gui_font_raw_records[index].height){
            native_gui_font_system_logfont.sbc_devfont=native_gui_font_dev_records+i;
            break;
        }
    }
    return 1;
}

FONT_FN(native_gui_font_InitRawFonts)
unsigned native_gui_font_InitRawFonts(void)
{
    native_gui_font_count=RAW_FONT_COUNT;
    native_gui_font_raw_records=(TextRawFontInfo *)native_runtime_malloc(
        (unsigned)native_gui_font_count*sizeof(*native_gui_font_raw_records));
    native_gui_font_dev_records=(TextDevFont *)native_runtime_malloc(
        (unsigned)native_gui_font_count*sizeof(*native_gui_font_dev_records));
    if(!native_gui_font_raw_records || !native_gui_font_dev_records)return 0;
    for(int i=0;i<native_gui_font_count;++i){
        native_runtime_memset((unsigned)(native_gui_font_raw_records+i),0,sizeof(*native_gui_font_raw_records));
        native_runtime_memset((unsigned)(native_gui_font_dev_records+i),0,sizeof(*native_gui_font_dev_records));
    }
    for(int i=0;i<native_gui_font_count;++i){
        signed char name[sizeof(((TextDevFont *)0)->name)];
        signed char charset[sizeof(((TextLogFont *)0)->charset)];
        native_runtime_strcpy((unsigned)name,(unsigned)native_gui_font_names[i]);
        if(!native_gui_font_Charset(name,charset))goto fail;
        TextRawFontInfo *raw=native_gui_font_raw_records+i;
        raw->charset_ops=native_gui_font_FindCharset((const unsigned char *)charset);
        if(!raw->charset_ops)goto fail;
        raw->width=native_gui_font_NameWidth(name);
        if(raw->width==-1)goto fail;
        raw->height=native_gui_font_NameHeight(name);
        if(raw->height==-1)goto fail;
        raw->nr_chars=raw->charset_ops->nr_chars;
        raw->bitmap=native_gui_font_bitmaps[i];
        raw->bitmap_bytes=(unsigned)(((raw->width+7)>>3)*(unsigned)raw->height)*(unsigned)raw->nr_chars;
        TextDevFont *dev=native_gui_font_dev_records+i;
        native_runtime_strncpy((unsigned)dev->name,(unsigned)name,sizeof(dev->name)-1);
        dev->name[sizeof(dev->name)-1]=0;
        dev->font_ops=&native_gui_font_raw_ops;
        dev->charset_ops=raw->charset_ops;
        dev->data=raw;
    }
    for(int i=0;i<native_gui_font_count-RAW_MBC_COUNT;++i)
        native_gui_font_RegisterSBC(native_gui_font_dev_records+i);
    for(int i=native_gui_font_count-RAW_MBC_COUNT;i<native_gui_font_count;++i)
        native_gui_font_RegisterMBC(native_gui_font_dev_records+i);
    native_runtime_strcpy((unsigned)native_gui_font_system_logfont.type,BBK_FONT_NAME(rbf));
    native_runtime_strcpy((unsigned)native_gui_font_system_logfont.family,BBK_FONT_NAME(system));
    native_runtime_strcpy((unsigned)native_gui_font_system_logfont.charset,BBK_FONT_NAME(system));
    native_gui_font_system_logfont.style=0;native_gui_font_system_logfont.size=native_gui_font_raw_records[0].height;
    native_gui_font_SetDefaultCharset((const unsigned char*)BBK_FONT_NAME(charset));
    native_gui_text_font_file=native_fs_fopen((const char*)BBK_FONT_NAME(library),(const char*)BBK_FONT_NAME(rbf));
    native_runtime_printf((const char*)BBK_FONT_NAME(init_text));return 1;
fail:
    native_runtime_free((unsigned)native_gui_font_raw_records);native_runtime_free((unsigned)native_gui_font_dev_records);
    native_gui_font_raw_records=0;native_gui_font_dev_records=0;return 0;
}

/* Fixed uninitialized storage. Only existing GUI routines write it. */
__attribute__((used,aligned(4),section(".bss.native_gui_font_count")))
__typeof__(native_gui_font_count) native_gui_font_count;
_Static_assert(sizeof(native_gui_font_count)==4,"native_gui_font_count RAM extent");

/* Fixed uninitialized storage. Only existing GUI routines write it. */
__attribute__((used,aligned(4),section(".bss.native_gui_font_system_logfont")))
__typeof__(native_gui_font_system_logfont) native_gui_font_system_logfont;
_Static_assert(sizeof(native_gui_font_system_logfont)==72,"native_gui_font_system_logfont RAM extent");
