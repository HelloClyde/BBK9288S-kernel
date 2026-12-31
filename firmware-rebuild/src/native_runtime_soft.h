/* SPDX-License-Identifier: Apache-2.0
 * Shared PRIVATE ABI for the complete original soft arithmetic recovery.
 * This transports architectural register words only, not encoded operations.
 * The algorithms and flags policy belong to separate maintainable C bodies.
 */
#ifndef SOFT_PRIVATE_ABI_H
#define SOFT_PRIVATE_ABI_H
#include "native_runtime_register_frame.h"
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

#define SF_SPECIAL_WORDS 3
C33_ARITH_LAYOUT(sf_cpu_frame,SF_SPECIAL_WORDS);
_Static_assert(__builtin_offsetof(sf_cpu_frame,psr)==0 &&
               __builtin_offsetof(sf_cpu_frame,alr)==4 &&
               __builtin_offsetof(sf_cpu_frame,ahr)==8, "C33 saved arithmetic state");

#define SF_BODY(name) __attribute__((used,noinline,section(".c_body_" #name))) \
    void name##_body(volatile sf_cpu_frame *f)
/* C33 register bridge, built and checked as one indivisible section.
 * Its four-byte naked entry saves R0..R14 and reserves PSR/ALR/AHR.
 * Execution continues at the adjacent local symbol, without a second CALL.
 * That continuation never receives an ordinary ABI call or returns to the
 * entry. It may not allocate stack space, take arguments, or be reordered.
 * Its incoming SP is the address of the register image described above.
 * The private C frame is accessed through volatile fields. The special
 * register transfers, stack release and POPN remain explicit. The compiler
 * passes the saved frame in R6 and returns to the original caller. The
 * empty memory barrier after all three stores keeps this argument setup
 * after the last use of R6 for the accumulator. It emits no instructions.
 * Only name##_body is callable through the ordinary C register ABI.
 * tools/soft_entry_audit.py verifies both symbols, compiler output and
 * relocations. tools/audit_c_stack.py checks the full machine template.
 */
#define SF_CPU_ENTRY(name,result_type,parameters) \
 __attribute__((used,naked,section(".c_" #name))) \
 result_type name parameters { \
    C33_ARITH_SAVE(SF_SPECIAL_WORDS); \
 } \
 __attribute__((used,noinline,section(".c_" #name))) \
 static void sf_transfer_##name(void) { \
    volatile sf_cpu_frame *frame=__builtin_stack_address(); \
    register sf_u32 captured __asm__("r6"); \
    __asm__ volatile("ld.w %0, %%psr" : "=r"(captured) :: "memory"); \
    frame->psr=captured; \
    __asm__ volatile("ld.w %0, %%alr" : "=r"(captured) :: "memory"); \
    frame->alr=captured; \
    __asm__ volatile("ld.w %0, %%ahr" : "=r"(captured) :: "memory"); \
    frame->ahr=captured; \
    __asm__ volatile("" ::: "memory"); \
    name##_body(frame); \
    register sf_u32 restored __asm__("r4")=frame->psr; \
    __asm__ volatile("ld.w %%psr, %0" :: "r"(restored): "memory","cc"); \
    restored=frame->alr; \
    __asm__ volatile("ld.w %%alr, %0" :: "r"(restored): "memory"); \
    restored=frame->ahr; \
    __asm__ volatile("ld.w %%ahr, %0\nadd %%sp, %1\npopn %%r14" \
        :: "r"(restored),"i"(C33_ARITH_WORDS(sf_cpu_frame)) : "memory"); \
 }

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

static __attribute__((always_inline)) inline sf_u32 sf_scan8(sf_u32 value)
{
    sf_u32 count=0;
    while(count<8 && !(value&0x80000000u)){value<<=1;++count;}
    return count;
}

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

enum {
    SF_SCAN_BITS = 8,
    SF_WORD_BITS = 32,
    SF_LAST_BYTE = SF_WORD_BITS - SF_SCAN_BITS
};

/* SCAN1 examines one byte. For two zero words, the original counter
 * starts at 32, compares the current offset with 24, and still adds 8
 * in the exit delay slot. The first match needs 2^29 iterations with
 * unsigned wrap. The final scan contributes 8 more, yielding 40.
 * Retain the volatile counter and the order of accesses. */
typedef struct {sf_u32 word,count;} sf_normalized_words;
static __attribute__((always_inline)) inline sf_normalized_words
sf_normalize_words(sf_u32 high,sf_u32 low)
{
    sf_normalized_words result;
    sf_u32 word=high?high:low;
    sf_u32 offset=high?0u:(sf_u32)SF_WORD_BITS;
    if(!word){
        volatile sf_u32 zero_offset=SF_WORD_BITS;
        for(;;){
            sf_u32 before=zero_offset;
            zero_offset=before+SF_SCAN_BITS;
            if(before==SF_LAST_BYTE)break;
        }
        result.word=0;
        result.count=zero_offset+SF_SCAN_BITS;
        return result;
    }
    while(!(word&0xff000000u)){word<<=SF_SCAN_BITS;offset+=SF_SCAN_BITS;}
    result.word=word;result.count=offset+sf_scan8(word);return result;
}

/* No floating expression, divide/remainder operator or clz builtin: the
 * original arithmetic and normalization quirks are recovered as C policy.
 * Shared helper additions are owned by the coordinating agent.
 */
#endif
