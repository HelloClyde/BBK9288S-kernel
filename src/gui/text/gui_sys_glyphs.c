/* SPDX-License-Identifier: Apache-2.0
 * Direct monochrome glyph APIs. These draw into the caller's own packed
 * page, using the double-byte font for the common cell height.
 */
#include "native_gui_font_views.h"
#include "native_gui_extent.h"
#include "native_input_pixels.h"
#include "gui_sys_draw_point.h"
int native_gui_GetSysCharWidth(void);
int native_gui_GetSysCCharWidth(void);
_Static_assert(offsetof(TextFontOps,get_font_height)==16 &&
               offsetof(TextFontOps,get_char_bitmap)==40,"original font dispatch");

static inline int cell_width(const unsigned char *code,int height)
{
    return (signed char)native_gui_text_CharacterVariant(code) ? height>>1 : height;
}

static inline void glyph(volatile DC *dc,TextDevFont *device,const unsigned char *code,
                         int bytes,int width,int height,int x,int y,unsigned char *page)
{
    const unsigned char *bits=device->font_ops->get_char_bitmap((TextLogFont *)D32(dc,BBK_DC_AT(font)),
                                                                device,code,bytes);
    unsigned pitch=(unsigned)((int)((unsigned)width+7u)>>3);
    native_input_DrawMonoGlyph(page,(short)x,(short)y,bits,(short)width,(short)height,
                               (short)(pitch*(unsigned)height),0);
}

TEXT_FN(native_gui_SysAscii)
void native_gui_SysAscii(int hdc,int x,int y,unsigned char code,unsigned char *page)
{
    volatile DC *dc=screen_if_zero((volatile DC *)hdc);
    TextLogFont *font=(TextLogFont *)D32(dc,BBK_DC_AT(font));
    TextDevFont *single=font->sbc_devfont,*multi=font->mbc_devfont;
    int height=multi->font_ops->get_font_height(font,multi);
    sys_draw_point(dc,&x,&y);
    if(code<=128)glyph(dc,single,&code,1,height>>1,height,x,y,page);
}

TEXT_FN(native_gui_SysHz)
void native_gui_SysHz(int hdc,int x,int y,unsigned short code,unsigned char *page)
{
    volatile DC *dc=screen_if_zero((volatile DC *)hdc);
    TextLogFont *font=(TextLogFont *)D32(dc,BBK_DC_AT(font));
    TextDevFont *multi=font->mbc_devfont;
    int height=multi->font_ops->get_font_height(font,multi);
    sys_draw_point(dc,&x,&y);
    const unsigned char *text=(const unsigned char *)&code;
    if(*text>128)glyph(dc,multi,text,2,cell_width(text,height),height,x,y,page);
}

TEXT_FN(native_gui_SysPrintString)
void native_gui_SysPrintString(int hdc,int x,int y,unsigned char *text,unsigned char *page)
{
    volatile DC *dc=screen_if_zero((volatile DC *)hdc);
    TextLogFont *font=(TextLogFont *)D32(dc,BBK_DC_AT(font));
    TextDevFont *single=font->sbc_devfont,*multi=font->mbc_devfont;
    int height=multi->font_ops->get_font_height(font,multi);
    sys_draw_point(dc,&x,&y);
    while(*text){
        int pair=*text>128;
        int width=pair ? cell_width(text,height) : height>>1;
        int len=pair ? 2 : 1;
        glyph(dc,pair ? multi : single,text,len,width,height,x,y,page);
        text+=len;
        x=(int)((unsigned)x+(unsigned)width);
    }
}

/* Control codes 7..13 use the factory jump table at 020d3fe0. LF and VT
 * advance the vertical position without resetting the horizontal cursor.
 * This routine uses bit 7 as the lead test, including the byte 0x80. */
TEXT_FN(native_gui_GetHdcTabbedFontTextExtent)
void native_gui_GetHdcTabbedFontTextExtent(int hdc,const signed char *input,T_GUI_Extent *size)
{
    volatile DC *dc=screen_if_zero((volatile DC *)hdc);
    TextLogFont *font=(TextLogFont *)D32(dc,BBK_DC_AT(font));
    TextDevFont *single=font->sbc_devfont,*multi=font->mbc_devfont;
    int large=native_gui_font_NameWidth(multi->name);
    if(large==-1)large=native_gui_GetSysCCharWidth();
    int small=native_gui_font_NameWidth(single->name);
    if(small==-1)small=native_gui_GetSysCharWidth();
    size->cx=0;size->cy=0;
    unsigned x=0,y=0;
    for(const unsigned char *p=(const unsigned char *)input;*p;++p){
        switch(*p){
        case 7:continue;
        case 8:
            x-=(unsigned)small;
            if((int)x<0)x=0;
            continue;
        case 9:{
            int column=(int)native_runtime_map_divide(x,(unsigned)small);
            x+=(unsigned)(8-column%8)*(unsigned)small;
            break;
        }
        case 10:case 11:
            y+=2u*(unsigned)small;
            if((int)y>size->cy)size->cy=(int)y;
            continue;
        case 13:x=0;continue;
        default:
            if(*p&128){
                x+=(signed char)native_gui_text_CharacterVariant(p) ? (unsigned)small : (unsigned)large;
                ++p;
            }else x+=(unsigned)small;
        }
        if((int)x>size->cx)size->cx=(int)x;
    }
    size->cy=(int)((unsigned)size->cy+(unsigned)large);
}

/* The twelve-way table at 020cd1b8 selects size and two style flags.
 * Either style selects the alternate single-byte face. Both flags leave
 * the double-byte index unchanged. The original returns zero. */
TEXT_FN(native_gui_SetSysFont)
unsigned native_gui_SetSysFont(unsigned char index)
{
    if(!native_gui_text_font_file && index>=8 && index<12)index=4;
    unsigned size=index<4 ? 2 : index>=8 && index<12 ? 1 : 0;
    unsigned alternate=index<12 && (index&3u);
    unsigned base=(unsigned)bbk_device_fonts();
    volatile TextLogFont *current=&native_gui_font_system_logfont;
    current->sbc_devfont=(TextDevFont *)(base+(size+3*alternate)*sizeof(TextDevFont));
    current->mbc_devfont=(TextDevFont *)(base+(size+12)*sizeof(TextDevFont));
    return 0;
}
