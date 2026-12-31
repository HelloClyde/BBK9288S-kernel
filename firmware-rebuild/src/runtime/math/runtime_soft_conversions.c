/* SPDX-License-Identifier: Apache-2.0 - raw factory conversion policy. */
#include "native_runtime_soft.h"
#include "native_runtime_flags.h"
static __attribute__((always_inline)) inline unsigned leading_zeroes(sf_u32 x)
{ unsigned n=0;while(!(x&0x80000000u)){x<<=1;++n;}return n; }
SF_BODY(native_soft_int_to_float)
{
    sf_u32 input=f->r6,sign=input&0x80000000u,magnitude=sign?0u-input:input;
    if(!magnitude){f->r4=0;return;}
    unsigned leading=leading_zeroes(magnitude),exponent=31-leading;
    f->r4=sign|((exponent+127)<<23)|((magnitude<<leading)>>8&0x7fffffu);
}
SF_BODY(native_soft_int_to_double)
{
    sf_u32 input=f->r6,sign=input&0x80000000u,magnitude=sign?0u-input:input;
    if(!magnitude){f->r4=0;f->r5=0;return;}
    unsigned exponent=31-leading_zeroes(magnitude);sf_u32 fraction,low;
    if(exponent<=20){fraction=(magnitude<<(20-exponent))&0xfffffu;low=0;}
    else{fraction=(magnitude>>(exponent-20))&0xfffffu;low=magnitude<<(52-exponent);}
    f->r4=low;f->r5=sign|((exponent+1023)<<20)|fraction;
}
SF_BODY(native_soft_float_to_double)
{
    sf_u32 value=f->r6,sign=value&0x80000000u;
    value&=0x7fffffffu;f->r6=value;
    if(!value){f->r4=0;f->r5=sign;return;}
    unsigned exponent=value>>23;
    if(exponent==255){f->r4=0;f->r5=sign|0x7ff00000u;return;}
    sf_u32 fraction=value&0x7fffffu;f->r6=fraction;
    if(exponent){f->r4=fraction<<29;f->r5=sign|((exponent+896)<<20)|(fraction>>3);return;}
    unsigned leading=leading_zeroes(fraction);sf_u32 high,low;
    if(leading<11){high=(fraction>>(11-leading))&0xfffffu;low=fraction<<(21+leading);}
    else{unsigned count=leading-11;high=(fraction<<count)&0xfffffu;low=0;while(count>8)count-=8;f->r7=count;}
    f->r4=low;f->r5=sign|((905-leading)<<20)|high;
}
SF_BODY(native_soft_float_to_int)
{
    sf_u32 input=f->r6,sign=input>>31;unsigned exponent=(input>>23)&255;
    if(exponent<127){f->r4=0;f->psr=c33_psr_sub(f->psr,exponent,127);return;}
    if(exponent>=159){f->r4=sign?0x80000000u:0x7fffffffu;f->psr&=~C33_PSR_NZVC;return;}
    sf_u32 magnitude=(input&0x7fffffu)|0x800000u;
    if(exponent<=150)magnitude>>=150-exponent;else magnitude<<=exponent-150;
    f->r4=sign?0u-magnitude:magnitude;
    f->psr=sign?c33_psr_add(f->psr,~magnitude,1):(f->psr&~C33_PSR_NZVC)|C33_PSR_Z;
}
SF_BODY(native_soft_double_to_int)
{
    sf_u32 low=f->r6,high=f->r7,sign=high>>31;unsigned exponent=(high>>20)&2047;
    if(exponent<1023){f->r4=0;f->psr=c33_psr_sub(f->psr,exponent,1023);return;}
    if(exponent>=1055){f->r4=sign?0x80000000u:0x7fffffffu;f->psr&=~C33_PSR_NZVC;return;}
    sf_u32 magnitude=(high&0xfffffu)|0x100000u;
    if(exponent<=1043)magnitude>>=1043-exponent;
    else{unsigned count=exponent-1043;magnitude=(magnitude<<count)|(low>>(32-count));f->r6=low<<count;}
    f->r4=sign?0u-magnitude:magnitude;
    f->psr=sign?c33_psr_add(f->psr,~magnitude,1):(f->psr&~C33_PSR_NZVC)|C33_PSR_Z;
}
SF_BODY(native_soft_double_to_float)
{
    sf_u32 low=f->r6,high=f->r7,sign=high&0x80000000u;
    unsigned exponent=(high>>20)&2047;sf_u32 result,flags=f->psr;
    if(exponent<=872){result=0;flags=c33_psr_sub(flags,exponent,872);}
    else if(exponent>=1151){result=0x7f800000u;flags=c33_psr_sub(flags,exponent,1151);}
    else{
        high&=0xfffffu;
        if(exponent>896){
            unsigned e=exponent-896;low=sf_rotl32(low,3);high=(high<<3)|(low&7)|(e<<23);f->r6=low;flags=c33_psr_sub(flags,exponent,896);
        }else{
            high|=0x100000u;
            if(exponent<=894){
                unsigned count=894-exponent;high>>=count;while(count>8)count-=8;
                flags=c33_psr_sub(flags,count,8);
            }else{
                unsigned count=exponent-894;low=sf_rotl32(low,count);high=(high<<count)|(low&((1u<<count)-1));f->r6=low;flags=c33_psr_sub(flags,exponent,894);
            }
        }
        f->r7=high;result=high;
    }
    f->r4=result|sign;f->psr=c33_psr_logic(flags,result|sign);
}
SF_CPU_ENTRY(native_soft_int_to_float,sf_u32,(sf_i32 value))
SF_CPU_ENTRY(native_soft_int_to_double,sf_u64,(sf_i32 value))
SF_CPU_ENTRY(native_soft_float_to_double,sf_u64,(sf_u32 value))
SF_CPU_ENTRY(native_soft_float_to_int,sf_i32,(sf_u32 value))
SF_CPU_ENTRY(native_soft_double_to_int,sf_i32,(sf_u64 value))
SF_CPU_ENTRY(native_soft_double_to_float,sf_u32,(sf_u64 value))
