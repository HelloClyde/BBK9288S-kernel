/* SPDX-License-Identifier: Apache-2.0 - stock glyph lookup/drawing logic.
 * Two register moves preserve the original implicit GPR inputs.
 * Lookup runs in the adjacent ordinary C body.
 * Unsupported sizes/encodings retain their real legacy register suppliers,
 * not zero substitutes. Their original unsafe domains are not run as tests.
 */
#include "native_screen_layout.h"
#include "native_input_glyph.h"
#include "native_input_pixels.h"
#include "native_gui_text_font.h"
#include "native_gui_rom_data.h"
extern const struct GuiRawFonts native_gui_rom_raw_fonts;
extern const struct GuiGbkFont native_gui_rom_gbk_font;
#include "native_subsystems.h"
#define GLYPH_BODY __attribute__((used,noinline,section(".c_body_native_input_GetGlyph")))
#define GLYPH_FN(name) __attribute__((used,noinline,section(".c_" #name)))
/* No CALL or stack adjustment. Both linker scripts require the body
 * to begin immediately after the final register move. */
__attribute__((used,naked,section(".c_native_input_GetGlyph")))
const unsigned char *native_input_GetGlyph(unsigned code,unsigned size)
{
    __asm__ volatile("ld.w %r8, %r0\nld.w %r9, %r2\n");
}
static __attribute__((always_inline)) inline const unsigned char *glyph_result(void)
{return (const unsigned char*)native_gui_text_glyph_buffer;}
GLYPH_BODY
const unsigned char *native_input_GetGlyph_body(unsigned code,unsigned size,unsigned initial_index,unsigned initial_bytes)
{
    unsigned short code16=(unsigned short)code;
    unsigned char text[2]={(unsigned char)code16,(unsigned char)(code16>>8)};
    unsigned variant=native_gui_text_CharacterVariant(text);
    unsigned lead=text[0],trail=text[1],bytes=initial_bytes,index=initial_index;
    size=(unsigned char)size;
    if(size==12)bytes=24;
    else if(size==16)bytes=32;
    else if(size==24)bytes=72;
    native_runtime_memset((unsigned)native_gui_text_glyph_buffer,0x55,bytes);
    if(bytes==24){
        /* These guarded ranges contain 72x94 and 9x94 cells. The 16-bit
         * index keeps both address loads anchored in the corresponding ROM
         * subarray instead of folding the encoding bias into the base. */
        if(lead>0xaf && lead<=0xf7 && trail>0xa0 && trail<=0xfe){
            index=(lead-0xb0)*94u+trail-0xa1;
            native_runtime_memcpy((unsigned)native_gui_text_glyph_buffer,(unsigned)((const volatile unsigned char *)&native_gui_rom_raw_fonts.letter_12x12)+(unsigned short)index*bytes,bytes);
            return glyph_result();
        }
        if(lead>0xa0 && lead<=0xa9 && trail>0xa0 && trail<=0xfe){
            index=(lead-0xa1)*94u+trail-0xa1;
            native_runtime_memcpy((unsigned)native_gui_text_glyph_buffer,(unsigned)((const volatile unsigned char *)&native_gui_rom_raw_fonts.symbol_12x12)+(unsigned short)index*bytes,bytes);
            return glyph_result();
        }
        struct u_FAT_FILE *file=native_gui_text_font_file;
        if(!file)return glyph_result();
        unsigned actual=native_fs_abs_read((void*)native_gui_text_glyph_buffer,index*bytes+0x1a84b0u,bytes,file);
        if(actual!=bytes)native_runtime_memset((unsigned)native_gui_text_glyph_buffer,0xaa,bytes);
        else if(variant){
            for(unsigned from=0,to=0;from<=23;from+=2,++to)native_gui_text_variant_buffer[to]=native_gui_text_glyph_buffer[from];
            return (const unsigned char*)native_gui_text_variant_buffer;
        }
    }else if(bytes==32){
        if(lead>0x80 && lead<=0xfe && trail>0x3f && trail<=0xfe && trail!=0x7f)
            index=(lead-0x81)*190u+trail-(trail>=0x80?0x41u:0x40u);
        unsigned source=(unsigned)((const volatile unsigned char *)&native_gui_rom_gbk_font.glyph)+index*bytes;
        if(!variant)native_runtime_memcpy((unsigned)native_gui_text_glyph_buffer,source,bytes);
        else for(unsigned from=0,to=0;from<=31;from+=2,++to)native_gui_text_glyph_buffer[to]=*(const volatile unsigned char*)(source+from);
    }else if(bytes==72){
        struct u_FAT_FILE *file=native_gui_text_font_file;
        if(!file)return glyph_result();
        unsigned actual=native_fs_abs_read((void*)native_gui_text_glyph_buffer,index*bytes,bytes,file);
        if(actual!=bytes)native_runtime_memset((unsigned)native_gui_text_glyph_buffer,0xaa,bytes);
        else if(variant==2){
            for(unsigned from=0,to=0;from<=71;from+=3,++to)native_gui_text_variant_buffer[to]=native_gui_text_glyph_buffer[from];
            return (const unsigned char*)native_gui_text_variant_buffer;
        }else if(variant==1){
            for(unsigned from=0,to=0;from<=71;from+=3,to+=2){native_gui_text_variant_buffer[to]=native_gui_text_glyph_buffer[from];native_gui_text_variant_buffer[to+1]=native_gui_text_glyph_buffer[from+1];}
            return (const unsigned char*)native_gui_text_variant_buffer;
        }
    }
    return glyph_result();
}
GLYPH_FN(native_input_DrawDoubleByteGlyph)
int native_input_DrawDoubleByteGlyph(unsigned x,unsigned y,unsigned code)
{
    x=(unsigned char)x;y=(unsigned char)y;
    /* The original6D34 supplies R0=x8 and always requests size16. In the
     * callee that size replaces its entry R2 with32 before any use. Passing
     * that proven32 assignment explicitly avoids any dependency on the C
     * compiler's incidental callee-saved GPR allocation.
     */
    const unsigned char *glyph=native_input_GetGlyph_body((unsigned short)code,16,x,32);
    unsigned slot=*(volatile unsigned*)BBK_LCD_MODE_ADDR==1?BBK_LCD_FRONT_ADDR:BBK_LCD_SHADOW_ADDR;
    volatile unsigned char *destination=(volatile unsigned char*)*(volatile unsigned*)slot;
    return native_input_DrawMonoGlyph(destination,(int)x,(int)y,glyph,16,16,32,0);
}
