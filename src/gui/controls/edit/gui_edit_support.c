/* SPDX-License-Identifier: Apache-2.0 - original window/font/text support. */
#include "native_rom_tail_views.h"
#include "native_gui_edit_support.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
extern volatile int native_gui_main_metrics[32];
FN(native_gui_GetMaxFontWidth)
int native_gui_GetMaxFontWidth(int hdc)
{
    volatile DC *dc=hdc?(volatile DC*)hdc:&native_gui_screen_dc;
    TextLogFont *font=(TextLogFont*)D32(dc,BBK_DC_AT(font));
    TextDevFont *single=font->sbc_devfont,*multi=font->mbc_devfont;
    int single_width=single->font_ops->get_max_width(font,single);
    int multi_width=multi?multi->font_ops->get_max_width(font,multi):0;
    return multi_width>=single_width?multi_width:single_width;
}
FN(native_gui_text_TextOutLenAlias)
int native_gui_text_TextOutLenAlias(int dc,int x,int y,const signed char *text,int length)
{return native_gui_TextOutLen(dc,x,y,text,length);}
FN(native_gui_multiedit_MeasureLine)
int native_gui_multiedit_MeasureLine(int hdc,const unsigned char *text,int length,int max_extent,
                                   int *fit,int *positions,int *advances,TextExtent *extent)
{
    volatile DC *dc=hdc?(volatile DC*)hdc:&native_gui_screen_dc;
    TextLogFont *font=(TextLogFont*)D32(dc,BBK_DC_AT(font));
    TextDevFont *single=font->sbc_devfont,*multi=font->mbc_devfont;
    int single_height=single->font_ops->get_font_height(font,single);
    int single_advance=native_gui_text_CharAdvance(font,single,(const unsigned char*)BBK_ROM_MULTIEDIT(single_byte_probe),1,single_height);
    int multi_advance=0;
    if(multi){
        int multi_height=multi->font_ops->get_font_height(font,multi);
        multi_advance=native_gui_text_CharAdvance(font,multi,(const unsigned char*)BBK_ROM_MULTIEDIT(double_byte_probe),2,multi_height);
    }
    native_gui_text_StartString(font);
    extent->height=add32(add32(font->size,(int)D32(dc,BBK_DC_AT(above_extra))),(int)D32(dc,BBK_DC_AT(below_extra)));
    extent->width=0;
    int count=0,remaining=length;
    while(remaining){
        if(positions)positions[count]=sub32(length,remaining);
        if(advances)advances[count]=extent->width;
        unsigned character=*text;int bytes=1,width=single_advance;
        if((signed char)character>=0){
            if(character==9)width=8;
            else if(character<=31)width=0;
        }else{
            width=multi_advance;bytes=2;
            unsigned variant=native_gui_text_CharacterVariant(text)&255;
            if(variant==1)width=sub32(multi_advance,multi_advance>>31)>>1;
            else if(variant==2)width=(multi_advance<0?add32(multi_advance,3):multi_advance)>>2;
            if(remaining==1){bytes=1;width=0;}
        }
        width=add32(width,(int)D32(dc,BBK_DC_AT(character_extra)));
        if(add32(extent->width,width)>max_extent)break;
        count=add32(count,1);extent->width=add32(extent->width,width);
        remaining=sub32(remaining,bytes);text+=bytes;
    }
    *fit=count;return extent->width;
}
