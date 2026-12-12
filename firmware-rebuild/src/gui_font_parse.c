/* SPDX-License-Identifier: Apache-2.0 - factory font names and style fields. */
#include "native_gui_font_lifecycle.h"
FONT_FN(native_gui_font_ParseStyle)
unsigned native_gui_font_ParseStyle(const signed char *s)
{
    unsigned style=0;
    if(s[0]=='b')style|=2;else if(s[0]!='r')return ~0u;
    if(s[1]=='i')style|=0x100;else if(s[1]=='*')style|=0xf00;else if(s[1]!='r')return ~0u;
    if(s[2]=='*')style|=0xf000;else if(s[2]!='n')return ~0u;
    if(s[3]=='*')style|=0xf0000;else if(s[3]!='c')return ~0u;
    if(s[4]=='u')style|=0x100000;else if(s[4]=='*')style|=0xf00000;else if(s[4]!='n')return ~0u;
    if(s[5]=='s')style|=0x1000000;else if(s[5]=='*')style|=0xf000000;else if(s[5]!='n')return ~0u;
    return style;
}
FONT_FN(native_gui_font_Type)
unsigned native_gui_font_Type(const signed char *s)
{
    if(!native_runtime_strcmp((unsigned)s,0x209b228))return 1;
    if(!native_runtime_strcmp((unsigned)s,0x209b22c))return 2;
    native_runtime_strcmp((unsigned)s,0x209b230);return 0xffff;
}
FONT_FN(native_gui_font_NameType)
unsigned native_gui_font_NameType(const signed char *s)
{
    signed char type[16];unsigned i=0;
    while(s[i] && s[i]!='-'){type[i]=s[i];++i;}
    if(!s[i])return 0xffff;
    type[i]=0;return native_gui_font_Type(type);
}
FONT_FN(native_gui_font_Family)
int native_gui_font_Family(const signed char *s,signed char *out)
{
    s=(const signed char*)native_runtime_strchr((unsigned)s,'-');
    if(!s)return 0;++s;if(!*s)return 0;
    unsigned n=0;while(s[n] && n<=15){if(s[n]=='-'){out[n]=0;break;}out[n]=s[n];++n;}
    return 1;
}
FONT_FN(native_gui_font_ParseNameStyle)
unsigned native_gui_font_ParseNameStyle(const signed char *s)
{
    for(unsigned i=0;i<2;++i){s=(const signed char*)native_runtime_strchr((unsigned)s,'-');if(!s || !*++s)return ~0u;}
    return native_gui_font_ParseStyle(s);
}
FONT_FN(native_gui_font_Charset)
int native_gui_font_Charset(const signed char *s,signed char *out)
{
    for(unsigned i=0;i<5;++i){s=(const signed char*)native_runtime_strchr((unsigned)s,'-');if(!s || !*++s)return 0;}
    const signed char *comma=(const signed char*)native_runtime_strchr((unsigned)s,',');
    if(!comma){native_runtime_strncpy((unsigned)out,(unsigned)s,15);out[15]=0;}
    else{unsigned n=(unsigned)comma-(unsigned)s;native_runtime_strncpy((unsigned)out,(unsigned)s,n);out[n]=0;}
    return 1;
}
FONT_FN(native_gui_font_CompatibleCharset)
int native_gui_font_CompatibleCharset(const signed char *s,signed char *out)
{
    for(unsigned i=0;i<5;++i){s=(const signed char*)native_runtime_strchr((unsigned)s,'-');if(!s || !*++s)return 0;}
    s=(const signed char*)native_runtime_strchr((unsigned)s,',');if(!s || !*++s)return 0;
    native_runtime_strncpy((unsigned)out,(unsigned)s,15);out[15]=0;return 1;
}
static int name_dimension(const signed char *s,unsigned delimiters)
{
    for(unsigned i=0;i<delimiters;++i){s=(const signed char*)native_runtime_strchr((unsigned)s,'-');if(!s || !*++s)return -1;}
    signed char value[16];unsigned n=0;
    while(s[n] && s[n]!='-'){value[n]=s[n];++n;}
    if(!s[n])return -1;value[n]=0;return native_gui_font_Atoi(value);
}
FONT_FN(native_gui_font_NameWidth)
int native_gui_font_NameWidth(const signed char *s){return name_dimension(s,3);}
FONT_FN(native_gui_font_NameHeight)
int native_gui_font_NameHeight(const signed char *s){return name_dimension(s,4);}
static void upper_charset(const unsigned char *s,signed char *out)
{unsigned n=0;while(s[n] && n<=15){out[n]=(signed char)native_runtime_toupper(s[n]);++n;}out[n]=0;}
FONT_FN(native_gui_font_ISOMatches)
unsigned native_gui_font_ISOMatches(const unsigned char *s)
{
    signed char name[17];upper_charset(s,name);
    if(!native_runtime_strstr((unsigned)name,0x209b1f4))return 0;
    return native_runtime_strstr((unsigned)name,0x209b1f8) || native_runtime_strstr((unsigned)name,0x209b200)?1u:0u;
}
FONT_FN(native_gui_font_GBKMatches)
unsigned native_gui_font_GBKMatches(const unsigned char *s)
{signed char name[17];upper_charset(s,name);return native_runtime_strstr((unsigned)name,0x209b224)?1u:0u;}
FONT_FN(native_gui_font_FindCharset)
TextCharsetOps *native_gui_font_FindCharset(const unsigned char *s)
{for(unsigned i=0;i<2;++i)if(native_gui_font_charsets[i]->is_this_charset(s)==1)return native_gui_font_charsets[i];return 0;}
