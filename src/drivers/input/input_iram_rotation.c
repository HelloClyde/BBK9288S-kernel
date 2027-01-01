/* SPDX-License-Identifier: Apache-2.0
 * Both placements rotate the same 240 x 160, 2-bit packed framebuffer.
 * The three known callers keep using the unrolled C service. The entry
 * copied by the original bootstrap remains callable at IRAM 0x74.
 */
#include "native_lcd_pixels.h"
#include "native_input_iram.h"
#include "native_cpu_ie.h"

/* The same entry code runs in IRAM and at its linked address. Only the
 * CPU can mask and restore PSR around the saved R0 through R14.
 * The compiler emits the body call and return on both placements. */
void native_input_BootRotate_body(void);
#define FRAME(section_name,entry,body) \
    __attribute__((used,noinline,section(section_name))) void entry(void) \
    { \
        __asm__ volatile("pushn %%r14\nld.w %%r0, %%psr\npushn %%r0\n" \
                         "ld.w %%r0, %0\nld.w %%psr, %%r0" \
                         :: "i"(C33_PSR_CLEARED) : "memory","cc"); \
        body(); \
        __asm__ volatile("popn %%r0\nld.w %%psr, %%r0\npopn %%r14" ::: "memory"); \
    }

FRAME(".c_native_input_RotatePortraitScreen",
      native_input_RotatePortraitScreen,native_input_RotatePortraitScreen_body)
FRAME(".rotate_entry",native_input_BootRotate,native_input_BootRotate_body)

/* The assembler has no C33 intrinsic for SWAP. Keep the wide service's
 * volatile local to prevent an invalid register RR by 24 on this CPU. */
#define STORE(value) do { \
    volatile unsigned v=(value); \
    *(volatile unsigned*)to=((v&255u)<<24)|((v&0xff00u)<<8)|((v>>8)&0xff00u)|(v>>24); \
    to+=BBK_PORTRAIT_PITCH; \
}while(0)

static inline __attribute__((always_inline)) void rotate_pixels(unsigned compact)
{
    volatile unsigned char *output=(volatile unsigned char*)BBK_LCD_PORTRAIT;
    const volatile unsigned char *column=(const volatile unsigned char*)BBK_LCD_BOTTOM_ROW;
    for(unsigned band=0;band<BBK_LANDSCAPE_PITCH/2;++band,column+=2){
        const volatile unsigned char *source=column;
        for(unsigned group=0;group<BBK_PORTRAIT_PITCH/4;++group){
            unsigned a=0,b=0,c=0,d=0,e=0,f=0,g=0,h=0;
            /* The low slot leaves 32 aligned bytes for the eight words.
             * IRQs stay disabled, and all words are cleared before RET.
             * Sixteen left shifts by two discard every previous bit. */
            volatile unsigned *const acc=(volatile unsigned*)0x12cu;
            for(unsigned row=0;row<16;++row,source-=BBK_LANDSCAPE_PITCH){
                unsigned little=*(const volatile unsigned short*)source;
                unsigned word=((little&255u)<<8)|(little>>8);
                if(compact){
                    for(unsigned j=0;j<8;j++){
                        acc[j]=(acc[j]<<2)|((word>>14)&3u);
                        word<<=2;
                    }
                }else{
                    a=(a<<2)|((word>>14)&3u);b=(b<<2)|((word>>12)&3u);
                    c=(c<<2)|((word>>10)&3u);d=(d<<2)|((word>>8)&3u);
                    e=(e<<2)|((word>>6)&3u);f=(f<<2)|((word>>4)&3u);
                    g=(g<<2)|((word>>2)&3u);h=(h<<2)|(word&3u);
                }
            }
            volatile unsigned char *to=output+group*4;
            if(compact){
                for(volatile unsigned *ptr=acc;ptr!=acc+8;ptr++){
                    unsigned word=0,packed=*ptr;
                    for(unsigned k=0;k<4;k++){
                        word=(word<<8)|(packed&255u);
                        packed>>=8;
                    }
                    *(volatile unsigned*)to=word;
                    *ptr=0;
                    to+=BBK_PORTRAIT_PITCH;
                }
            }else{
                STORE(a);STORE(b);STORE(c);STORE(d);
                STORE(e);STORE(f);STORE(g);STORE(h);
            }
        }
        output+=8*BBK_PORTRAIT_PITCH;
    }
}

__attribute__((used,noinline,section(".c_body_native_input_RotatePortraitScreen")))
void native_input_RotatePortraitScreen_body(void)
{
    rotate_pixels(0);
}

__attribute__((used,noinline,section(".rotate_body")))
void native_input_BootRotate_body(void)
{
    rotate_pixels(1);
}
