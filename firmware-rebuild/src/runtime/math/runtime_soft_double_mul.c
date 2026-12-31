/* SPDX-License-Identifier: Apache-2.0
 * Raw-word double multiplication, including the factory register effects.
 * There is no floating expression or rounding step: the ROM truncates.
 */
#include "native_runtime_soft.h"

static __attribute__((always_inline)) inline unsigned leading32(sf_u32 word)
{
    unsigned count=0;
    while(!(word&0x80000000u)){word<<=1;++count;}
    return count;
}

SF_BODY(native_soft_double_mul)
{
    sf_u32 left_low=f->r6,left_high=f->r7;
    sf_u32 right_low=f->r8,right_high=f->r9;
    sf_u32 sign=(left_high^right_high)&0x80000000u;
    sf_u32 result_low=0,result_high=0;
    sf_u32 exponent,left_exponent,right_exponent;
    sf_u32 w0,w1,w2,w3,leading,shift;

    /* The first zero return precedes even clearing the second sign bit. */
    left_high&=0x7fffffffu;
    if(!(left_high|left_low))goto finish;
    right_high&=0x7fffffffu;
    if(!(right_high|right_low))goto finish;
    left_exponent=left_high>>20;
    if(left_exponent==2047)goto infinity;
    right_exponent=right_high>>20;
    if(right_exponent==2047)goto infinity;

    left_high&=0xfffffu;right_high&=0xfffffu;
    if(left_exponent)left_high|=0x100000u;
    if(right_exponent)right_high|=0x100000u;
    exponent=left_exponent+right_exponent-1023u+
             (left_exponent==0)+(right_exponent==0);
    if((sf_i32)exponent>=2047)goto infinity;
    if((sf_i32)exponent<-51)goto finish;

    {
        /* Four 32x32 partial products reconstruct the 128-bit significand.
         * ALR/AHR retain only the final low*low partial, not this full value.
         */
        sf_u64 hh=(sf_u64)left_high*right_high;
        sf_u64 hl=(sf_u64)left_high*right_low;
        sf_u64 lh=(sf_u64)left_low*right_high;
        sf_u64 ll=(sf_u64)left_low*right_low;
        sf_u64 middle=(sf_u64)(sf_u32)hl+(sf_u32)lh+(ll>>32);
        sf_u64 upper=(sf_u64)(sf_u32)hh+(hl>>32)+(lh>>32)+(middle>>32);
        w0=(sf_u32)ll;w1=(sf_u32)middle;
        w2=(sf_u32)upper;w3=(sf_u32)(hh>>32)+(sf_u32)(upper>>32);
        f->alr=(sf_u32)ll;f->ahr=(sf_u32)(ll>>32);
    }
    /* Nonzero operands reaching this point have a nonzero exact product. */
    if(w3)leading=leading32(w3);
    else if(w2)leading=32u+leading32(w2);
    else if(w1)leading=64u+leading32(w1);
    else leading=96u+leading32(w0);
    leading-=23u;
    if((sf_i32)exponent<=0){
        sf_u32 old_exponent=exponent;
        shift=11u+old_exponent;
        exponent=(sf_i32)old_exponent<=(sf_i32)leading?0u:1u;
    }else if((sf_i32)leading<(sf_i32)exponent){
        shift=12u+leading;exponent-=leading;
    }else{
        shift=11u+exponent;exponent=0;
    }

    result_high=w3;result_low=w2;
    if((sf_i32)shift<0){
        unsigned count=0u-shift;
        if(count>41){result_low=result_high=0;goto finish;}
        if(count>=32){result_low=result_high>>(count-32);result_high=0;}
        else{
            result_low=(result_low>>count)|(result_high<<(32-count));
            result_high>>=count;
        }
    }else{
        if(shift>=64){result_high=w1;result_low=w0;w1=0;shift-=64;}
        else if(shift>=32){result_high=w2;result_low=w1;w1=w0;shift-=32;}
        /* Finite reachable shifts are 0..31 after the above word selection.
         * Extract the inter-word carry with ordinary shifts, avoiding the
         * fixed compiler's unsafe raw register-count rotate optimization.
         */
        if(shift){
            result_high=(result_high<<shift)|(result_low>>(32-shift));
            result_low<<=shift;
        }
        if(w1){
            /* The original reuses argument R7 for the final byte-loop count.
             * Count 8 remains 8, rather than becoming 0 through an &7 mask.
             */
            left_high=shift&31u;
            while(left_high>8)left_high-=8;
            if(shift)result_low|=w1>>(32-shift);
        }
        if((sf_i32)exponent>=2047)goto infinity;
    }
    result_high=(result_high&0xfffffu)|(exponent<<20);
    goto finish;
infinity:
    result_high=0x7ff00000u;result_low=0;
finish:
    f->r4=result_low;f->r5=result_high|sign;
    f->r7=left_high;f->r9=right_high;
    /* PSR and the saved/general registers remain exactly captured. */
}
SF_CPU_ENTRY(native_soft_double_mul,sf_u64,(sf_u64 left,sf_u64 right))
