/* SPDX-License-Identifier: Apache-2.0 - original raw-font registration data. */
#include "native_gui_font_lifecycle.h"
#include "native_subsystems.h"
FONT_FN(native_gui_font_SetDefaultCharset)
unsigned native_gui_font_SetDefaultCharset(const unsigned char *charset)
{
    int index=0;while(index<native_gui_font_count && native_gui_font_raw_records[index].charset_ops->is_this_charset(charset)!=1)++index;
    if(index==native_gui_font_count)return 0;
    native_gui_font_default_sbc=native_gui_font_dev_records;
    if(index==0)native_gui_font_default_mbc=0;
    else native_gui_font_default_mbc=native_gui_font_dev_records+index;
    for(int i=0;i<index;++i)if(native_gui_font_raw_records[i].height==native_gui_font_raw_records[index].height){native_gui_font_default_sbc=native_gui_font_dev_records+i;break;}
    return 1;
}
FONT_FN(native_gui_font_InitRawFonts)
unsigned native_gui_font_InitRawFonts(void)
{
    native_gui_font_count=15;
    native_gui_font_raw_records=(TextRawFontInfo*)native_runtime_malloc((unsigned)native_gui_font_count*24u);
    native_gui_font_dev_records=(TextDevFont*)native_runtime_malloc((unsigned)native_gui_font_count*108u);
    if(!native_gui_font_raw_records || !native_gui_font_dev_records)return 0;
    for(int i=0;i<native_gui_font_count;++i){native_runtime_memset((unsigned)(native_gui_font_raw_records+i),0,24);native_runtime_memset((unsigned)(native_gui_font_dev_records+i),0,108);}
    for(int i=0;i<native_gui_font_count;++i){
        signed char name[80],charset[16];native_runtime_strcpy((unsigned)name,(unsigned)native_gui_font_names[i]);
        if(!native_gui_font_Charset(name,charset))goto fail;
        TextRawFontInfo *raw=native_gui_font_raw_records+i;
        raw->charset_ops=native_gui_font_FindCharset((const unsigned char*)charset);if(!raw->charset_ops)goto fail;
        raw->width=native_gui_font_NameWidth(name);if(raw->width==-1)goto fail;
        raw->height=native_gui_font_NameHeight(name);if(raw->height==-1)goto fail;
        raw->nr_chars=raw->charset_ops->nr_chars;raw->bitmap=native_gui_font_bitmaps[i];
        raw->bitmap_bytes=(unsigned)(((raw->width+7)>>3)*(unsigned)raw->height)*(unsigned)raw->nr_chars;
        TextDevFont *dev=native_gui_font_dev_records+i;
        native_runtime_strncpy((unsigned)dev->name,(unsigned)name,79);dev->name[79]=0;
        dev->font_ops=&native_gui_font_raw_ops;dev->charset_ops=raw->charset_ops;dev->data=raw;
    }
    for(int i=0;i<native_gui_font_count-3;++i)native_gui_font_RegisterSBC(native_gui_font_dev_records+i);
    for(int i=native_gui_font_count-3;i<native_gui_font_count;++i)native_gui_font_RegisterMBC(native_gui_font_dev_records+i);
    native_runtime_strcpy((unsigned)native_gui_font_system_logfont.type,0x20cd164);
    native_runtime_strcpy((unsigned)native_gui_font_system_logfont.family,0x20cd168);
    native_runtime_strcpy((unsigned)native_gui_font_system_logfont.charset,0x20cd168);
    native_gui_font_system_logfont.style=0;native_gui_font_system_logfont.size=native_gui_font_raw_records[0].height;
    native_gui_font_SetDefaultCharset((const unsigned char*)0x20cd170);
    native_gui_text_font_file=native_fs_fopen((const char*)0x20cd174,(const char*)0x20cd164);
    native_gui_font_backend_printf((const char*)0x20cd190);return 1;
fail:
    native_runtime_free((unsigned)native_gui_font_raw_records);native_runtime_free((unsigned)native_gui_font_dev_records);
    native_gui_font_raw_records=0;native_gui_font_dev_records=0;return 0;
}
