/* SPDX-License-Identifier: Apache-2.0 */
#include "gui_lifecycle_internal.h"
#include "native_gui_number_errors.h"
#include "native_gui_metric_palette.h"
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
    if(overflow){native_runtime_errno=GUI_NUMBER_ERANGE;return ~0u;}
    return value*(unsigned)sign;
}
LIFE_FN(native_gui_lifecycle_InitElementColors)
unsigned native_gui_lifecycle_InitElementColors(void)
{
    for(unsigned i=0;i<GUI_PALETTE_TEXT_COUNT;++i){
        signed char text[16];
        native_runtime_strcpy((unsigned)text,native_gui_window_metric_palette[GUI_WINDOW_METRIC_COUNT+i]);
        unsigned rgb=native_runtime_strtoul(text,0,0);
        if(rgb>0xffffffu)return 0;
        unsigned pixel=native_gui_RGB2Pixel(0,(signed char)rgb,(signed char)(rgb>>8),(signed char)(rgb>>16));
        native_gui_element_colors[i]=pixel;
    }
    return 1;
}

/* Live RAM copy at 0x2380288. No second set of ROM initializers. */
__attribute__((used,aligned(4),section(".bss.native_gui_window_metric_palette")))
__typeof__(native_gui_window_metric_palette) native_gui_window_metric_palette;
_Static_assert(sizeof(native_gui_window_metric_palette)==268,"metric and color table");
_Static_assert(0x2380288+4*GUI_WINDOW_METRIC_COUNT==0x2380304,"metric entry 31 shares palette entry zero");
