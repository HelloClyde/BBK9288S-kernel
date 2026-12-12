/* SPDX-License-Identifier: Apache-2.0
 * Shared PRIVATE ABI for the complete original soft arithmetic recovery.
 * This transports architectural register words only, not encoded operations.
 * The algorithms and flags policy belong to separate maintainable C bodies.
 */
#ifndef SOFT_PRIVATE_ABI_H
#define SOFT_PRIVATE_ABI_H
typedef unsigned sf_u32;
typedef unsigned long long sf_u64;
typedef int sf_i32;

/* Raw-word public C contracts. These are compatible with the geometry TU.
 * Float/double values are integer bit patterns, not C float/double expressions.
 * The two compare_flags entries communicate PSR and are not ordinary C boolean
 * functions. normalize64 transports R12:R13, not C parameter/result registers;
 * its void(void) declaration does not permit supplying those inputs in C.
 */
extern sf_u64 native_soft_double_sub(sf_u64 left,sf_u64 right);
extern sf_u64 native_soft_double_add(sf_u64 left,sf_u64 right);
extern sf_u32 native_soft_float_sub(sf_u32 left,sf_u32 right);
extern sf_u32 native_soft_float_add(sf_u32 left,sf_u32 right);
extern sf_u64 native_soft_double_div(sf_u64 left,sf_u64 right);
extern sf_u32 native_soft_float_div(sf_u32 left,sf_u32 right);
extern sf_u64 native_soft_float_to_double(sf_u32 value);
extern sf_i32 native_soft_double_compare_wrapper_0(sf_u64 left,sf_u64 right);
extern sf_i32 native_soft_double_compare_wrapper_1(sf_u64 left,sf_u64 right);
extern sf_i32 native_soft_double_compare_wrapper_2(sf_u64 left,sf_u64 right);
extern sf_i32 native_soft_double_compare_wrapper_3(sf_u64 left,sf_u64 right);
extern sf_i32 native_soft_double_compare_wrapper_4(sf_u64 left,sf_u64 right);
extern sf_i32 native_soft_double_compare_wrapper_5(sf_u64 left,sf_u64 right);
extern void native_soft_double_compare_flags(sf_u64 left,sf_u64 right);
extern sf_i32 native_soft_float_compare_wrapper_0(sf_u32 left,sf_u32 right);
extern sf_i32 native_soft_float_compare_wrapper_1(sf_u32 left,sf_u32 right);
extern sf_i32 native_soft_float_compare_wrapper_2(sf_u32 left,sf_u32 right);
extern sf_i32 native_soft_float_compare_wrapper_3(sf_u32 left,sf_u32 right);
extern sf_i32 native_soft_float_compare_wrapper_4(sf_u32 left,sf_u32 right);
extern sf_i32 native_soft_float_compare_wrapper_5(sf_u32 left,sf_u32 right);
extern void native_soft_float_compare_flags(sf_u32 left,sf_u32 right);
extern sf_i32 native_soft_double_to_int(sf_u64 value);
extern sf_i32 native_soft_float_to_int(sf_u32 value);
extern sf_u64 native_soft_int_to_double(sf_i32 value);
extern sf_u32 native_soft_int_to_float(sf_i32 value);
extern sf_u64 native_soft_double_mul(sf_u64 left,sf_u64 right);
extern sf_u32 native_soft_float_mul(sf_u32 left,sf_u32 right);
extern sf_u64 native_soft_double_neg(sf_u64 value);
extern sf_u32 native_soft_float_neg(sf_u32 value);
extern void native_soft_normalize64(void);
extern sf_u32 native_soft_double_to_float(sf_u64 value);


/* Entry SP=S has the caller's return PC. PUSHN R14 places saved R0..R14
 * at S-60. Three additional words at S-72 contain PSR/ALR/AHR. At actual
 * body entry SP=S-76, argument R6=S-72=body_SP+4 points to this frame.
 * The C body explicitly replaces defined result/register words; all others
 * retain the captured input. The final POPN restores that complete image.
 */
typedef struct {
    sf_u32 psr,alr,ahr;
    sf_u32 r0,r1,r2,r3,r4,r5,r6,r7,r8,r9,r10,r11,r12,r13,r14;
} sf_cpu_frame;
_Static_assert(sizeof(sf_u32)==4 && sizeof(sf_u64)==8 && sizeof(sf_cpu_frame)==72,"C33 soft register frame");
_Static_assert(__builtin_offsetof(sf_cpu_frame,r4)==28 && __builtin_offsetof(sf_cpu_frame,r6)==36 &&
               __builtin_offsetof(sf_cpu_frame,r12)==60,"C33 soft register offsets");

#define SF_BODY(name) __attribute__((used,noinline,section(".c_body_" #name))) \
    void name##_body(volatile sf_cpu_frame *f)
