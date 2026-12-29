/* SPDX-License-Identifier: Apache-2.0
 * Factory double sine/cosine rational approximation. All binary64 operands
 * are transported as low and high words through the stock soft primitives. */
#include "native_runtime_soft.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
extern volatile unsigned native_runtime_errno;

/* The variable count on S1C33 only shifts at most eight places. */
static sf_u32 shift_mask(sf_u32 mask,unsigned bits)
{
    while(bits>8){mask>>=8;bits-=8;}
    return mask>>bits;
}

/* Native frames are word aligned. Using a u64 pointer here can make
 * Clang address the upper stack word with OR 4 instead of ADD 4. */
static inline void set_whole(volatile sf_u32 *pair,sf_u64 raw)
{
    pair[0]=(sf_u32)raw;
    pair[1]=(sf_u32)(raw>>32);
}
static inline sf_u64 read_whole(volatile sf_u32 *pair)
{
    sf_u32 lo=pair[0];
    return sf_join64(lo,pair[1]);
}

FN(native_runtime_Modf)
sf_u64 native_runtime_Modf(sf_u64 value,volatile sf_u32 *integral)
{
    const sf_u64 quiet_nan=0x7ff8000000000000ULL;
    set_whole(integral,quiet_nan);
    sf_u32 magnitude=(sf_u32)(value>>32)|0x80000000u;
    if(magnitude>0xfff00000u || (magnitude==0xfff00000u && (sf_u32)value)){
        native_runtime_errno=33;
        return quiet_nan;
    }
    if(magnitude==0xfff00000u){
        native_runtime_errno=34;
        set_whole(integral,value);
        return 0;
    }
    int sign=1;
    if(native_soft_double_compare_wrapper_4(value,0)<0){
        value=native_soft_double_neg(value);
        sign=-1;
    }else if(!native_soft_double_compare_wrapper_0(value,0)){
        set_whole(integral,0);
        return 0;
    }
    int exponent=(int)((sf_u32)(value>>32)>>20 & 2047u)-1023;
    sf_u64 whole=0;
    if(exponent>51){
        whole=value;
        value=0;
    }else if(exponent>=0){
        sf_u32 hi=(sf_u32)(value>>32),lo=(sf_u32)value;
        if(exponent<=20){
            hi&=~shift_mask(0xfffffu,(unsigned)exponent);
            lo=0;
        }else{
            lo&=~shift_mask(0xffffffffu,(unsigned)(exponent-20));
        }
        whole=sf_join64(lo,hi);
        value=native_soft_double_sub(value,whole);
    }
    if(native_soft_double_compare_wrapper_0(whole,0))
        set_whole(integral,native_soft_double_mul(native_soft_int_to_double(sign),whole));
    else set_whole(integral,0);
    if(native_soft_double_compare_wrapper_0(value,0))
        value=native_soft_double_mul(native_soft_int_to_double(sign),value);
    return value;
}

static sf_u64 circular_series(sf_u64 absolute,int quadrant)
{
    sf_u64 a=native_soft_double_mul(absolute,0x3fe45f306dc9c883ULL);
    sf_u64 phase;
    /* 020988c8 converts the same flags at 020988d4 to the JRGT predicate.
     * Both stock callers take its inverse JRLE to their short path. */
    if(native_soft_double_compare_wrapper_5(a,0x40dfff0000000000ULL)){
        volatile sf_u32 pair[2];
        phase=native_runtime_Modf(a,pair);
        sf_u64 whole=read_whole(pair);
        a=native_soft_double_add(whole,native_soft_int_to_double(quadrant));
        native_runtime_Modf(native_soft_double_mul(a,0x3fd0000000000000ULL),pair);
        whole=read_whole(pair);
        sf_u64 turns=native_soft_double_mul(whole,0x4010000000000000ULL);
        quadrant=native_soft_double_to_int(native_soft_double_sub(a,turns));
    }else{
        int n=native_soft_double_to_int(a);
        phase=native_soft_double_sub(a,native_soft_int_to_double(n));
        quadrant=(int)(((unsigned)quadrant+(unsigned)n)&3u);
    }
    if(quadrant&1)phase=native_soft_double_sub(0x3ff0000000000000ULL,phase);
    if(quadrant>1)phase^=0x8000000000000000ULL;

    sf_u64 z=native_soft_double_mul(phase,phase);
    sf_u64 p=native_soft_double_mul(z,0x4006766e389bfdc9ULL);
    p=native_soft_double_add(p,0xc06dbb7f9641f5ccULL);
    p=native_soft_double_mul(p,z);
    p=native_soft_double_add(p,0x40bb9822d63b0d8dULL);
    p=native_soft_double_mul(p,z);
    p=native_soft_double_add(p,0xc0f2b2a6a674eb6aULL);
    p=native_soft_double_mul(p,z);
    p=native_soft_double_add(p,0x41095e7d792deaa3ULL);
    p=native_soft_double_mul(p,phase);
    sf_u64 q=native_soft_double_add(z,0x405b3ffce76ea98bULL);
    q=native_soft_double_mul(q,z);
    q=native_soft_double_add(q,0x40b613afd1d16135ULL);
    q=native_soft_double_mul(q,z);
    q=native_soft_double_add(q,0x4100268555027c9aULL);
    return native_soft_double_div(p,q);
}

FN(native_runtime_Cos)
sf_u64 native_runtime_Cos(sf_u64 value)
{
    return circular_series(value&0x7fffffffffffffffULL,1);
}

FN(native_runtime_Sin)
sf_u64 native_runtime_Sin(sf_u64 value)
{
    int quadrant=(sf_u32)(value>>32)&0x80000000u ? 2 : 0;
    return circular_series(value&0x7fffffffffffffffULL,quadrant);
}
