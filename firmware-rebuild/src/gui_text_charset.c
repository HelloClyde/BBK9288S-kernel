/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_text_font.h"
TEXT_FN(native_gui_text_ISOCharLength)
int native_gui_text_ISOCharLength(const unsigned char *text,int bytes)
{return bytes>0 && text[0]!=0;}
TEXT_FN(native_gui_text_ISOCharOffset)
int native_gui_text_ISOCharOffset(const unsigned char *text){return text[0];}
TEXT_FN(native_gui_text_ISOCharCount)
int native_gui_text_ISOCharCount(const unsigned char *text,int bytes)
{(void)text;return bytes;}
TEXT_FN(native_gui_text_GB2312CharLength)
int native_gui_text_GB2312CharLength(const unsigned char *text,int bytes)
{
    if(bytes<=1 || text[0]==0)return 0;
    return (unsigned char)(text[0]+0x5fu)<=0x5du && text[1]>0xa0 && text[1]<=0xfe ? 2:0;
}
TEXT_FN(native_gui_text_GB2312CharOffset)
int native_gui_text_GB2312CharOffset(const unsigned char *text)
{return (int)(((unsigned)text[0]-0xa1u)*94u+(unsigned)text[1]-0xa1u);}
TEXT_FN(native_gui_text_DBCSCharCount)
int native_gui_text_DBCSCharCount(const unsigned char *text,int bytes)
{(void)text;return (int)(((unsigned)bytes>>1)|(bytes<0?0x80000000u:0));}
TEXT_FN(native_gui_text_GBKCharLength)
int native_gui_text_GBKCharLength(const unsigned char *text,int bytes)
{
    if(bytes<=1 || text[0]==0)return 0;
    return (unsigned char)(text[0]+0x7fu)<=0x7du && text[1]>0x3f && text[1]<=0xfe && text[1]!=0x7f ? 2:0;
}
TEXT_FN(native_gui_text_GBKCharOffset)
int native_gui_text_GBKCharOffset(const unsigned char *text)
{
    unsigned lead=text[0],trail=text[1];
    if((unsigned char)(lead+0x7fu)>0x7du || trail<=0x3f || trail>0xfe || trail==0x7f)return 0;
    return (int)((lead-0x81u)*190u+trail-(trail>=0x80?0x41u:0x40u));
}
TEXT_FN(native_gui_text_CharacterVariant)
unsigned native_gui_text_CharacterVariant(const unsigned char *text)
{
    unsigned code=((unsigned)text[0]<<8)|text[1],trail=text[1];
    if(code==44273)return 2;
    if((unsigned short)(code+21855u)<=30)return 1;
    if((unsigned short)(code+21791u)<=210 && trail>160)return 1;
    if((unsigned short)(code+21568u)<=7)return 1;
    if((unsigned short)(code+21555u)<=10)return 1;
    if((unsigned short)(code+21540u)<=487 && trail>160)return 1;
    if((unsigned short)(code+20533u)<=39)return 1;
    if((unsigned short)(code+23466u)<=6)return 1;
    if((unsigned short)(code+23448u)<=9)return 1;
    if((unsigned short)(code+23436u)<=15)return 1;
    return (unsigned short)(code+23412u)<=5;
}
