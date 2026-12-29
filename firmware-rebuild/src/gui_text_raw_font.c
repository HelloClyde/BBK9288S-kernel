/* SPDX-License-Identifier: Apache-2.0 - factory raw bitmap font operations. */
#include "native_gui_text_font.h"
#include "native_gui_rom_data.h"
extern const struct GuiRawFonts native_gui_rom_raw_fonts;
extern const struct GuiGbkFont native_gui_rom_gbk_font;
#include "native_subsystems.h"
#define INFO(font) ((TextRawFontInfo*)(font)->data)
TEXT_FN(native_gui_text_RawCharWidth)
int native_gui_text_RawCharWidth(TextLogFont *logfont,TextDevFont *font,const unsigned char *text,int bytes)
{
    (void)logfont;(void)bytes;
    return INFO(font)->width>>(native_gui_text_CharacterVariant(text)&31u);
}
TEXT_FN(native_gui_text_RawStringWidth)
int native_gui_text_RawStringWidth(TextLogFont *logfont,TextDevFont *font,const unsigned char *text,int bytes,int extra)
{
    (void)logfont;int count=font->charset_ops->nr_chars_in_str(text,bytes);
    return (int)(((unsigned)extra+(unsigned)INFO(font)->width)*(unsigned)count);
}
TEXT_FN(native_gui_text_RawWidth)
int native_gui_text_RawWidth(TextLogFont *logfont,TextDevFont *font)
{(void)logfont;return INFO(font)->width;}
TEXT_FN(native_gui_text_RawHeight)
int native_gui_text_RawHeight(TextLogFont *logfont,TextDevFont *font)
{(void)logfont;return INFO(font)->height;}
TEXT_FN(native_gui_text_RawSize)
int native_gui_text_RawSize(TextLogFont *logfont,TextDevFont *font,int expected)
{(void)logfont;(void)expected;return INFO(font)->height;}
TEXT_FN(native_gui_text_RawDescent)
int native_gui_text_RawDescent(TextLogFont *logfont,TextDevFont *font)
{(void)logfont;(void)font;return 0;}
TEXT_FN(native_gui_text_RawBitmapSize)
unsigned native_gui_text_RawBitmapSize(TextLogFont *logfont,TextDevFont *font,const unsigned char *text,int bytes)
{
    (void)logfont;(void)text;(void)bytes;
    return (unsigned)((INFO(font)->width+7)>>3)*(unsigned)INFO(font)->height;
}
TEXT_FN(native_gui_text_RawMaxBitmapSize)
unsigned native_gui_text_RawMaxBitmapSize(TextLogFont *logfont,TextDevFont *font)
{
    (void)logfont;
    return (unsigned)((INFO(font)->width+7)>>3)*(unsigned)INFO(font)->height;
}
TEXT_FN(native_gui_text_RawBitmap)
const void *native_gui_text_RawBitmap(TextLogFont *logfont,TextDevFont *font,const unsigned char *text,int bytes)
{
    (void)logfont;(void)bytes;
    unsigned variant=native_gui_text_CharacterVariant(text)&255u;
    unsigned lead=text[0],trail=text[1];
    int index=font->charset_ops->char_offset(text);
    TextRawFontInfo *info=INFO(font);
    /* The original compares glyph index with total bitmap bytes. */
    if(index>=(int)info->bitmap_bytes)index=font->charset_ops->char_offset((const unsigned char*)font->charset_ops->def_char);
    unsigned size=(unsigned)((info->width+7)>>3)*(unsigned)info->height;
    const signed char *charset=font->charset_ops->name;
    if(charset[0]!='G'||charset[1]!='B'||charset[2]!='K')
        return (const void*)((unsigned)info->bitmap+(unsigned)index*size);
    native_runtime_memset((unsigned)native_gui_text_glyph_buffer,0,size);
    if(size==24){
        const volatile unsigned char *source=0;
        if((unsigned char)(lead+0x50u)<=0x47u && trail>0xa0 && trail<=0xfe)
            source=native_gui_rom_raw_fonts.letter_12x12[(unsigned short)((lead-0xb0u)*94u+trail-0xa1u)];
        else if((unsigned char)(lead+0x5fu)<=8 && trail>0xa0 && trail<=0xfe)
            source=native_gui_rom_raw_fonts.symbol_12x12[(unsigned short)((lead-0xa1u)*94u+trail-0xa1u)];
        if(source){native_runtime_memcpy((unsigned)native_gui_text_glyph_buffer,(unsigned)source,size);return (const void*)native_gui_text_glyph_buffer;}
        if(!native_gui_text_font_file)return (const void*)native_gui_text_glyph_buffer;
        unsigned actual=native_fs_abs_read((void*)native_gui_text_glyph_buffer,(unsigned)index*size+0x1a84b0u,size,native_gui_text_font_file);
        if(actual!=size)native_runtime_memset((unsigned)native_gui_text_glyph_buffer,0xaa,size);
        else if(variant){
            for(unsigned i=0,j=0;i<=23;i+=2,++j)native_gui_text_variant_buffer[j]=native_gui_text_glyph_buffer[i];
            return (const void*)native_gui_text_variant_buffer;
        }
    }else if(size==32){
        const volatile unsigned char *source=((const volatile unsigned char *)&native_gui_rom_gbk_font.glyph)+(unsigned)index*size;
        if(!variant)native_runtime_memcpy((unsigned)native_gui_text_glyph_buffer,(unsigned)source,size);
        else for(unsigned i=0,j=0;i<=31;i+=2,++j)native_gui_text_glyph_buffer[j]=source[i];
    }else if(size==72 && native_gui_text_font_file){
        unsigned actual=native_fs_abs_read((void*)native_gui_text_glyph_buffer,(unsigned)index*size,size,native_gui_text_font_file);
        if(actual!=size)native_runtime_memset((unsigned)native_gui_text_glyph_buffer,0xaa,size);
        else if(variant==2){
            for(unsigned i=0,j=0;i<=71;i+=3,++j)native_gui_text_variant_buffer[j]=native_gui_text_glyph_buffer[i];
            return (const void*)native_gui_text_variant_buffer;
        }else if(variant==1){
            for(unsigned i=0,j=0;i<=71;i+=3,j+=2){native_gui_text_variant_buffer[j]=native_gui_text_glyph_buffer[i];native_gui_text_variant_buffer[j+1]=native_gui_text_glyph_buffer[i+1];}
            return (const void*)native_gui_text_variant_buffer;
        }
    }
    return (const void*)native_gui_text_glyph_buffer;
}

/* Only the extents consumed by the stock 12, 16 and 24 pixel fonts.
 * A 24x24 glyph uses 24 rows of 3 bytes. Its compact variant retains
 * at most the first two bytes per row. The unclaimed gaps before the
 * next two objects are not part of these C arrays. */
enum { GUI_RAW_ROWS=24, GUI_RAW_PITCH=3, GUI_COMPACT_PITCH=2 };
__attribute__((used,aligned(4),section(".bss.native_gui_text_glyph_buffer")))
volatile unsigned char native_gui_text_glyph_buffer[GUI_RAW_ROWS*GUI_RAW_PITCH];
__attribute__((used,aligned(4),section(".bss.native_gui_text_variant_buffer")))
volatile unsigned char native_gui_text_variant_buffer[GUI_RAW_ROWS*GUI_COMPACT_PITCH];
_Static_assert(sizeof(native_gui_text_glyph_buffer)==72,"raw glyph bytes");
_Static_assert(sizeof(native_gui_text_variant_buffer)==48,"compact glyph bytes");
