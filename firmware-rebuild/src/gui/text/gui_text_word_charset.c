/* SPDX-License-Identifier: Apache-2.0 - original word segmentation callbacks. */
#include "native_gui_text_font.h"

TEXT_FN(native_gui_text_ISOSubstring)
int native_gui_text_ISOSubstring(const unsigned char *text,int bytes)
{(void)text;return bytes;}

TEXT_FN(native_gui_text_ISOPosition)
int native_gui_text_ISOPosition(const unsigned char *text,int bytes)
{(void)text;(void)bytes;return 0;}

TEXT_FN(native_gui_text_ISONextWord)
const unsigned char *native_gui_text_ISONextWord(const unsigned char *text,int bytes,T_GUI_WordInfo *word)
{
    if(!bytes)return 0;
    word->len=0;word->delimiter=0;word->nr_delimiters=0;
    /* At 02031bf0 the ROM skips length growth after the first
     * delimiter. It still scans ahead for another equal delimiter
     * until the byte limit or a different separator is reached. */
    for(int at=0;at<bytes;at=add32(at,1)){
        unsigned char character=text[at];
        if(character==9 || character==10 || character==13 || character==32){
            if(word->delimiter && word->delimiter!=character)break;
            word->delimiter=character;
            word->nr_delimiters=add32(word->nr_delimiters,1);
        }else if(!word->delimiter)word->len=add32(at,1);
    }
    return text+add32(word->len,word->nr_delimiters);
}

TEXT_FN(native_gui_text_DBCSNextWord)
const unsigned char *native_gui_text_DBCSNextWord(const unsigned char *text,int bytes,T_GUI_WordInfo *word)
{
    if(!bytes)return 0;
    word->len=2;word->delimiter=0;word->nr_delimiters=0;
    return text+2;
}

static int pair_is_GB2312(const unsigned char *text)
{return (unsigned char)(text[0]+0x5fu)<=0x5du && text[1]>0xa0 && text[1]<=0xfe;}
static int pair_is_GBK(const unsigned char *text)
{return (unsigned char)(text[0]+0x7fu)<=0x7du && text[1]>0x3f && text[1]<=0xfe && text[1]!=0x7f;}

TEXT_FN(native_gui_text_GB2312Substring)
int native_gui_text_GB2312Substring(const unsigned char *text,int bytes)
{
    int at=0;
    while(at<bytes && sub32(bytes,at)>1 && text[at] && pair_is_GB2312(text+at))at=add32(at,2);
    return at;
}
TEXT_FN(native_gui_text_GB2312Position)
int native_gui_text_GB2312Position(const unsigned char *text,int bytes)
{
    int at=0;
    while(bytes>1 && text[at]){
        if(pair_is_GB2312(text+at))return at;
        bytes=sub32(bytes,1);at=add32(at,1);
    }
    return -1;
}
TEXT_FN(native_gui_text_GBKSubstring)
int native_gui_text_GBKSubstring(const unsigned char *text,int bytes)
{
    int at=0;
    while(at<bytes && sub32(bytes,at)>1 && text[at] && pair_is_GBK(text+at))at=add32(at,2);
    return at;
}
TEXT_FN(native_gui_text_GBKPosition)
int native_gui_text_GBKPosition(const unsigned char *text,int bytes)
{
    int at=0;
    while(bytes>1 && text[at]){
        if(pair_is_GBK(text+at))return at;
        bytes=sub32(bytes,1);at=add32(at,1);
    }
    return -1;
}
