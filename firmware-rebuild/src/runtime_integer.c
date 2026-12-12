/* SPDX-License-Identifier: Apache-2.0
 * Complete original 02098F8E..02099016 div/mod helper family.
 * Legacy link names are preserved: signed_divide is actually UNSIGNED;
 * map_divide is SIGNED. See ABI evidence before changing either alias.
 * The four naked entries transfer registers only. All arithmetic and flag
 * policy is C, including divide-by-zero and the INT_MIN/-1 wrap result.
 */
#include "native_runtime_integer.h"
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
    /* Factory signed loop restores its DIV0S PSR before every group.
     * Unsigned loop leaves final SUB R8,1 flags (Z), and clears DS.
     */
    out->psr=is_signed?((original_psr&~0x41u)|(negative_numerator<<6)|negative_divisor)
                       :((original_psr&~0x4fu)|2u);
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
#define REGISTER_ENTRY(n,signed_r9) \
 ENTRY(n) u32 n(u32 a,u32 b) { __asm__ volatile( \
 "pushn %r14\nsub %sp, 4\nld.w %r8, %psr\nld.w %r9, %sp\ncall " #n "_body\n" \
 "ld.w %r4, [%sp+0]\nld.w %alr, %r4\n" \
 "ld.w %r4, [%sp+1]\nld.w %ahr, %r4\n" \
 "ld.w %r4, [%sp+2]\n" signed_r9 "ld.w %psr, %r4\n" \
 "ld.w %r4, [%sp+3]\nld.w [%sp+8], %r4\n" \
 "ld.w %r4, 0\nld.w [%sp+12], %r4\n" \
 "add %sp, 4\npopn %r14\nret\n"); }
REGISTER_ENTRY(native_runtime_map_divide,"ld.w [%sp+13], %r4\n")
REGISTER_ENTRY(native_runtime_signed_divide,"")
REGISTER_ENTRY(native_runtime_signed_remainder,"ld.w [%sp+13], %r4\n")
REGISTER_ENTRY(native_runtime_unsigned_remainder,"")
