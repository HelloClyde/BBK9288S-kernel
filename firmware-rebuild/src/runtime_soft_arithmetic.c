/* SPDX-License-Identifier: Apache-2.0 - original soft arithmetic bit policy. */
#include "native_runtime_soft.h"
#include "native_runtime_flags.h"

static __attribute__((always_inline)) inline sf_u32 sum_flags(sf_u32 a,sf_u32 b,sf_u32 *flags)
{*flags=c33_psr_add(*flags,a,b);return a+b;}
static __attribute__((always_inline)) inline sf_u32 difference_flags(sf_u32 a,sf_u32 b,sf_u32 *flags)
{*flags=c33_psr_sub(*flags,a,b);return a-b;}
static __attribute__((always_inline)) inline void compare_flags(sf_u32 a,sf_u32 b,sf_u32 *flags)
{*flags=c33_psr_sub(*flags,a,b);}

typedef struct {sf_u32 low,high;} double_words;
static __attribute__((always_inline)) inline double_words pair_right(double_words x,unsigned shift)
{
    if(shift>=32){x.low=x.high>>(shift-32);x.high=0;}
    else if(shift){x.low=(x.low>>shift)|(x.high<<(32-shift));x.high>>=shift;}
    return x;
}
static __attribute__((always_inline)) inline double_words pair_left(double_words x,unsigned shift)
{
    if(shift>=32){x.high=x.low<<(shift-32);x.low=0;}
    else if(shift){x.high=(x.high<<shift)|(x.low>>(32-shift));x.low<<=shift;}
    return x;
}
static __attribute__((always_inline)) inline double_words pair_negative(double_words x)
{
    sf_u32 old_low=x.low;x.low=0u-old_low;x.high=~x.high+(old_low?0u:1u);return x;
}
static __attribute__((always_inline)) inline double_words pair_sum(double_words a,double_words b)
{
    double_words result;result.low=a.low+b.low;result.high=a.high+b.high+(result.low<a.low);return result;
}
static __attribute__((always_inline)) inline double_words pair_difference(double_words a,double_words b)
{
    double_words result;result.low=a.low-b.low;result.high=a.high-b.high-(a.low<b.low);return result;
}
static __attribute__((always_inline)) inline int pair_at_least(double_words a,double_words b)
{return a.high>b.high || (a.high==b.high && a.low>=b.low);}

/* The original underflow path byte-shifts its low word but ROTATES the
 * high word before merging through a progressively shifted mask. For counts
 * >=32 its mask is zero, so wrapped high bits survive in the low word.
 * This is deliberate factory policy preservation, not an IEEE right shift.
 */
static __attribute__((always_inline)) inline double_words pair_underflow_right(double_words x,unsigned shift)
{
    if(shift>=32){x.low=sf_rotr32(x.high,shift);x.high=0;return x;}
    return pair_right(x,shift);
}

