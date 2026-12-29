/* SPDX-License-Identifier: Apache-2.0 - factory compare ordering and flags. */
#include "native_runtime_soft.h"
#include "native_runtime_flags.h"
static __attribute__((always_inline)) inline void compare_double(volatile sf_cpu_frame *f)
{
    sf_u32 negative=f->r7>>31,other_negative=f->r9>>31;
    if(negative!=other_negative){f->psr=c33_psr_sub(f->psr,other_negative,negative);return;}
    /* The original low-word signed CMP first biases both low words. */
    f->r6-=0x80000000u;f->r8-=0x80000000u;
    f->r7&=0x7fffffffu;f->r9&=0x7fffffffu;
    if(negative){
        f->psr=f->r9!=f->r7?c33_psr_sub(f->psr,f->r9,f->r7):c33_psr_sub(f->psr,f->r8,f->r6);
    }else{
        f->psr=f->r7!=f->r9?c33_psr_sub(f->psr,f->r7,f->r9):c33_psr_sub(f->psr,f->r6,f->r8);
    }
}
static __attribute__((always_inline)) inline void compare_float(volatile sf_cpu_frame *f)
{
    sf_u32 negative=f->r6>>31,other_negative=f->r7>>31;
    if(negative!=other_negative){f->psr=c33_psr_sub(f->psr,other_negative,negative);return;}
    sf_u32 exponent=(f->r6>>23)&255u,other_exponent=(f->r7>>23)&255u;
    if(exponent!=other_exponent){f->psr=negative?c33_psr_sub(f->psr,other_exponent,exponent):c33_psr_sub(f->psr,exponent,other_exponent);return;}
    /* Equal all-ones exponents compare equal without touching mantissas. */
    if(exponent==255){f->psr=c33_psr_sub(f->psr,exponent,255);return;}
    f->r6&=0x7fffffu;f->r7&=0x7fffffu;
    f->psr=negative?c33_psr_sub(f->psr,f->r7,f->r6):c33_psr_sub(f->psr,f->r6,f->r7);
}
static __attribute__((always_inline)) inline void wrapper_result(volatile sf_cpu_frame *f,unsigned which)
{
    sf_u32 flags=f->psr,less=c33_psr_signed_less(flags);
    if(which<2)f->r4=(flags&C33_PSR_Z)?0:1;
    else if(which==2||which==5)f->r4=(!less&&!(flags&C33_PSR_Z))?1:0;
    else f->r4=less?0xffffffffu:0;
}
SF_BODY(native_soft_double_compare_flags){compare_double(f);}
SF_BODY(native_soft_float_compare_flags){compare_float(f);}
SF_CPU_ENTRY(native_soft_double_compare_flags,void,(sf_u64 left,sf_u64 right))
SF_CPU_ENTRY(native_soft_float_compare_flags,void,(sf_u32 left,sf_u32 right))
#define WRAPPER(name,compare,index,type) SF_BODY(name){compare(f);wrapper_result(f,index);} SF_CPU_ENTRY(name,sf_i32,(type left,type right))
WRAPPER(native_soft_double_compare_wrapper_0,compare_double,0,sf_u64)
WRAPPER(native_soft_double_compare_wrapper_1,compare_double,1,sf_u64)
WRAPPER(native_soft_double_compare_wrapper_2,compare_double,2,sf_u64)
WRAPPER(native_soft_double_compare_wrapper_3,compare_double,3,sf_u64)
WRAPPER(native_soft_double_compare_wrapper_4,compare_double,4,sf_u64)
WRAPPER(native_soft_double_compare_wrapper_5,compare_double,5,sf_u64)
WRAPPER(native_soft_float_compare_wrapper_0,compare_float,0,sf_u32)
WRAPPER(native_soft_float_compare_wrapper_1,compare_float,1,sf_u32)
WRAPPER(native_soft_float_compare_wrapper_2,compare_float,2,sf_u32)
WRAPPER(native_soft_float_compare_wrapper_3,compare_float,3,sf_u32)
WRAPPER(native_soft_float_compare_wrapper_4,compare_float,4,sf_u32)
WRAPPER(native_soft_float_compare_wrapper_5,compare_float,5,sf_u32)
