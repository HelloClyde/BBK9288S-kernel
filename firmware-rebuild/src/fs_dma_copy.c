/* SPDX-License-Identifier: Apache-2.0
 * Complete semantic recovery of 020830b4..02083264. Ordinary copying and
 * DMA setup/polling are C. Only PSR reads/writes require CPU assembly. */
#include "native_fs_dma_copy.h"
typedef unsigned u32;typedef unsigned short u16;typedef unsigned char u8;
_Static_assert(sizeof(void*)==4&&sizeof(u32)==4&&sizeof(u16)==2,"C33 memory ABI");
#define BYTE(a) (*(volatile u8*)(u32)(a))
#define HALF(a) (*(volatile u16*)(u32)(a))
#define WORD(a) (*(volatile u32*)(u32)(a))

static __attribute__((naked,noinline)) u32 fs_dma_psr_enter(void)
{__asm__ volatile("ld.w %r4, %psr\nld.w %r5, 0\nld.w %psr, %r5\nret\n");}
static __attribute__((naked,noinline)) void fs_dma_psr_restore(u32 saved)
{__asm__ volatile("ld.w %psr, %r6\nret\n");}

/* The factory rounds signed addresses towards zero before comparing their
 * remainders. All arithmetic here wraps as C33 words, including high bits. */
static u32 remainder4(u32 p)
{return p-(((int)p<0?p+3u:p)&~3u);}
static u32 remainder2(u32 p)
{return p-((p+(p>>31))&~1u);}

__attribute__((used,noinline,section(".c_native_fs_dma_copy")))
unsigned native_fs_dma_copy(unsigned destination,unsigned source,unsigned size)
{
    u32 initial=destination,d=destination,s=source,n=size;
    if(n<=3u){
        while(n){BYTE(d)=BYTE(s);++d;++s;--n;}
        return initial;
    }
    if((s&3u)||(d&3u)){
        u32 sr=remainder4(s),dr=remainder4(d);
        if(sr==dr){
            u32 prefix=4u-sr;
            n-=prefix;
            while(prefix){BYTE(d)=BYTE(s);++d;++s;--prefix;}
        }else if((s&1u)||(d&1u)){
            if(remainder2(s)==remainder2(d)){
                BYTE(d)=BYTE(s);++d;++s;--n;
            }else{
                while(n){BYTE(d)=BYTE(s);++d;++s;--n;}
                return initial;
            }
        }
    }
    if(n<=511u){
        if(!(d&3u)&&!(s&3u)){
            u32 count=n>>2;
            while(count){WORD(d)=WORD(s);d+=4u;s+=4u;--count;}
            n&=3u;
        }else{
            u32 count=n>>1;
            while(count){HALF(d)=HALF(s);d+=2u;s+=2u;--count;}
            n&=1u;
        }
        while(n){BYTE(d)=BYTE(s);++d;++s;--n;}
        return d;
    }
    u32 saved=fs_dma_psr_enter();
    WORD(0x48240u)=0;
    HALF(0x48240u)=(u16)(n>>1);
    BYTE(0x48243u)=0x80u;
    WORD(0x48244u)=s;
    BYTE(0x48247u)&=0x0fu;
    BYTE(0x48247u)|=0x70u;
    WORD(0x48248u)=d;
    BYTE(0x4824bu)&=0x0fu;
    BYTE(0x4824bu)|=0x70u;
    BYTE(0x4824cu)|=1u;
    BYTE(0x4029au)|=4u;
    while(BYTE(0x4824cu)&1u){}
    fs_dma_psr_restore(saved);
    if(n&1u)BYTE(d+n-1u)=BYTE(s+n-1u);
    return d;
}