SF_BODY(native_soft_double_div)
{
    double_words remainder={f->r6,f->r7},divisor={f->r8,f->r9},quotient={0,0};
    sf_u32 sign=(remainder.high^divisor.high)>>31;
    sf_u32 exponent,right_exponent,correction=1,leading_left,leading_right,adjust,shift;
    remainder.high&=0x7fffffffu;
    if(!remainder.high && !remainder.low)goto finish_double_div;
    divisor.high&=0x7fffffffu;
    if(!divisor.high && !divisor.low)goto infinity_double_div;
    exponent=remainder.high>>20;
    if(exponent>=2047)goto infinity_double_div;
    right_exponent=divisor.high>>20;
    if(right_exponent==2047)goto finish_double_div;
    remainder.high&=0x000fffffu;
    if(exponent){remainder.high|=0x00100000u;correction=0;leading_left=11;}
    else leading_left=sf_normalize_words(remainder.high,remainder.low).count;
    divisor.high&=0x000fffffu;
    if(right_exponent){
        divisor.high|=0x00100000u;
        /* The native normal-denominator branch loads 11 into R12 but the
         * following comparison still uses R13, holding the numerator count.
         * Retain that state rather than imposing an ideal clz denominator.
         */
        leading_right=leading_left;
    }
    else{leading_right=sf_normalize_words(divisor.high,divisor.low).count;--correction;}
    if(leading_left>leading_right){
        shift=leading_left-leading_right-1;remainder=pair_left(remainder,shift);adjust=shift+1;
    }else{
        shift=leading_right-leading_left+1;divisor=pair_left(divisor,shift);adjust=1u-shift;
    }
    exponent=exponent-right_exponent+1023u+correction;
    if((sf_i32)exponent>=2047)goto infinity_double_div;
    if((sf_i32)exponent<=-52)goto finish_double_div;
    for(unsigned bit=1;bit<=54;++bit){
        sf_u32 overflow=remainder.high>>31;
        quotient=pair_left(quotient,1);remainder=pair_left(remainder,1);
        if(overflow || pair_at_least(remainder,divisor)){
            remainder=pair_difference(remainder,divisor);++quotient.low;
            if(!remainder.high && !remainder.low){
                if(bit<54)quotient=pair_left(quotient,54-bit);
                break;
            }
        }
    }
    {
        sf_u32 missing_top=(quotient.high&0x00200000u)?0u:1u;
        adjust+=missing_top;
        if((sf_i32)exponent>(sf_i32)adjust){
            exponent-=adjust;
            if(!missing_top)quotient=pair_right(quotient,1);
            if((sf_i32)exponent>=2047)goto infinity_double_div;
        }else{
            shift=adjust+2u-missing_top-exponent;
            if(shift>=54){quotient.low=quotient.high=0;goto finish_double_div;}
            quotient=pair_underflow_right(quotient,shift);exponent=0;
        }
    }
    quotient.high=(quotient.high&0x000fffffu)|sf_rotr32(exponent,12);
    goto finish_double_div;
infinity_double_div:
    quotient.low=0;quotient.high=0x7ff00000u;
finish_double_div:
    f->r4=quotient.low;f->r5=quotient.high|(sign<<31);
    f->r6=remainder.low;f->r7=remainder.high;f->r8=divisor.low;f->r9=divisor.high;
}
SF_CPU_ENTRY(native_soft_double_div,sf_u64,(sf_u64 left,sf_u64 right))

static __attribute__((always_inline)) inline void double_add_policy(volatile sf_cpu_frame *f)
{
    double_words left={f->r6,f->r7},right={f->r8,f->r9},result;
    sf_u32 sign_left=left.high>>31,sign_right=right.high>>31,sign=sign_left;
    sf_u32 exponent=(left.high>>20)&2047u,right_exponent=(right.high>>20)&2047u;
    sf_u32 aligned=0,shift,leading;
    if(exponent>=2047)goto infinity_double_add;
    if(right_exponent>=2047){sign=sign_right;goto infinity_double_add;}
    if(exponent>=right_exponent){
        result=left;if(exponent-right_exponent>=53)goto finish_double_add;
    }else{
        result=right;
        if(right_exponent-exponent>=53){sign=sign_right;goto finish_double_add;}
    }
    left.high&=0x000fffffu;if(exponent)left.high|=0x00100000u;
    right.high&=0x000fffffu;if(right_exponent)right.high|=0x00100000u;
    if(exponent<right_exponent){
        sf_u32 old_exponent=exponent;aligned=2;exponent=right_exponent;
        shift=right_exponent-old_exponent-(old_exponent?0u:1u);
        left=pair_right(left,shift);
    }else if(exponent>right_exponent){
        aligned=1;shift=exponent-right_exponent-(right_exponent?0u:1u);
        right=pair_right(right,shift);
    }
    if(sign!=sign_right){
        if(sign){if(!aligned)sign=0;left=pair_negative(left);}
        else right=pair_negative(right);
    }
    if(aligned==2)sign=sign_right;
    result=pair_sum(left,right);
    if((sf_i32)result.high<0){
        result=pair_negative(result);if(!aligned)sign=1;
    }else if(!result.high && !result.low)goto finish_double_add;
    leading=sf_normalize_words(result.high,result.low).count;
    if(!exponent){if(leading==11)exponent=1;goto pack_double_add;}
    if(leading==11)goto pack_double_add;
    if(leading<11){
        result=pair_right(result,1);++exponent;
        if(exponent>=2047)goto infinity_double_add;
    }else{
        shift=leading-11;
        if(exponent<=shift){--exponent;shift=exponent;}
        result=pair_left(result,shift);exponent-=shift;
    }
pack_double_add:
    result.high=(result.high&0x000fffffu)|sf_rotr32(exponent,12);
    goto finish_double_add;
infinity_double_add:
    result.low=0;result.high=0x7ff00000u;
finish_double_add:
    f->r4=result.low;f->r5=result.high|(sign<<31);
    f->r6=left.low;f->r7=left.high;f->r8=right.low;f->r9=right.high;
}
SF_BODY(native_soft_double_add){double_add_policy(f);}
SF_CPU_ENTRY(native_soft_double_add,sf_u64,(sf_u64 left,sf_u64 right))
SF_BODY(native_soft_double_sub)
{
    sf_u32 right=f->r9^0x80000000u;
    f->r9=right;f->psr=c33_psr_logic(f->psr,right);double_add_policy(f);
}
SF_CPU_ENTRY(native_soft_double_sub,sf_u64,(sf_u64 left,sf_u64 right))

