/* SPDX-License-Identifier: Apache-2.0
 * Original binary64 elementary operations. Keep integer transport and
 * operation order so that rounding takes place in the firmware routines.
 */
#include "native_runtime_soft.h"
#define MATH_API(n) __attribute__((used,noinline,section(".c_" #n)))
#define ADD native_soft_double_add
#define SUB native_soft_double_sub
#define MUL native_soft_double_mul
#define DIV native_soft_double_div
#define FROM_INT native_soft_int_to_double
#define ONE 0x3ff0000000000000ULL
#define HALF 0x3fe0000000000000ULL
#define SIGN 0x8000000000000000ULL
#define INF 0x7ff0000000000000ULL
#define QNAN 0x7ff8000000000000ULL
extern volatile unsigned native_runtime_errno;
extern sf_u64 native_runtime_Modf(sf_u64,volatile sf_u32 *);

/* 02097d4c treats denormals as exponent field zero without normalizing
 * the fraction. Keep the original behavior even for infinities. */
MATH_API(native_runtime_Frexp)
sf_u64 native_runtime_Frexp(sf_u64 x,volatile int *exponent)
{
    sf_u32 high=x>>32;
    if(!((high&0x7fffffffu)|(sf_u32)x)){
        *exponent=0;
        return x;
    }
    *exponent=(int)((high>>20)&2047)-1022;
    return sf_join64((sf_u32)x,(high&0x800fffffu)|0x3fe00000u);
}

MATH_API(native_runtime_Ldexp)
sf_u64 native_runtime_Ldexp(sf_u64 x,int scale)
{
    sf_u32 high=x>>32;
    int adjusted=(short)(((high>>20)&2047u)+(sf_u32)scale);
    if(scale>2046 || adjusted>2046){
        native_runtime_errno=34;
        return high>>31 ? SIGN|INF : INF;
    }
    if(adjusted<=0){
        /* The original converts through int and masks bit 31. */
        int bits=(int)((sf_u32)native_soft_double_to_int(x)&0x80000000u);
        sf_u64 raw=FROM_INT(bits);
        return bits<0 ? ADD(raw,0x41f0000000000000ULL) : raw;
    }
    return sf_join64((sf_u32)x,(high&0x800fffffu)|((sf_u32)adjusted<<20));
}

MATH_API(native_runtime_Floor)
sf_u64 native_runtime_Floor(sf_u64 x)
{
    volatile sf_u32 pair[2];
    sf_u64 fraction=native_runtime_Modf(x&~SIGN,pair);
    sf_u32 lo=pair[0],hi=pair[1];
    sf_u64 whole=sf_join64(lo,hi);
    if((sf_u32)(x>>32)>>31){
        if(native_soft_double_compare_wrapper_1(fraction,0))whole=ADD(whole,ONE);
        whole|=SIGN;
    }
    return whole;
}

/* Reduce x to an integer multiple of ln(2) plus a centered fraction. */
MATH_API(native_runtime_Exp)
sf_u64 native_runtime_Exp(sf_u64 x)
{
    sf_u32 hi=x>>32,mag=hi&0x7fffffffu;
    if(!(mag|(sf_u32)x))return ONE;
    if(mag>0x40863000u || (mag==0x40863000u && (sf_u32)x)){
        if(hi>>31)return 0;
        native_runtime_errno=34;
        return INF;
    }
    sf_u64 scaled=MUL(x,0x3ff71547652b82feULL);
    int power=native_soft_double_to_int(native_runtime_Floor(scaled));
    sf_u64 t=SUB(SUB(scaled,FROM_INT(power)),HALF);
    sf_u64 u=MUL(t,t);
    sf_u64 p=ADD(MUL(u,0x3f97a5c8556e17b5ULL),0x403433ba9313ec1bULL);
    p=MUL(ADD(MUL(p,u),0x4097a7a08fee69b8ULL),t);
    sf_u64 q=ADD(MUL(ADD(u,0x406d25e50f5d12a8ULL),u),0x40b110362f874ca5ULL);
    sf_u64 top=ADD(q,p);
    sf_u64 ratio=DIV(top,SUB(q,p));
    return native_runtime_Ldexp(MUL(ratio,0x3ff6a09e667f3bcdULL),power);
}

MATH_API(native_runtime_Log)
sf_u64 native_runtime_Log(sf_u64 x)
{
    sf_u32 high=x>>32,low=x;
    if((high>>31) || high>0x7ff00000u || (high==0x7ff00000u && low)){
        native_runtime_errno=33;
        return QNAN;
    }
    if(high==0x7ff00000u){
        native_runtime_errno=34;
        return INF;
    }
    if(!high){
        sf_u64 as_unsigned=FROM_INT((int)low);
        if(low>>31)as_unsigned=ADD(as_unsigned,0x41f0000000000000ULL);
        if(!native_soft_double_compare_wrapper_0(as_unsigned,0)){
            native_runtime_errno=34;
            return SIGN|INF;
        }
    }
    volatile int e;
    sf_u64 f=native_runtime_Frexp(x,&e);
    sf_u32 hi=f>>32;
    if((int)hi<0x3ff6a09e || (hi==0x3ff6a09e && (sf_u32)f<=0x667f3bccu)){
        f=ADD(f,f);
        --e;
    }
    sf_u64 numerator=SUB(f,ONE);
    sf_u64 t=DIV(numerator,ADD(f,ONE));
    sf_u64 u=MUL(t,t);
    sf_u64 p=ADD(MUL(u,0xc03253ef500dfe4aULL),0x40575db08c526aeeULL);
    p=ADD(MUL(p,u),0xc0568b2e25efd645ULL);
    sf_u64 q=ADD(MUL(ADD(u,0xc034bbc5dcdb3e86ULL),u),0x404ee16a98f7c5c0ULL);
    q=ADD(MUL(q,u),0xc0468b2e25efd64bULL);
    sf_u64 fraction=MUL(DIV(p,q),t);
    return ADD(fraction,MUL(FROM_INT(e),0x3fe62e42fefa39efULL));
}

static inline sf_u64 half_power(int even_exponent)
{
    unsigned count=(unsigned)even_exponent>>1;
    unsigned value=1;
    while(count>8){value<<=8;count-=8;}
    return FROM_INT((int)(value<<count));
}

MATH_API(native_runtime_Sqrt)
sf_u64 native_runtime_Sqrt(sf_u64 x)
{
    sf_u32 hi=x>>32;
    if(!((hi&0x7fffffffu)|(sf_u32)x))return 0;
    if(hi>>31){
        native_runtime_errno=33;
        return QNAN;
    }
    volatile int e;
    sf_u64 m=native_runtime_Frexp(x,&e);
    if(e&1){m=ADD(m,m);--e;}
    sf_u64 y=MUL(ADD(m,ONE),HALF);
    if(e>=0){
        while(e>50){y=MUL(y,0x4180000000000000ULL);e-=50;}
        y=MUL(y,half_power(e));
    }else{
        while(e< -50){y=MUL(y,0x3e60000000000000ULL);e+=50;}
        y=DIV(y,half_power(-e));
    }
    for(int step=0;step<6;++step)y=MUL(ADD(DIV(x,y),y),HALF);
    return y;
}
