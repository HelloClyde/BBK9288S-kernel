/* SPDX-License-Identifier: Apache-2.0
 * Ellipse degree-angle normalization and the stock quarter-wave lookup.
 * These paths use binary32 results even though the ROM table is binary64. */
#include "native_rom_tail_views.h"
#include "native_runtime_soft.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#include "native_runtime_integer.h"

static sf_u64 quarter_wave(unsigned degree)
{
    const volatile sf_u32 *pair=(const volatile sf_u32 *)(BBK_ROM_DRAW(sine_0_through_48)+(degree<<3));
    sf_u32 lo=pair[0];
    return sf_join64(lo,pair[1]);
}

FN(native_gui_NormalizeEllipseAngles)
void native_gui_NormalizeEllipseAngles(volatile int *start,volatile int *sweep)
{
    if((unsigned)*sweep+360u>720u){
        *start=0;
        *sweep=0;
        return;
    }
    int delta=*sweep;
    int angle=*start;
    int end=(int)((unsigned)delta+(unsigned)angle);
    *sweep=end;
    /* The native JRGE consumes the preceding addition's signed flags.
     * Comparing before addition also preserves that test on overflow. */
    if(angle<(int)(0u-(unsigned)delta)){
        *sweep=*start;
        *start=end;
        volatile int b=*sweep;
        if(b<0){do b+=360;while(b<0);*sweep=b;}
    }
    volatile int a=*start;
    if(a<0){do a+=360;while(a<0);*start=a;}
    *start=(int)native_runtime_signed_remainder((unsigned)*start,360);
    *sweep=(int)native_runtime_signed_remainder((unsigned)*sweep,360);
}

FN(native_gui_DegreeSin)
sf_u32 native_gui_DegreeSin(int value)
{
    volatile int angle=value;
    while(angle<0)angle+=360;
    while(angle>360)angle-=360;
    if((unsigned)angle<=90u)return native_soft_double_to_float(quarter_wave((unsigned)angle));
    if((unsigned)angle<=180u)return native_soft_double_to_float(quarter_wave(180u-(unsigned)angle));
    if((unsigned)angle<=360u)return native_soft_float_neg(native_gui_DegreeSin(angle-180));
    return 0xc2c80000u;
}

FN(native_gui_DegreeCos)
sf_u32 native_gui_DegreeCos(int value)
{
    volatile int angle=value;
    while(angle>360)angle-=360;
    /* The original flips a negative argument only after the reduction.
     * Inputs below -360 therefore reach the -100.0f error result. */
    unsigned a=angle<0?0u-(unsigned)angle:(unsigned)angle;
    if(a<=90u)return native_soft_double_to_float(quarter_wave(90u-a));
    if(a<=180u)return native_soft_double_to_float(native_soft_double_neg(quarter_wave(a-90u)));
    if(a<=360u)return native_soft_float_neg(native_gui_DegreeCos((int)(a-180u)));
    return 0xc2c80000u;
}

FN(native_gui_DegreeTan)
sf_u32 native_gui_DegreeTan(int angle)
{
    sf_u32 sine=native_gui_DegreeSin(angle);
    sf_u32 cosine=native_gui_DegreeCos(angle);
    return native_soft_float_div(sine,cosine);
}