/* Shift a mantissa through the same byte-count reduction as the original.
 * Its last CMP count,8 survives in C/V; the final shift replaces only N/Z.
 */
static __attribute__((always_inline)) inline sf_u32
align_right(sf_u32 value,sf_u32 count,sf_u32 *flags)
{
    while(count>8){value>>=8;count-=8;}
    compare_flags(count,8,flags);value=sf_lsr32(value,count);
    *flags=c33_psr_logic(*flags,value);return value;
}
static __attribute__((always_inline)) inline sf_u32
align_left(sf_u32 value,sf_u32 count,sf_u32 *flags)
{
    while(count>8){value<<=8;count-=8;}
    compare_flags(count,8,flags);value=sf_lsl32(value,count);
    *flags=c33_psr_logic(*flags,value);return value;
}

/* The factory binary32 adder keeps one low guard bit, truncates aligned
 * mantissas and has asymmetric nonfinite/large-exponent early returns.
 * Named exponent/sign/mantissa state also retains its live R6-R9 results.
 */
static __attribute__((always_inline)) inline void float_add_policy(volatile sf_cpu_frame *f)
{
    sf_u32 left=f->r6,right=f->r7,mask=f->r8;
    sf_u32 sign_left=left>>31,sign_right=right>>31,sign=sign_right;
    sf_u32 exponent=(left>>23)&255u,right_exponent=(right>>23)&255u;
    sf_u32 flags=f->psr,result=0,aligned=0,shift,normal_word,leading,offset;
    compare_flags(right_exponent,255,&flags);
    if(right_exponent>=255){result=0x7f800000u;goto finish;}
    sign=sign_left;compare_flags(exponent,right_exponent,&flags);
    if(exponent>=right_exponent){
        shift=difference_flags(exponent,right_exponent,&flags);
        compare_flags(shift,24,&flags);result=left;
        if(shift>=24)goto finish;
    }else{
        shift=difference_flags(right_exponent,exponent,&flags);
        compare_flags(shift,24,&flags);result=right;
        if(shift>=24){sign=sign_right;goto finish;}
    }
    mask=0x007fffffu;
    left&=mask;if(exponent)left|=0x00800000u;
    right&=mask;if(right_exponent)right|=0x00800000u;
    left<<=1;right<<=1;
    compare_flags(exponent,right_exponent,&flags);
    if(exponent<right_exponent){
        sf_u32 old_exponent=exponent;exponent=right_exponent;
        if(!old_exponent)--right_exponent;
        shift=difference_flags(right_exponent,old_exponent,&flags);
        left=align_right(left,shift,&flags);aligned=2;
    }else if(exponent>right_exponent){
        shift=exponent-(right_exponent?0u:1u);
        shift=difference_flags(shift,right_exponent,&flags);
        right=align_right(right,shift,&flags);aligned=1;
    }
    compare_flags(sign,sign_right,&flags);
    if(sign!=sign_right){
        compare_flags(sign,1,&flags);
        if(sign==1){
            compare_flags(aligned,0,&flags);if(!aligned)sign=0;
            left=sum_flags(~left,1,&flags);
        }else right=sum_flags(~right,1,&flags);
    }
    compare_flags(aligned,2,&flags);if(aligned==2)sign=sign_right;
    left=sum_flags(left,right,&flags);result=left;
    compare_flags(result,0,&flags);
    if(!result)goto finish;
    if((sf_i32)result<0){
        result=sum_flags(~result,1,&flags);
        compare_flags(aligned,0,&flags);if(!aligned)sign=1;
    }
    compare_flags(result,1,&flags);
    if(result==1){
        /* The native delayed SRL executes, then this path restores one
         * and decrements the exponent before entering the scan loop.
         */
        exponent=difference_flags(exponent,1,&flags);result=1;
        goto normalize;
    }
    result>>=1;
normalize:
    normal_word=result;offset=0;
    while(!(normal_word&0xff000000u)){offset+=8;normal_word<<=8;}
    leading=sf_scan8(normal_word);left=normal_word;
    leading=sum_flags(leading,offset,&flags);
    compare_flags(exponent,0,&flags);
    if(!exponent){
        compare_flags(leading,8,&flags);if(leading==8)exponent=1;
        goto pack;
    }
    shift=difference_flags(leading,8,&flags);
    if(!shift)goto pack;
    if((sf_i32)shift<0){
        result>>=1;
        exponent=sum_flags(exponent,1,&flags);compare_flags(exponent,255,&flags);
        if(exponent>=255){result=0x7f800000u;goto finish;}
        goto pack;
    }
    compare_flags(exponent,shift,&flags);
    if(exponent>shift){
        result=align_left(result,shift,&flags);
        exponent=difference_flags(exponent,shift,&flags);
    }else{
        exponent=difference_flags(exponent,1,&flags);
        result=align_left(result,exponent,&flags);exponent=0;
    }
pack:
    result&=mask;flags=c33_psr_logic(flags,result);
    result|=sf_rotr32(exponent,9);flags=c33_psr_logic(flags,result);
finish:
    result|=sign<<31;flags=c33_psr_logic(flags,result);
    f->r4=result;f->r6=left;f->r7=right;f->r8=mask;f->r9=255;f->psr=flags;
}

