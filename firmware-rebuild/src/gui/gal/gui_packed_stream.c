/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_rom_views.h"
#include "native_clock_display.h"
#include "gui_gal_driver_completion.h"
extern volatile u8 *volatile native_gui_fb_front_pixels;

/* 02005388 consumes only the bytes needed for the field, unlike ReadBits. */
FN(native_gui_packed2_ReadField)
unsigned char native_gui_packed2_ReadField(const volatile u8 *source,volatile u8 *phase,volatile unsigned short *index,unsigned count)
{
    count=(u8)count;
    unsigned value=source[*index],entry=*phase;
    value=(u8)((value>>(entry&31u))<<(entry&31u));
    if(8-(int)entry>=(int)count){
        unsigned old=*phase,shift=(8u-count-old)&31u;
        value=(u8)(value<<shift);
        value=(value>>shift)>>(entry&31u);
        unsigned next=(u8)(old+count);
        *phase=(u8)next;
        if(next>7u){
            *phase=0;
            *index=(unsigned short)(*index+1u);
        }
        return (u8)value;
    }
    unsigned carry=(u8)(count+248u+*phase);
    unsigned short next=(unsigned short)(*index+1u);
    *index=next;
    unsigned old=*phase,lower=value>>(old&31u);
    unsigned high=source[next],shift=(8u-carry)&31u;
    high=(u8)(high<<shift);
    high>>=shift;
    *phase=(u8)carry;
    return (u8)(lower|(high<<((8u-old)&31u)));
}

/* The stream has no inter-row padding. Assemble all rows in the front
 * buffer before writing any pixels back into the destination. */
FN(native_gui_packed2_PutStream)
void native_gui_packed2_PutStream(volatile u8 *pixels,int x,int y,int width,int height,const volatile u8 *source)
{
    const volatile u8 *masks=BBK_CLOCK_DISPLAY.mono_masks;
    volatile u8 scratch[64],input_shift=0;
    volatile unsigned short input_index=0;
    x=(short)x;y=(short)y;width=(short)width;height=(short)height;
    if(width<=0||width>251)return;
    unsigned linear=(unsigned)y*native_gui_fb_read_width+(unsigned)x;
    unsigned phase=(linear&3u)*2u,first=4u-(linear&3u),padding=255;
    if(first>(unsigned)width){
        padding=(u8)(first-(unsigned)width);
        first=(u8)width;
    }
    unsigned bits=(u8)(first*2u);
    volatile u8 *stage=native_gui_fb_front_pixels;
    unsigned used=0;
    for(unsigned row=(unsigned short)y;(int)row<y+height;row=(unsigned short)(row+1u)){
        unsigned short di=(unsigned short)(linear>>2);
        unsigned delta=row-(unsigned)y;
        unsigned at=di+delta*(unsigned)((int)native_gui_fb_read_width/4);
        used=0;
        unsigned value=(u8)((unsigned)native_gui_packed2_ReadField(source,&input_shift,&input_index,bits)<<(8u-bits));
        if(padding!=255u)value>>=padding*2u;
        unsigned old=pixels[at];
        for(unsigned n=phase;n<phase+bits;++n)old&=~(unsigned)masks[7u-n];
        scratch[used++]=(u8)(old|value);
        di=(unsigned short)(di+1u);
        if(first!=(unsigned)width){
            unsigned remain=(unsigned short)(((unsigned)width-first)*2u);
            while(remain>7u){
                scratch[used++]=native_gui_packed2_ReadField(source,&input_shift,&input_index,8);
                di=(unsigned short)(di+1u);
                remain-=8u;
            }
            if(remain){
                unsigned tail=native_gui_packed2_ReadField(source,&input_shift,&input_index,remain);
                at=di+delta*(unsigned)((int)native_gui_fb_read_width/4);
                unsigned prior=pixels[at];
                scratch[used++]=(u8)(((prior>>remain)<<remain)|tail);
            }
        }
        native_gui_hw_CopyBytes(scratch,stage,used,0x77000000u);
        stage+=used;
    }
    stage=native_gui_fb_front_pixels;
    volatile u8 *dest=pixels+(linear>>2);
    for(unsigned row=(unsigned short)y;(int)row<y+height;row=(unsigned short)(row+1u)){
        native_gui_hw_CopyBytes(stage,dest,used,0x77000000u);
        stage+=used;
        dest=(volatile u8*)((unsigned)dest+(unsigned)((int)native_gui_fb_read_width/4));
    }
}

FN(native_gui_packed2_GetStream)
void native_gui_packed2_GetStream(const volatile u8 *pixels,int x,int y,int width,int height,volatile u8 *output)
{
    volatile u8 work[64];
    unsigned short out_index=0;
    unsigned phase=0;
    x=(short)x;y=(short)y;width=(short)width;height=(short)height;
    if(width<=0||width>251)return;
    /* Native scratch past the valid row starts unspecified. Initialise once
     * and preserve it between rows including the final extra byte store. */
    for(unsigned i=0;i<64u;++i)work[i]=0;
    for(unsigned row=(unsigned short)y;(int)row<y+height;row=(unsigned short)(row+1u)){
        unsigned bits=(unsigned short)((unsigned)width*2u);
        work[0]=0;
        native_gui_packed2_ReadPackedRow(pixels,x,(short)row,width,work+1);
        if(phase){
            unsigned free=8u-phase;
            for(unsigned i=0;i<=62u;++i){
                work[i]=(u8)(work[i]|(work[i+1u]<<phase));
                work[i+1u]=(u8)(work[i+1u]>>free);
            }
            unsigned old=output[out_index];
            unsigned mask=GUI_PACKED_TAIL_MASKS[phase];
            output[out_index]=(u8)((old&mask)|work[0]);
            if(bits<free){
                phase+=bits;
                continue;
            }
            out_index=(unsigned short)(out_index+1u);
            bits-=free;
        }
        /* 02006264 stores first, then checks even when bits became zero. */
        for(unsigned i=0;;++i){
            output[out_index]=work[i+1u];
            if(bits<=7u)break;
            out_index=(unsigned short)(out_index+1u);
            bits-=8u;
        }
        phase=bits;
    }
}
