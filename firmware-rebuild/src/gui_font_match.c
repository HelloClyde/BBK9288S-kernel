/* SPDX-License-Identifier: Apache-2.0 - ordered SBC/MBC matching. */
#include "native_gui_font_lifecycle.h"
static TextDevFont *match_font(TextLogFont *font,int mbc)
{
    int count=mbc?native_gui_font_mbc_count:native_gui_font_sbc_count;
    unsigned char *flags=(unsigned char*)native_runtime_malloc((unsigned)count);
    if(!flags)return 0;
    TextCharsetOps *requested=native_gui_font_FindCharset((const unsigned char*)font->charset);
    if(mbc && requested->bytes_maxlen_char<=1)return 0; /* Original early-return allocation remains owned. */
    signed char charset[16],family[16],candidate_charset[16];
    if(!mbc && requested->bytes_maxlen_char>1)native_gui_font_Charset(native_gui_font_default_sbc->name,charset);
    else native_runtime_strcpy((unsigned)charset,(unsigned)font->charset);
    TextDevFont *head=mbc?native_gui_font_mbc_head:native_gui_font_sbc_head;
    unsigned index=0;
    for(TextDevFont *p=head;p;p=mbc?p->mbc_next:p->sbc_next,++index){
        flags[index]=0;unsigned type=native_gui_font_Type(font->type);
        if(type==0xffff || type==native_gui_font_NameType(p->name))flags[index]|=1;
        native_gui_font_Family(p->name,family);
        if(!native_runtime_strcmp((unsigned)family,(unsigned)font->family))flags[index]|=2;
        native_gui_font_Charset(p->name,candidate_charset);
        native_gui_font_FindCharset((const unsigned char*)candidate_charset);
        native_gui_font_FindCharset((const unsigned char*)charset);
        /* Both native matchers overwrite the first lookup result with the
         * second immediately before CMP R0,R4 (3217A/3233E). Thus the equality
         * branch is unconditional; preserve its calls and accepted bit. */
        flags[index]|=4;
    }
    TextDevFont *chosen=0;int error=256;TextDevFont *p=head;
    for(int i=0;i<count;++i,p=mbc?p->mbc_next:p->sbc_next){
        if((flags[i]&1) && (flags[i]&6)==6){
            int size=p->font_ops->get_font_size(font,p,font->size);
            int difference=native_gui_font_Abs((int)((unsigned)font->size-(unsigned)size));
            if(error>difference){error=difference;chosen=p;}
        }
    }
    if(!chosen){error=256;p=head;
        for(int i=0;i<count;++i,p=mbc?p->mbc_next:p->sbc_next)if(flags[i]&4){
            int size=p->font_ops->get_font_size(font,p,font->size);
            int difference=native_gui_font_Abs((int)((unsigned)font->size-(unsigned)size));
            if(error>difference){error=difference;chosen=p;}
        }
    }
    native_runtime_free((unsigned)flags);return chosen;
}
FONT_FN(native_gui_font_MatchSBC)
TextDevFont *native_gui_font_MatchSBC(TextLogFont *font){return match_font(font,0);}
FONT_FN(native_gui_font_MatchMBC)
TextDevFont *native_gui_font_MatchMBC(TextLogFont *font){return match_font(font,1);}
FONT_FN(native_gui_font_RegisterSBC)
unsigned native_gui_font_RegisterSBC(TextDevFont *font)
{
    if(!native_gui_font_sbc_head)native_gui_font_sbc_head=font;
    else{TextDevFont *p=native_gui_font_sbc_head;while(p->sbc_next)p=p->sbc_next;p->sbc_next=font;}
    font->sbc_next=0;font->style=native_gui_font_ParseNameStyle(font->name);return ++native_gui_font_sbc_count;
}
FONT_FN(native_gui_font_RegisterMBC)
unsigned native_gui_font_RegisterMBC(TextDevFont *font)
{
    if(!native_gui_font_mbc_head)native_gui_font_mbc_head=font;
    else{TextDevFont *p=native_gui_font_mbc_head;while(p->mbc_next)p=p->mbc_next;p->mbc_next=font;}
    font->mbc_next=0;font->style=native_gui_font_ParseNameStyle(font->name);return ++native_gui_font_mbc_count;
}