SF_BODY(native_soft_float_add){float_add_policy(f);}
SF_CPU_ENTRY(native_soft_float_add,sf_u32,(sf_u32 left,sf_u32 right))
SF_BODY(native_soft_float_sub)
{
    sf_u32 right=f->r7^0x80000000u;
    f->r7=right;f->psr=c33_psr_logic(f->psr,right);float_add_policy(f);
}
SF_CPU_ENTRY(native_soft_float_sub,sf_u32,(sf_u32 left,sf_u32 right))

SF_BODY(native_soft_float_mul)
{
    sf_u32 left=f->r6,right=f->r7,mask=f->r8,result=0;
    sf_u32 sign=(left^right)>>31,exponent,right_exponent,correction;
    sf_u32 product_low,product_high,leading,shift;
    left&=0x7fffffffu;if(!left)goto finish_mul;
    right&=0x7fffffffu;if(!right)goto finish_mul;
    exponent=left>>23;if(exponent>=255)goto infinity_mul;
    right_exponent=right>>23;if(right_exponent>=255)goto infinity_mul;
    mask=0x007fffffu;left&=mask;right&=mask;correction=1;
    if(exponent){left|=0x00800000u;correction=0;}
    if(right_exponent)right|=0x00800000u;else ++correction;
    exponent=exponent+right_exponent+correction-127u;
    if((sf_i32)exponent>=255)goto infinity_mul;
    if((sf_i32)exponent<-22)goto finish_mul;
    {
        sf_u64 product=(sf_u64)left*right;
        product_low=(sf_u32)product;product_high=(sf_u32)(product>>32);
    }
    f->alr=product_low;f->ahr=product_high;
    left=product_low;result=product_high;
    leading=sf_normalize_words(product_high,product_low).count-17u;
    if((sf_i32)exponent<=0){
        sf_u32 old_exponent=exponent;
        shift=8u+old_exponent;
        exponent=((sf_i32)old_exponent<=(sf_i32)leading)?0u:1u;
    }else if((sf_i32)leading<(sf_i32)exponent){
        exponent-=leading;shift=9u+leading;
    }else{
        shift=8u+exponent;exponent=0;
    }
    if((sf_i32)shift<0){
        shift=0u-shift;
        if(shift>=16){result=0;goto finish_mul;}
        result>>=shift;
    }else if(shift>=32){
        result=left<<(shift-32u);
    }else{
        sf_u32 shifted_mask=~0u<<shift;
        sf_u32 rotated_low=sf_rotl32(left,shift);
        result=(result<<shift)|(rotated_low&~shifted_mask);
        left=rotated_low&shifted_mask;
        if((sf_i32)exponent>=255)goto infinity_mul;
    }
    result=(result&mask)|sf_rotr32(exponent,9);
    goto finish_mul;
infinity_mul:
    result=0x7f800000u;
finish_mul:
    f->r4=result|(sign<<31);f->r6=left;f->r7=right;f->r8=mask;f->r9=255;
}
SF_CPU_ENTRY(native_soft_float_mul,sf_u32,(sf_u32 left,sf_u32 right))

