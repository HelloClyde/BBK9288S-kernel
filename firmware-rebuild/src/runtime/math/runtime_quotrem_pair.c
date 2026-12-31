/* SPDX-License-Identifier: Apache-2.0 - native compiler div/rem record. */
#include "native_runtime_integer.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
extern volatile unsigned native_runtime_errno;
FN(native_runtime_QuotRemPair)
unsigned long long native_runtime_QuotRemPair(int numerator,int denominator)
{
    unsigned quotient=0,remainder=0;
    if(!denominator)native_runtime_errno=33;
    else{
        unsigned magnitude=numerator<0?0u-(unsigned)numerator:(unsigned)numerator;
        unsigned divisor=denominator<0?0u-(unsigned)denominator:(unsigned)denominator;
        quotient=native_runtime_map_divide(magnitude,divisor);
        remainder=native_runtime_signed_remainder(magnitude,divisor);
        if((numerator<0 && denominator>0)||(numerator>0 && denominator<0))quotient=0u-quotient;
        if(numerator<0)remainder=0u-remainder;
    }
    return ((unsigned long long)quotient<<32)|remainder;
}
