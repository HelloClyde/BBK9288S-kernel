/* SPDX-License-Identifier: Apache-2.0
 * C33 CPU boundary for the original Q31 product and dot-product leaves.
 * The pinned C33 compiler has no source intrinsic for MLT.H or MAC.
 * Preserve the hardware accumulator behavior, implicit registers and
 * low-halfword behavior of the hardware operations. The empty register
 * barriers keep the shift before RET, outside its optional delay slot. */
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))

FN(native_audio_iram_Product32)
int native_audio_iram_Product32(int first,int second)
{
    register unsigned product __asm__("r4");
    __asm__ volatile("mlt.h %1, %2\n\tld.w %0, %%alr"
                     : "=r"(product) : "r"(first),"r"(second));
    product<<=1;
    __asm__ volatile("" : "+r"(product));
    return (int)product;
}

FN(native_audio_iram_Mac32)
int native_audio_iram_Mac32(int initial,int count,const short *left,const short *right)
{
    register unsigned result __asm__("r4");
    register const short *x __asm__("r8")=left;
    register const short *y __asm__("r9")=right;
    __asm__ volatile("ld.w %%alr, %4\n\tmac %1\n\tld.w %0, %%alr"
                     : "=r"(result),"+r"(count),"+r"(x),"+r"(y)
                     : "r"(initial) : "memory");
    result<<=1;
    __asm__ volatile("" : "+r"(result));
    return (int)result;
}

