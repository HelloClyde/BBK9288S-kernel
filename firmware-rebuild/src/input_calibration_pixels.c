/* SPDX-License-Identifier: Apache-2.0 - five complete stock drawing bodies.
 * This WIP does not implement the low-IRAM display supplier or sampling.
 * Original unsafe oversized/uninitialized-buffer inputs are not acceptance
 * domains; normal font callers supply at most 72 bytes and bounded rectangles.
 */
#include "native_input_pixels.h"
#include "native_gui_packed_rows.h"
extern unsigned native_runtime_memset(unsigned,unsigned,unsigned);
#define WORD(at) (*(volatile unsigned*)(at))
static __attribute__((always_inline)) inline volatile u8 *buffer(unsigned address)
{ return (volatile u8*)WORD(address); }
static __attribute__((always_inline)) inline int round_divide_four(int value)
{
    if(value<0)value=add32(value,3);
    return asr2(value);
}
FN(native_input_ClearCalibrationScreen)
void native_input_ClearCalibrationScreen(void)
{
    *(volatile unsigned*)buffer(0x226809cu)=0xffffffffu;
    volatile u8 *screen=buffer(0x226809cu);
    native_gui_hw_CopyBytes(screen,screen+4,0x257c,0x77000000u);
}
FN(native_input_FillBufferRect)
void native_input_FillBufferRect(volatile u8 *destination,int x,int y,int width,int height,unsigned color)
{
    u8 line[62];
    x=(short)x;y=(short)y;width=(short)width;height=(short)height;
    unsigned shade=color&3u;
    unsigned pattern=shade==0?0:shade==1?0x55u:shade==2?0xaau:0xffu;
    native_runtime_memset((unsigned)line,pattern,sizeof line);
    unsigned row=(unsigned short)y;
    while((int)row<add32(y,height)){
        native_gui_packed2_BlitRow(destination,x,(short)row,width,line,0);
        row=(unsigned short)(row+1u);
    }
}
FN(native_input_FillCalibrationRect)
void native_input_FillCalibrationRect(int x,int y,int width,int height,unsigned color)
{
    native_input_FillBufferRect(buffer(0x226809cu),(short)x,(short)y,(short)width,(short)height,color&255u);
}
FN(native_input_DrawMonoGlyph)
int native_input_DrawMonoGlyph(volatile u8 *destination,int x,int y,const u8 *source,int width,int height,int source_bytes,unsigned inversion)
{
    u8 expanded[144];
    const volatile u8 *nibbles=(const volatile u8*)0x2099068u;
    x=(short)x;y=(short)y;width=(short)width;height=(short)height;source_bytes=(short)source_bytes;
    inversion=(u8)inversion;
    unsigned next=0;
    for(int j=0;j<source_bytes;++j){
        u8 value=source[j];
        expanded[next++]=(u8)~(inversion^nibbles[value>>4]);
        expanded[next++]=(u8)~(inversion^nibbles[value&15u]);
    }
    int pitch=asr2(add32(width,7))&~1;
    const u8 *row_source=expanded;
    for(int row=y;row<add32(y,height);row=add32(row,1)){
        native_gui_packed2_BlitRow(destination,x,(short)row,width,row_source,0);
        row_source+=pitch;
    }
    return 0;
}
FN(native_input_DrawAsciiGlyph)
void native_input_DrawAsciiGlyph(int x,int y,unsigned character)
{
    const volatile u8 *font=(const volatile u8*)0x209e1d4u+(character&255u)*16u;
    unsigned offset=(unsigned)y*(unsigned)round_divide_four((int)WORD(0x23806d4u))+(unsigned)asr2(x);
    for(unsigned row=0;row<16;++row){
        unsigned bits=font[row];
        unsigned first=255,second=255;
        if(bits&0x80)first&=0x3f;
        if(bits&0x40)first&=0xcf;
        if(bits&0x20)first&=0xf3;
        if(bits&0x10)first&=0xfc;
        if(bits&8)second&=0x3f;
        if(bits&4)second&=0xcf;
        if(bits&2)second&=0xf3;
        if(bits&1)second&=0xfc;
        unsigned screen_slot=WORD(0x23806d0u)==1?0x2268098u:0x226809cu;
        volatile u8 *screen=buffer(screen_slot);
        screen[offset]=(u8)first;
        screen=buffer(screen_slot);
        screen[offset+1]=(u8)second;
        offset+=(unsigned)round_divide_four((int)WORD(0x23806d4u));
    }
}
