/* SPDX-License-Identifier: Apache-2.0 - actual runtime helpers used by font names. */
#include "native_gui_font_lifecycle.h"
#include "native_gui_number_errors.h"
FONT_FN(native_gui_font_Abs)
int native_gui_font_Abs(int n){return n<0?(int)(0u-(unsigned)n):n;}
FONT_FN(native_gui_font_Strtol)
int native_gui_font_Strtol(const signed char *input,signed char **end,int base)
{
    const signed char *s=input;while(*s==' ')++s;
    if((unsigned)base>36u){if(end)*end=(signed char*)input;return 0;}
    if(!*s){if(end)*end=(signed char*)input;return 0;}
    int sign=1;if(*s=='-'){sign=-1;++s;}else if(*s=='+')++s;
    if(!base || base==16){
        if(s[0]=='0' && native_runtime_toupper((unsigned)(int)s[1])=='X'){base=16;s+=2;}
        else if(!base)base=s[0]=='0'?8:10;
    }
    const signed char *digits=s;unsigned value=0,overflow=0;
    unsigned cutoff=native_runtime_signed_divide(~0u,(unsigned)base);
    unsigned cutlim=native_runtime_unsigned_remainder(~0u,(unsigned)base);
    while(*s){
        int digit;
        if(native_format_digit_character((unsigned)(int)*s))digit=*s-'0';
        else if(native_runtime_isalpha((unsigned)(int)*s))digit=(int)native_runtime_toupper((unsigned)(int)*s)-'7';
        else break;
        if(digit>=base)break;
        if(value>cutoff || (value==cutoff && (unsigned)digit>cutlim))overflow=1;
        else value=value*(unsigned)base+(unsigned)digit;
        ++s;
    }
    if(s==digits){if(end)*end=(signed char*)input;return 0;}
    if(end)*end=(signed char*)s;
    /* The magnitude of INT_MIN exceeds INT_MAX by one. Preserve
     * overflow detected while accumulating the unsigned digits. */
    unsigned limit=sign<0 ? 0x80000000u : 0x7fffffffu;
    if(value>limit)overflow=1;
    if(overflow){native_runtime_errno=GUI_NUMBER_ERANGE;return sign==-1?(int)0x80000000u:0x7fffffff;}
    return (int)(value*(unsigned)sign);
}
FONT_FN(native_gui_font_Atoi)
int native_gui_font_Atoi(const signed char *s){return native_gui_font_Strtol(s,0,10);}
