/* SPDX-License-Identifier: Apache-2.0
 * Factory binary64 power function. The arguments and results are binary64
 * register words. All arithmetic uses the firmware's soft-float routines.
 */
#include "native_runtime_soft.h"
#define FN(name) __attribute__((used,noinline,section(".c_" #name)))
extern volatile unsigned native_runtime_errno;
sf_u64 native_runtime_Log(sf_u64);
sf_u64 native_runtime_Exp(sf_u64);
sf_u64 native_runtime_Ldexp(sf_u64,int);

#define ONE 0x3ff0000000000000ULL
#define MINUS_ONE 0xbff0000000000000ULL
#define POS_INFINITY 0x7ff0000000000000ULL
#define NEG_INFINITY 0xfff0000000000000ULL
#define QUIET_NAN 0x7ff8000000000000ULL

/* Keep register shifts within the native eight-place limit. */
static sf_u32 pow_mask(sf_u32 bits,unsigned count)
{
    while(count>8){bits>>=8;count-=8;}
    return bits>>count;
}

/* Truncate the exponent and classify its integer part. The output code
 * is -1 for odd, +1 for even and 0 for magnitudes below one. */
FN(native_runtime_PowIntegerPart)
sf_u64 native_runtime_PowIntegerPart(sf_u64 value,volatile int *parity)
{
    sf_u32 lo=(sf_u32)value,hi=(sf_u32)(value>>32);
    int exponent=(int)((hi>>20)&2047)-1023;
    if(exponent<0){
        *parity=0;
        return 0;
    }
    int odd;
    if(exponent<=20){
        hi&=~pow_mask(0xfffffu,(unsigned)exponent);
        lo=0;
        odd=exponent==0 || (hi&pow_mask(0xfffffu,(unsigned)exponent-1))!=0;
    }else if(exponent<=51){
        lo&=~pow_mask(0xffffffffu,(unsigned)exponent-20);
        odd=(lo&pow_mask(0xffffffffu,(unsigned)exponent-21))!=0;
    }else{
        odd=exponent==52 && (lo&1);
    }
    *parity=odd?-1:1;
    return sf_join64(lo,hi);
}

/* Split the magnitude into a mantissa near one and a binary exponent.
 * Unlike Frexp, this helper normalizes about sqrt(1/2). */
FN(native_runtime_PowMantissa)
sf_u64 native_runtime_PowMantissa(sf_u64 value,volatile int *exponent)
{
    sf_u32 lo=(sf_u32)value,hi=(sf_u32)(value>>32);
    *exponent=(int)((hi>>20)&2047);
    hi&=0xfffffu;
    if(!*exponent){
        if(!hi){
            hi=lo;
            lo=0;
            *exponent=-32;
        }
        /* With both words zero the factory never leaves normalization.
         * The ordinary +0 base is handled separately by Pow. */
        if(!hi && !lo)for(;;){}
        if(hi<=0xfffffu){
            sf_u32 e=(sf_u32)*exponent;
            do{
                hi=(hi<<1)|(lo>>31);
                lo<<=1;
                --e;
            }while(hi<=0xfffffu);
            *exponent=(int)e;
        }
        if(hi>0x1fffffu){
            sf_u32 e=(sf_u32)*exponent;
            do{
                lo=(lo>>1)|(hi<<31);
                hi>>=1;
                ++e;
            }while(hi>0x1fffffu);
            *exponent=(int)e;
        }
        hi&=0xfffffu;
        *exponent+=1;
    }
    sf_u64 fraction=sf_join64(lo,hi|0x3fe00000u);
    *exponent-=1022;
    if(native_soft_double_compare_wrapper_4(fraction,0x3fe6a09e667f3bcdULL)<0){
        fraction=native_soft_double_add(fraction,fraction);
        *exponent-=1;
    }
    return fraction;
}

static int pow_nan(sf_u64 value)
{
    sf_u32 magnitude=(sf_u32)(value>>32)&0x7fffffffu;
    return magnitude>0x7ff00000u || (magnitude==0x7ff00000u && (sf_u32)value);
}

static sf_u64 pow_domain(void)
{
    native_runtime_errno=33;
    return QUIET_NAN;
}

static sf_u64 pow_range(int negative)
{
    native_runtime_errno=34;
    return negative?NEG_INFINITY:POS_INFINITY;
}

