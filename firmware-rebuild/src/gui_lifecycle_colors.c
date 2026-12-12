/* SPDX-License-Identifier: Apache-2.0 */
#include "gui_lifecycle_internal.h"
LIFE_FN(native_runtime_strtoul)
unsigned native_runtime_strtoul(const signed char *input,signed char **end,int base)
{
    const signed char *s=input;while(*s==' ')++s;
    if((unsigned)base>36u || !*s){if(end)*end=(signed char*)input;return 0;}
    int sign=1;if(*s=='-'){sign=-1;++s;}else if(*s=='+')++s;
    if(!base || base==16){
        if(s[0]=='0' && native_runtime_toupper((int)s[1])=='X'){base=16;s+=2;}
        else if(!base)base=s[0]=='0'?8:10;
    }
    const signed char *digits=s;unsigned value=0,overflow=0;
    unsigned cutoff=native_runtime_signed_divide(~0u,(unsigned)base);
    unsigned cutlim=native_runtime_unsigned_remainder(~0u,(unsigned)base);
    while(*s){
        int digit;
        if(native_format_digit_character((unsigned)(int)*s))digit=*s-'0';
        else if(native_runtime_isalpha((unsigned)(int)*s))digit=native_runtime_toupper((int)*s)-'7';
        else break;
        if(digit>=base)break;
        if(value>cutoff || (value==cutoff && (unsigned)digit>cutlim))overflow=1;
        else value=value*(unsigned)base+(unsigned)digit;
        ++s;
    }
    if(s==digits){if(end)*end=(signed char*)input;return 0;}
    if(end)*end=(signed char*)s;
    if(overflow){LIFE_WORD(0x2268278)=34;return ~0u;}
    return value*(unsigned)sign;
}
LIFE_FN(native_gui_lifecycle_InitElementColors)
unsigned native_gui_lifecycle_InitElementColors(void)
{
    for(unsigned i=0;i<36;++i){
        signed char text[16];
        native_runtime_strcpy((unsigned)text,LIFE_WORD(0x2380304+i*4));
        unsigned rgb=native_runtime_strtoul(text,0,0);
        if(rgb>0xffffffu)return 0;
        unsigned pixel=native_gui_RGB2Pixel(0,(signed char)rgb,(signed char)(rgb>>8),(signed char)(rgb>>16));
        LIFE_WORD(0x2292f68+i*4)=pixel;
    }
    return 1;
}
