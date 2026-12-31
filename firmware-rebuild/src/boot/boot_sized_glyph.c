/* SPDX-License-Identifier: Apache-2.0 */
#include "native_clock_display.h"
#include "gui_gal_driver_completion.h"

FN(native_input_CopyGlyph16)
void native_input_CopyGlyph16(volatile u8 *pixels,int x,int y,const volatile u8 *packed)
{
    unsigned pitch=(unsigned)((int)native_gui_fb_read_width/4);
    unsigned short at=(unsigned short)((unsigned)(short)y*pitch+(unsigned)((short)x>>2));
    volatile u8 *dest=pixels+at;
    for(unsigned i=0;i<64u;i+=4u){
        for(unsigned j=0;j<4u;++j)dest[j]=packed[i+j];
        dest=(volatile u8*)((unsigned)dest+(unsigned)((int)native_gui_fb_read_width/4));
    }
}

FN(native_input_DrawSizedGlyph)
void native_input_DrawSizedGlyph(volatile u8 *pixels,int x,int y,const volatile u8 *source,int length,unsigned inversion)
{
    const volatile u8 *nibbles=BBK_CLOCK_DISPLAY.expand_nibble;
    u8 expanded[146];
    x=(short)x;y=(short)y;length=(short)length;inversion=(u8)inversion;
    /* Unknown flag values inherit an arbitrary saved register on-device.
     * Reject invalid lengths which would consume uninitialised scratch or overflow it. */
    if(inversion>1u || length>72 ||
       (length<32 && length!=12 && length!=16 && length!=24))return;
    unsigned mask=inversion?255u:0u;
    for(int i=0;i<length;++i){
        expanded[2*i]=(u8)(mask^nibbles[source[i]>>4]);
        expanded[2*i+1]=(u8)(mask^nibbles[source[i]&15u]);
    }
    /* BlitRow stages up to two extra bytes on unaligned rows. */
    expanded[2*length]=expanded[2*length+1]=0;
    if(length==32){
        native_input_CopyGlyph16(pixels,x,y,expanded);
        return;
    }
    int width=16,height=16,pitch=4;
    if(length==16){width=8;pitch=2;}
    else if(length==24){width=height=12;}
    else if(length==12){width=6;height=12;pitch=2;}
    else if(length==72){width=height=24;pitch=6;}
    else if(length==48){width=12;height=24;}
    for(int row=0;row<height;++row)
        native_gui_packed2_BlitRow(pixels,x,(short)(y+row),width,expanded+row*pitch,0);
}

