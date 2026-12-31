/* SPDX-License-Identifier: Apache-2.0
 * Complete original 02098F8E..02099016 div/mod helper family.
 * Legacy link names are preserved: signed_divide is actually UNSIGNED;
 * map_divide is SIGNED. See ABI evidence before changing either alias.
 * The four naked entries transfer registers only. All arithmetic and flag
 * policy is C, including divide-by-zero and the INT_MIN/-1 wrap result.
 */
#include "native_runtime_integer.h"
#include "native_runtime_register_frame.h"
#include "native_runtime_flags.h"
#define BODY(n) __attribute__((used,noinline,section(".c_body_" #n)))
#define ENTRY(n) __attribute__((used,naked,section(".c_" #n)))
typedef unsigned u32;
typedef struct { u32 quotient,remainder,psr,primary; } integer_outputs;
_Static_assert(sizeof(u32)==4 && sizeof(integer_outputs)==16,"C33 integer ABI");

/* Restoring unsigned long division, with an explicit 33rd remainder bit.
 * No /, %, signed overflow, shift by 32 or compiler arithmetic helper call.
 * divisor==0 naturally yields UINT_MAX with the numerator as remainder.
 */
static __attribute__((always_inline)) inline void
divide_outputs(u32 numerator,u32 divisor,u32 original_psr,
               volatile integer_outputs *out,int is_signed,int want_remainder)
{
    u32 negative_numerator=is_signed?(numerator>>31):0;
    u32 negative_divisor=is_signed?(divisor>>31):0;
    u32 dividend=negative_numerator?0u-numerator:numerator;
    u32 denominator=negative_divisor?0u-divisor:divisor;
    u32 quotient=0,remainder=0;
    for(u32 remaining=32;remaining;--remaining){
        u32 bit=remaining-1;
        u32 carry=remainder>>31;
        remainder=(remainder<<1)|((dividend>>bit)&1u);
        if(carry || remainder>=denominator){
            remainder-=denominator;
            quotient|=1u<<bit;
        }
    }
    if(negative_numerator!=negative_divisor)quotient=0u-quotient;
    if(negative_numerator)remainder=0u-remainder;
    out->quotient=quotient;
    out->remainder=remainder;
    out->psr=c33_psr_divide(original_psr,is_signed,negative_numerator,negative_divisor);
    out->primary=want_remainder?remainder:quotient;
}

#define C_BODY(n,signed_mode,remainder_mode) \
 BODY(n) void n##_body(u32 a,u32 b,u32 psr,volatile integer_outputs *out) \
 { divide_outputs(a,b,psr,out,signed_mode,remainder_mode); }
C_BODY(native_runtime_map_divide,1,0)
C_BODY(native_runtime_signed_divide,0,0)
C_BODY(native_runtime_signed_remainder,1,1)
C_BODY(native_runtime_unsigned_remainder,0,1)

/* Original helpers preserve R0-R3,R5-R7,R10-R15 and do not return a normal
 * R4/R5 pair. The standard-C body may clobber volatile general registers.
 * PUSHN saves R0..R14, then a 16-byte C result frame is allocated.
 * At the body entry R6/R7 are a/b, R8 is captured original PSR, and R9 points
 * to that frame (body SP+4, because CALL adds one return-PC word).
 * Saved R4/R8/R9 are at wrapper SP+32/+48/+52, i.e. +8/+12/+13 words.
 * Only architecturally defined output slots are replaced before POPN.
 */
/* No CALL occurs between the four-byte naked prefix and its private
 * register continuation. The latter inherits R6/R7 and the saved image at
 * SP. It does not have its own caller, prologue, or return address. Only
 * the arithmetic body receives a normal C call. Input-only constraints
 * keep the output pointer in R9 after the PSR capture and pin the primary
 * result to R4 before R4 becomes zero. The compiler emits RET after POPN.
 * soft_entry_audit.py checks this exact order for both register policies.
 */
typedef struct {
    integer_outputs outputs;
    u32 r0,r1,r2,r3,r4,r5,r6,r7,r8,r9,r10,r11,r12,r13,r14;
} integer_frame;
_Static_assert(sizeof(integer_frame)==76 && __builtin_offsetof(integer_frame,r4)==32 &&
               __builtin_offsetof(integer_frame,r8)==48 && __builtin_offsetof(integer_frame,r9)==52,
               "C33 div/mod register layout");

#define INTEGER_OUTPUT_WORDS 4
C33_ARITH_LAYOUT(integer_frame,INTEGER_OUTPUT_WORDS);
_Static_assert(__builtin_offsetof(integer_frame,outputs)==0 &&
               __builtin_offsetof(integer_outputs,quotient)==0 &&
               __builtin_offsetof(integer_outputs,remainder)==4 &&
               __builtin_offsetof(integer_outputs,psr)==8 &&
               __builtin_offsetof(integer_outputs,primary)==12, "C33 integer results");

#define REGISTER_ENTRY(n,signed_r9) \
 ENTRY(n) u32 n(u32 a,u32 b) { \
    C33_ARITH_SAVE(INTEGER_OUTPUT_WORDS); \
 } \
 __attribute__((used,noinline,section(".c_" #n))) \
 static void int_transfer_##n(u32 a,u32 b) { \
    volatile integer_frame *frame=__builtin_stack_address(); \
    register u32 psr __asm__("r8"); \
    __asm__ volatile("ld.w %0, %%psr" : "=r"(psr) :: "memory"); \
    register volatile integer_outputs *results __asm__("r9")=&frame->outputs; \
    __asm__ volatile("" :: "r"(results) : "memory"); \
    n##_body(a,b,psr,results); \
    register u32 value __asm__("r4")=frame->outputs.quotient; \
    __asm__ volatile("ld.w %%alr, %0" :: "r"(value) : "memory"); \
    value=frame->outputs.remainder; \
    __asm__ volatile("ld.w %%ahr, %0" :: "r"(value) : "memory"); \
    value=frame->outputs.psr; \
    if(signed_r9)frame->r9=value; \
    __asm__ volatile("ld.w %%psr, %0" :: "r"(value) : "memory","cc"); \
    value=frame->outputs.primary; \
    frame->r4=value; \
    __asm__ volatile("" :: "r"(value) : "memory"); \
    value=0; \
    frame->r8=value; \
    __asm__ volatile("add %%sp, %1\npopn %%r14" \
        :: "r"(value),"i"(C33_ARITH_WORDS(integer_frame)) : "memory"); \
 }
REGISTER_ENTRY(native_runtime_map_divide,1)
REGISTER_ENTRY(native_runtime_signed_divide,0)
REGISTER_ENTRY(native_runtime_signed_remainder,1)
REGISTER_ENTRY(native_runtime_unsigned_remainder,0)

/* C33 compiler-rt entry points have the same register contract as the
 * corresponding legacy entry. Aliases provide no additional code or frame. */
extern __typeof__(native_runtime_map_divide) __divsi3
    __attribute__((alias("native_runtime_map_divide")));
extern __typeof__(native_runtime_signed_divide) __udivsi3
    __attribute__((alias("native_runtime_signed_divide")));
extern __typeof__(native_runtime_signed_remainder) __modsi3
    __attribute__((alias("native_runtime_signed_remainder")));
extern __typeof__(native_runtime_unsigned_remainder) __umodsi3
    __attribute__((alias("native_runtime_unsigned_remainder")));