#define SF_CPU_ENTRY(name,result_type,parameters) \
 __attribute__((used,naked,section(".c_" #name))) \
 result_type name parameters { \
 __asm__ volatile("pushn %r14\nsub %sp, 3\n" \
 "ld.w %r6, %psr\nld.w [%sp+0], %r6\n" \
 "ld.w %r6, %alr\nld.w [%sp+1], %r6\n" \
 "ld.w %r6, %ahr\nld.w [%sp+2], %r6\n" \
 "ld.w %r6, %sp\ncall " #name "_body\n" \
 "ld.w %r4, [%sp+0]\nld.w %psr, %r4\n" \
 "ld.w %r4, [%sp+1]\nld.w %alr, %r4\n" \
 "ld.w %r4, [%sp+2]\nld.w %ahr, %r4\n" \
 "add %sp, 3\npopn %r14\nret\n"); }

static __attribute__((always_inline)) inline sf_u32 sf_rotl32(sf_u32 x,unsigned n)
{
    n&=31;if(!n)return x;
    /* A volatile bit part prevents both dynamic and constant rotate idioms
     * from becoming the pinned compiler's broken raw reg-count rotation.
     * Ordinary C shifts are lowered correctly into <=8-bit pieces.
     */
    volatile sf_u32 wrapped=x>>(32-n);
    return (x<<n)|wrapped;
}
static __attribute__((always_inline)) inline sf_u32 sf_rotr32(sf_u32 x,unsigned n)
{
    n&=31;if(!n)return x;
    volatile sf_u32 wrapped=x<<(32-n);
    return (x>>n)|wrapped;
}
static __attribute__((always_inline)) inline sf_u64 sf_join64(sf_u32 low,sf_u32 high)
{ return ((sf_u64)high<<32)|low; }

/* Fixed CPU instruction probes establish N=bit0, Z=bit1, V=bit2, C=bit3.
 * Logic/shifts/rotates replace NZ only. ADD/SUB/CMP replace all four flags.
 * C for subtraction is unsigned borrow. These helpers describe flag policy,
 * not an opcode interpreter. Inputs/results remain semantic C values.
 */
static __attribute__((always_inline)) inline sf_u32 sf_nz_flags(sf_u32 psr,sf_u32 value)
{ return (psr&~3u)|(value>>31)|(value?0u:2u); }
static __attribute__((always_inline)) inline sf_u32 sf_add_flags(sf_u32 psr,sf_u32 a,sf_u32 b)
{
    sf_u32 result=a+b;
    return (psr&~15u)|(result>>31)|(result?0u:2u)|
        (((~(a^b)&(a^result))>>31)<<2)|((result<a)?8u:0u);
}
static __attribute__((always_inline)) inline sf_u32 sf_sub_flags(sf_u32 psr,sf_u32 a,sf_u32 b)
{
    sf_u32 result=a-b;
    return (psr&~15u)|(result>>31)|(result?0u:2u)|
        ((((a^b)&(a^result))>>31)<<2)|((a<b)?8u:0u);
}
static __attribute__((always_inline)) inline sf_u32 sf_scan8(sf_u32 value)
{
    sf_u32 count=0;
    while(count<8 && !(value&0x80000000u)){value<<=1;++count;}
    return count;
}
static __attribute__((always_inline)) inline sf_u32 sf_scan8_flags(sf_u32 psr,sf_u32 count)
{ return (psr&~15u)|(count?0u:2u)|(count==8?8u:0u); }

/* Existing original register-shift probes: only low four count bits are
 * considered, and counts 9..15 clamp to eight. Large logical shifts in the
 * library are explicit byte loops; do not replace an unbounded raw register
 * shift with ordinary C x<<count. Zero count leaves the word unchanged.
 */
static __attribute__((always_inline)) inline unsigned sf_cpu_shift_count(unsigned count)
{ count&=15;return count>8?8:count; }
static __attribute__((always_inline)) inline sf_u32 sf_lsl32(sf_u32 value,unsigned count)
{ return value<<sf_cpu_shift_count(count); }
static __attribute__((always_inline)) inline sf_u32 sf_lsr32(sf_u32 value,unsigned count)
{ return value>>sf_cpu_shift_count(count); }

typedef struct {sf_u32 word,count;} sf_normalized_words;
static __attribute__((always_inline)) inline sf_normalized_words
sf_normalize_words(sf_u32 high,sf_u32 low)
{
    sf_normalized_words result;
    sf_u32 word=high?high:low;
    sf_u32 offset=high?0u:32u;
    if(!word){
        /* Compatibility with the actual zero path, not clz64(0). Native
         * offset starts at 32, compares 24 before its unconditional delayed
         * +8, and wraps modulo 2^32. Keep the huge loop observable to the
         * compiler through ordinary volatile C scratch. Full zero completion
         * is NOT an oracle-tested input; bounded nonreturn evidence is kept.
         */
        volatile sf_u32 zero_offset=32;
        for(;;){sf_u32 before=zero_offset;zero_offset=before+8;if(before==24)break;}
        result.word=0;result.count=zero_offset+8;return result;
    }
    while(!(word&0xff000000u)){word<<=8;offset+=8;}
    result.word=word;result.count=offset+sf_scan8(word);return result;
}

/* No floating expression, divide/remainder operator or clz builtin: the
 * original arithmetic and normalization quirks are recovered as C policy.
 * Shared helper additions are owned by the coordinating agent.
 */
#endif
