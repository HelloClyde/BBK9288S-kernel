/* SPDX-License-Identifier: Apache-2.0 - logical font ownership and selection. */
#include "native_gui_core_resources.h"
#include "native_gui_font_lifecycle.h"
FONT_FN(native_gui_font_Create)
TextLogFont *native_gui_font_Create(const signed char *type,const signed char *family,const signed char *charset,unsigned style,int size,int rotation)
{
    if(style==~0u || !native_gui_font_FindCharset((const unsigned char*)charset))return 0;
    TextLogFont *font=(TextLogFont*)native_runtime_malloc(72);if(!font)return 0;
    font->style=style;
    if(type){native_runtime_strncpy((unsigned)font->type,(unsigned)type,15);font->type[15]=0;}
    else native_runtime_strcpy((unsigned)font->type,GUI_FONT_KEY(all));
    native_runtime_strncpy((unsigned)font->family,(unsigned)family,15);font->family[15]=0;
    native_runtime_strncpy((unsigned)font->charset,(unsigned)charset,15);font->charset[15]=0;
    font->size=size>256?256:size<4?4:size;font->rotation=rotation;
    TextDevFont *sbc=native_gui_font_MatchSBC(font);
    if(!sbc){native_runtime_free((unsigned)font);return 0;}
    TextDevFont *mbc=native_gui_font_MatchMBC(font);font->sbc_devfont=sbc;font->mbc_devfont=mbc;
    signed char family_name[16];native_gui_font_Family((mbc?mbc:sbc)->name,family_name);
    native_runtime_strncpy((unsigned)font->family,(unsigned)family_name,15);
    if(mbc)font->family[15]=0;else font->charset[15]=0;
    native_runtime_strncpy((unsigned)font->charset,(unsigned)(mbc?mbc:sbc)->charset_ops->name,15);font->charset[15]=0;
    font->size=sbc->font_ops->get_font_height(font,sbc);
    if(mbc){int height=mbc->font_ops->get_font_height(font,mbc);if(height>font->size)font->size=height;}
    int sbc_descent=sbc->font_ops->get_font_descent(font,sbc);
    int mbc_descent=mbc?mbc->font_ops->get_font_descent(font,mbc):0;
    font->size=(int)((unsigned)font->size+(unsigned)native_gui_font_Abs((int)((unsigned)sbc_descent-(unsigned)mbc_descent)));
    return font;
}
FONT_FN(native_gui_CreateLogFontIndirect)
TextLogFont *native_gui_CreateLogFontIndirect(TextLogFont *font)
{return native_gui_font_Create(font->type,font->family,font->charset,(unsigned)font->style,font->size,font->rotation);}
FONT_FN(native_gui_CreateLogFont)
TextLogFont *native_gui_CreateLogFont(const signed char *type,const signed char *family,const signed char *charset,signed char weight,signed char slant,signed char width,signed char spacing,signed char underline,signed char struckout,int size,int rotation)
{
    signed char style[6]={weight,slant,width,spacing,underline,struckout};
    unsigned bits=native_gui_font_ParseStyle(style);
    if(bits==~0u)return 0;
    return native_gui_font_Create(type,family,charset,bits,size,rotation);
}
FONT_FN(native_gui_DestroyLogFont)
void native_gui_DestroyLogFont(TextLogFont *font){native_runtime_free((unsigned)font);}
FONT_FN(native_gui_SetHdcFont)
TextLogFont *native_gui_SetHdcFont(int hdc,unsigned char requested_type)
{
    if(!hdc)return 0;
    volatile unsigned char entry_index=requested_type;
    int size=16,bold=0,italic=0;unsigned char index=entry_index;
    if(!native_gui_text_font_file && (unsigned)(index-8u)<=3u)index=4;
    native_gui_font_last_type=index;
    if(index<=11){size=index<4?12:index<8?16:24;bold=(index&1)!=0;italic=(index&2)!=0;}
    signed char charset[16],family[16];
    native_runtime_strcpy((unsigned)charset,GUI_HDC_FONT(charset));native_runtime_strcpy((unsigned)family,GUI_HDC_FONT(regular));
    if(bold && italic)native_runtime_strcpy((unsigned)family,GUI_HDC_FONT(ibold));
    else if(bold)native_runtime_strcpy((unsigned)family,GUI_HDC_FONT(bold));
    else if(italic)native_runtime_strcpy((unsigned)family,GUI_HDC_FONT(italic));
    native_gui_font_last_hdc_font=native_gui_CreateLogFont((const signed char*)GUI_HDC_FONT(rbf),family,charset,*(const signed char*)GUI_HDC_FONT(read),*(const signed char*)GUI_HDC_FONT(read),'n','c','n','n',size,0);
    native_gui_SelectFont(hdc,native_gui_font_last_hdc_font);return native_gui_font_last_hdc_font;
}
