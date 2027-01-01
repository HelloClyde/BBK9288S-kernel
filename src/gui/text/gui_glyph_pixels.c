/* SPDX-License-Identifier: Apache-2.0
 * Internal glyph and bitmap helpers. Pixel buffers here are RAM, and may
 * be unaligned for packed RGB triplets. */
#include "native_gui_core_resources.h"
#include "dc_abi.h"

int native_gui_text_FastSingleGlyph(int,int,int,unsigned char,unsigned);
int native_gui_text_FastDoubleGlyph(int,int,int,unsigned short,unsigned);

FN(native_gui_SetTextCharacterExtra)
int native_gui_SetTextCharacterExtra(int hdc,int extra)
{
    volatile DC *dc=screen_if_zero((volatile DC *)hdc);
    int old=I32(dc,BBK_DC_AT(character_extra));
    I32(dc,BBK_DC_AT(character_extra))=extra;
    return old;
}

FN(native_gui_bitmap_OutputAligned)
int native_gui_bitmap_OutputAligned(const void *buffer,int bytes)
{
    if(bytes==1 || bytes==3)return 1;
    if(bytes==2)return !((u32)buffer&1u);
    return bytes==4 && !((u32)buffer&3u);
}

/* Ten bytes per packed scanline, also used to preserve the background.
 * DrawPackedGlyph bounds each operation to this 1024-byte workspace. */
__attribute__((used,aligned(4),section(".bss.native_gui_glyph_scratch")))
volatile u8 native_gui_glyph_scratch[1024];

FN(native_gui_text_GlyphScratch)
u32 native_gui_text_GlyphScratch(void)
{
    return (u32)native_gui_glyph_scratch;
}

FN(native_gui_text_FillPixels)
void native_gui_text_FillPixels(volatile u8 *dest,unsigned pixel,int count,int bytes)
{
    if(bytes<1 || bytes>4)return;
    int length=(int)((u32)count*(u32)bytes);
    for(int i=0;i<length;i=add32(i,bytes)){
        dest[i]=(u8)pixel;
        if(bytes>=2)dest[i+1]=(u8)(pixel>>8);
        if(bytes>=3)dest[i+2]=(u8)(pixel>>16);
        if(bytes>=4)dest[i+3]=(u8)(pixel>>24);
    }
}

/* Two 4 x 16 ROM tables for a two-bit background and foreground.
 * A one-pixel-group left margin and ten-byte pitch are hard-coded. */
INLINE u8 expand_nibble(unsigned bg,unsigned fg,unsigned bits)
{
    const volatile u8 *background=(const volatile u8 *)(GUI_DRAW_DATA(background)+(bg<<4));
    const volatile u8 *foreground=(const volatile u8 *)(GUI_DRAW_DATA(foreground)+(fg<<4));
    return background[bits]|foreground[bits];
}

FN(native_gui_text_ExpandMask)
int native_gui_text_ExpandMask(int width,int height,const u8 *mask,unsigned unused,
                               volatile u8 *dest,unsigned bg,unsigned fg)
{
    (void)unused;
    int stride=sub32(width,1)/8+1;
    for(int row=0;row<height;row++){
        for(int col=0;col<stride;col++){
            unsigned pair=*mask++;
            dest[1+col*2]=expand_nibble(bg,fg,pair>>4);
            dest[2+col*2]=expand_nibble(bg,fg,pair&15u);
        }
        if(row<height-1)dest+=10;
    }
    return stride;
}

FN(native_gui_text_FastGlyph)
int native_gui_text_FastGlyph(int hdc,int x,int y,unsigned raw_code,unsigned raw_mode)
{
    unsigned char lead=(unsigned char)raw_code;
    unsigned char mode=(unsigned char)raw_mode;
    if(lead<=0x80)return native_gui_text_FastSingleGlyph(hdc,x,y,lead,mode);
    return native_gui_text_FastDoubleGlyph(hdc,x,y,(unsigned short)raw_code,mode);
}

FN(native_gui_bitmap_OrPixel)
void native_gui_bitmap_OrPixel(int depth,volatile u8 *dest,int index,const volatile u8 *src)
{
    if(depth==1 || depth==4){
        int group=depth==1 ? 8 : 2;
        int offset=depth==1 ? index/8 : index/2;
        int slot=index-offset*group;
        /* The one-bit path really uses 8, not 7. At byte boundaries the
         * shifted bit is truncated on the store. */
        int shift=depth==1 ? 8-slot : 4-slot*4;
        unsigned bits=*src & (depth==1 ? 1u : 15u);
        dest[offset]|=(u8)(bits<<shift);
        return;
    }
    unsigned bytes;
    if(depth==8)bytes=1;
    else if(depth==15 || depth==16)bytes=2;
    else if(depth==24)bytes=3;
    else if(depth==32)bytes=4;
    else return;
    dest+=(int)((u32)index*bytes);
    for(unsigned i=0;i<bytes;i++)dest[i]|=src[i];
}
