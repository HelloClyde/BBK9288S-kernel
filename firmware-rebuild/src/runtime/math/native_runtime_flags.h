/* SPDX-License-Identifier: Apache-2.0
 * C33 arithmetic policies on the saved PSR, never the live CPU register.
 * Only the bits affected by the corresponding factory operation change.
 * Division sign flags and the subtract carry are CPU-specific conventions.
 */
#ifndef NATIVE_RUNTIME_FLAGS_H
#define NATIVE_RUNTIME_FLAGS_H
_Static_assert(sizeof(unsigned)==4, "C33 arithmetic word");
#define C33_PSR_N   (1u<<0)
#define C33_PSR_Z   (1u<<1)
#define C33_PSR_V   (1u<<2)
#define C33_PSR_C   (1u<<3)
#define C33_PSR_DS  (1u<<6)
#define C33_PSR_NZ  (C33_PSR_N|C33_PSR_Z)
#define C33_PSR_NZVC (C33_PSR_NZ|C33_PSR_V|C33_PSR_C)

#define C33_FLAG_FN static __attribute__((always_inline)) inline unsigned
C33_FLAG_FN c33_psr_set_conditions(unsigned psr,unsigned conditions)
{
    return (psr&~C33_PSR_NZVC)|(conditions&C33_PSR_NZVC);
}

/* Logical operations and shifts preserve overflow and carry. */
C33_FLAG_FN c33_psr_logic(unsigned psr,unsigned value)
{
    return (psr&~C33_PSR_NZ)|(value>>31)|(value?0u:C33_PSR_Z);
}

C33_FLAG_FN c33_psr_add(unsigned psr,unsigned a,unsigned b)
{
    unsigned result=a+b;
    return (psr&~C33_PSR_NZVC)|(result>>31)|(result?0u:C33_PSR_Z)|
        (((~(a^b)&(a^result))>>31)*C33_PSR_V)|((result<a)?C33_PSR_C:0u);
}

C33_FLAG_FN c33_psr_sub(unsigned psr,unsigned a,unsigned b)
{
    unsigned result=a-b;
    /* SUB and CMP set C for an unsigned borrow. */
    return (psr&~C33_PSR_NZVC)|(result>>31)|(result?0u:C33_PSR_Z)|
        ((((a^b)&(a^result))>>31)*C33_PSR_V)|((a<b)?C33_PSR_C:0u);
}

C33_FLAG_FN c33_psr_signed_less(unsigned psr)
{
    return (psr^(psr>>2))&C33_PSR_N;
}

/* Signed DIV0S records the operand signs in DS and N. Each sign passed
 * here is a single bit obtained by shifting the input word right by 31.
 * Unsigned division ends with SUB R8,1 giving zero and clears DS. */
C33_FLAG_FN c33_psr_divide(unsigned psr,int signed_mode,
                           unsigned negative_numerator,unsigned negative_divisor)
{
    if (signed_mode)
        return (psr&~(C33_PSR_DS|C33_PSR_N))|
               (negative_numerator*C33_PSR_DS)|(negative_divisor*C33_PSR_N);
    return c33_psr_set_conditions(psr&~C33_PSR_DS,C33_PSR_Z);
}
#undef C33_FLAG_FN
#endif