SF_BODY(native_soft_float_div)
{
    sf_u32 left=f->r6,right=f->r7,fifth=f->r5,mask=f->r8,result=0;
    sf_u32 sign=(left^right)>>31,exponent,right_exponent,correction=1;
    sf_u32 leading_left,leading_right,adjust,shift;
    left&=0x7fffffffu;if(!left)goto finish_div;
    right&=0x7fffffffu;if(!right)goto infinity_div;
    exponent=left>>23;if(exponent>=255)goto infinity_div;
    right_exponent=right>>23;if(right_exponent==255)goto finish_div;
    mask=0x007fffffu;left&=mask;right&=mask;
    if(exponent){left|=0x00800000u;correction=0;leading_left=8;}
    else{
        sf_u32 word=left,offset=0;
        while(!(word&0xff000000u)){word<<=8;offset+=8;}
        leading_left=offset+sf_scan8(word);
    }
    if(right_exponent){right|=0x00800000u;leading_right=8;}
    else{
        sf_u32 offset=0;fifth=right;--correction;
        while(!(fifth&0xff000000u)){fifth<<=8;offset+=8;}
        leading_right=offset+sf_scan8(fifth);
    }
    if(leading_left>leading_right){
        shift=leading_left-leading_right-1;
        left<<=shift;adjust=shift+1;
    }else{
        shift=leading_right-leading_left+1;
        right<<=shift;adjust=1u-shift; /* native NOT shift, then ADD 2 */
    }
    exponent=exponent-right_exponent+127u+correction;
    if((sf_i32)exponent>=255)goto infinity_div;
    if((sf_i32)exponent<=-23)goto finish_div;
    {
        /* Native starts ALR=0/AHR=normalized numerator and executes one
         * DIV1 followed by three groups of eight: exactly 25 fraction bits.
         * Keep its unrounded quotient/remainder architectural outputs.
         */
        sf_u32 quotient=0,remainder=left;
        for(unsigned bit=0;bit<25;++bit){
            sf_u32 carry=remainder>>31;remainder<<=1;quotient<<=1;
            if(carry || remainder>=right){remainder-=right;quotient|=1;}
        }
        f->alr=quotient;f->ahr=remainder;result=quotient;
    }
    {
        sf_u32 missing_top=(result&0x01000000u)?0u:1u;
        adjust+=missing_top;
        if((sf_i32)exponent>(sf_i32)adjust){
            result>>=1u-missing_top;exponent-=adjust;
            if((sf_i32)exponent>=255)goto infinity_div;
        }else{
            shift=adjust+2u-missing_top-exponent;
            if(shift>=25){result=0;goto finish_div;}
            result>>=shift;exponent=0;
        }
    }
    result=(result&mask)|sf_rotr32(exponent,9);
    goto finish_div;
infinity_div:
    result=0x7f800000u;
finish_div:
    f->r4=result|(sign<<31);f->r5=fifth;f->r6=left;f->r7=right;f->r8=mask;f->r9=255;
}
SF_CPU_ENTRY(native_soft_float_div,sf_u32,(sf_u32 left,sf_u32 right))

/* Negation flips one sign bit, including for zero and NaN payloads.
 * The ROM also preserves every scratch register. Bind the sign mask
 * to the word being returned so Clang does not borrow R10. The empty
 * constraints emit no instructions. The last one keeps XOR before RET,
 * leaving the condition flags from the high word on the double path. */
__attribute__((used,noinline,section(".c_native_soft_double_neg")))
sf_u64 native_soft_double_neg(sf_u64 value)
{
    register sf_u32 sign __asm__("r5") = 0x80000000u;
    __asm__ volatile("" : "+r"(sign));
    sf_u64 result = value ^ ((sf_u64)sign << 32);
    __asm__ volatile("" :: "r"(result));
    return result;
}

__attribute__((used,noinline,section(".c_native_soft_float_neg")))
sf_u32 native_soft_float_neg(sf_u32 value)
{
    register sf_u32 sign __asm__("r4") = 0x80000000u;
    __asm__ volatile("" : "+r"(sign));
    sf_u32 result = value ^ sign;
    __asm__ volatile("" :: "r"(result));
    return result;
}