FN(native_runtime_Pow)
sf_u64 native_runtime_Pow(sf_u64 x,sf_u64 y)
{
    int parity;
    if(pow_nan(x) || pow_nan(y))return pow_domain();

    if(x==POS_INFINITY || x==NEG_INFINITY){
        if(y==POS_INFINITY)return x==POS_INFINITY?pow_range(0):pow_domain();
        if(y==NEG_INFINITY)return 0;
        if(x==NEG_INFINITY){
            sf_u64 whole=native_runtime_PowIntegerPart(y,&parity);
            if(native_soft_double_compare_wrapper_1(whole,y))return pow_domain();
        }
        if(native_soft_double_compare_wrapper_2(y,0)>0)
            return pow_range(x==NEG_INFINITY && parity!=1);
        if(native_soft_double_compare_wrapper_4(y,0)<0)return 0;
        return ONE;
    }
    if(y==POS_INFINITY){
        if(native_soft_double_compare_wrapper_5(x,MINUS_ONE)<=0)return pow_domain();
        if(native_soft_double_compare_wrapper_2(x,ONE)>0)return pow_range(0);
        return native_soft_double_compare_wrapper_1(x,ONE)?0:ONE;
    }
    if(y==NEG_INFINITY){
        if(native_soft_double_compare_wrapper_4(x,MINUS_ONE)<0 ||
           native_soft_double_compare_wrapper_2(x,ONE)>0)return 0;
        if(native_soft_double_compare_wrapper_3(x,MINUS_ONE)>=0 &&
           native_soft_double_compare_wrapper_4(x,0)<0)return pow_domain();
        if(native_soft_double_compare_wrapper_3(x,0)<0 ||
           native_soft_double_compare_wrapper_4(x,ONE)>=0)return ONE;
        return pow_range(0);
    }

    /* The stock comparators distinguish the two zero encodings. */
    if(!native_soft_double_compare_wrapper_0(x,0))
        return native_soft_double_compare_wrapper_5(y,0)>0?0:pow_domain();
    if(!native_soft_double_compare_wrapper_0(x,ONE))return ONE;
    int sign=1;
    if(native_soft_double_compare_wrapper_2(x,0)<=0){
        sf_u64 whole=native_runtime_PowIntegerPart(y,&parity);
        if(native_soft_double_compare_wrapper_1(whole,y))return pow_domain();
        x=native_soft_double_neg(x);
        sign=parity;
    }
    if(!native_soft_double_compare_wrapper_0(y,0))return ONE;

    sf_u64 result;
    if(native_soft_double_compare_wrapper_2(y,0x4089000000000000ULL)>0 ||
       native_soft_double_compare_wrapper_4(y,0xc089000000000000ULL)<0){
        sf_u64 logarithm=native_runtime_Log(x);
        result=native_runtime_Exp(native_soft_double_mul(y,logarithm));
        if((sf_u32)(result>>32)>0x7ff00000u)return pow_range(sign==-1);
    }else{
        int exponent;
        sf_u64 mantissa=native_runtime_PowMantissa(x,&exponent);
        sf_u64 scale=0,correction=0;
        if(native_soft_double_compare_wrapper_1(native_soft_int_to_double(exponent),0)){
            sf_u64 power=native_soft_double_mul(y,native_soft_int_to_double(exponent));
            scale=native_runtime_PowIntegerPart(power,&parity);
            power=native_soft_double_mul(y,native_soft_int_to_double(exponent));
            sf_u64 rest=native_soft_double_sub(power,scale);
            correction=native_soft_double_mul(rest,0x3fe62e42fefa39efULL);
        }

        sf_u64 factor=ONE;
        if(native_soft_double_compare_wrapper_1(mantissa,ONE)){
            int n=(short)native_soft_double_to_int(y);
            sf_u64 part=native_soft_double_sub(y,native_soft_int_to_double(n));
            if(native_soft_double_compare_wrapper_1(part,0)){
                sf_u64 logarithm=native_runtime_Log(mantissa);
                sf_u64 term=native_soft_double_mul(part,logarithm);
                correction=native_soft_double_add(correction,term);
            }
            if(n<0)n=(short)-n;
            while(n){
                if(n&1)factor=native_soft_double_mul(factor,mantissa);
                n>>=1;
                mantissa=native_soft_double_mul(mantissa,mantissa);
            }
            if(native_soft_double_compare_wrapper_4(y,0)<0)
                factor=native_soft_double_div(ONE,factor);
        }
        factor=native_soft_double_mul(factor,native_runtime_Exp(correction));
        result=native_runtime_Ldexp(factor,native_soft_double_to_int(scale));
        /* 02095c88 reverses the exceptional sign test of the large-y path. */
        if((sf_u32)(result>>32)>0x7ff00000u)return pow_range(sign!=-1);
    }
    return native_soft_double_mul(native_soft_int_to_double(sign),result);
}

