/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_font_views.h"
#include "native_gui_extent.h"
_Static_assert(offsetof(TextDevFont,charset_ops)==92 &&
               offsetof(TextCharsetOps,len_first_char)==20 &&
               offsetof(TextCharsetOps,is_this_charset)==32 &&
               offsetof(TextCharsetOps,len_first_substr)==36 &&
               offsetof(TextCharsetOps,get_next_word)==40 &&
               offsetof(TextCharsetOps,pos_first_char)==44 &&
               offsetof(TextFontOps,get_font_height)==16,"stock text dispatch");
_Static_assert(sizeof(T_GUI_WordInfo)==12 && offsetof(T_GUI_WordInfo,nr_delimiters)==8,
               "SDK word record");

TEXT_FN(native_gui_DoesSupportCharset)
unsigned native_gui_DoesSupportCharset(const signed char *name)
{
    for(int i=0;i<bbk_registered_font_count();++i){
        TextRawFontInfo *records=bbk_raw_fonts();
        if(!records[i].charset_ops->is_this_charset((const unsigned char *)name))return 1;
    }
    return 0;
}

TEXT_FN(native_gui_GetFirstMCharLen)
int native_gui_GetFirstMCharLen(TextLogFont *font,const signed char *input,int length)
{
    const unsigned char *text=(const unsigned char *)input;
    TextDevFont *single=font->sbc_devfont,*multi=font->mbc_devfont;
    int n=multi ? multi->charset_ops->len_first_char(text,length) : 0;
    return n ? n : single->charset_ops->len_first_char(text,length);
}

TEXT_FN(native_gui_GetFirstWord)
int native_gui_GetFirstWord(TextLogFont *font,const signed char *input,int length,T_GUI_WordInfo *word)
{
    const unsigned char *text=(const unsigned char *)input;
    TextDevFont *device=font->sbc_devfont,*multi=font->mbc_devfont;
    if(multi){
        int offset=multi->charset_ops->pos_first_char(text,length);
        if(!offset){
            device=multi;
            length=multi->charset_ops->len_first_substr(text,length);
        }else if(offset>0)length=offset;
    }
    device->charset_ops->get_next_word(text,length,word);
    return (int)((unsigned)word->len+(unsigned)word->nr_delimiters);
}

TEXT_FN(native_gui_GetTextMCharInfo)
int native_gui_GetTextMCharInfo(TextLogFont *font,const signed char *input,int length,int *positions)
{
    TextDevFont *single=font->sbc_devfont,*multi=font->mbc_devfont;
    const unsigned char *text=(const unsigned char *)input;
    unsigned count=0;
    int remain=length;
    while(remain){
        int n=multi ? multi->charset_ops->len_first_char(text,remain) : 0;
        /* 02027ccc writes offsets only in the multibyte branch.
         * The fallback counts the character but leaves its slot untouched. */
        if(n){
            if(positions)positions[count]=(int)((unsigned)length-(unsigned)remain);
        }else{
            n=single->charset_ops->len_first_char(text,remain);
            if(!n)continue;
        }
        ++count;
        remain=(int)((unsigned)remain-(unsigned)n);
        text+=n;
    }
    return (int)count;
}

TEXT_FN(native_gui_GetTextExtentPoint)
int native_gui_GetTextExtentPoint(int hdc,const signed char *input,int length,int maximum,
                                  int *fit,int *positions,int *widths,T_GUI_Extent *size)
{
    volatile DC *dc=screen_if_zero((volatile DC *)hdc);
    TextLogFont *font=(TextLogFont *)D32(dc,BBK_DC_AT(font));
    TextDevFont *single=font->sbc_devfont,*multi=font->mbc_devfont;
    int single_height=single->font_ops->get_font_height(font,single);
    int multi_height=multi ? multi->font_ops->get_font_height(font,multi) : 0;
    native_gui_text_StartString(font);
    unsigned height=(unsigned)font->size+D32(dc,BBK_DC_AT(above_extra));
    size->cy=(int)(height+D32(dc,BBK_DC_AT(below_extra)));
    size->cx=0;
    int remain=length;
    const unsigned char *text=(const unsigned char *)input;
    unsigned count=0;
    while(remain){
        /* The rejected character still gets its pre-advance position. */
        if(positions)positions[count]=(int)((unsigned)length-(unsigned)remain);
        if(widths)widths[count]=size->cx;
        int n=multi ? multi->charset_ops->len_first_char(text,remain) : 0;
        TextDevFont *device=multi;
        int h=multi_height;
        if(!n){
            n=single->charset_ops->len_first_char(text,remain);
            if(!n)break;
            device=single;
            h=single_height;
        }
        unsigned advance=(unsigned)native_gui_text_CharAdvance(font,device,text,n,h);
        advance+=D32(dc,BBK_DC_AT(character_extra));
        if((int)(advance+(unsigned)size->cx)>maximum)break;
        ++count;
        size->cx=(int)(advance+(unsigned)size->cx);
        remain=(int)((unsigned)remain-(unsigned)n);
        text+=n;
    }
    *fit=(int)count;
    return size->cx;
}
