/* SPDX-License-Identifier: Apache-2.0
 * Packed logical row operations over the ordinary physical 160x240 mode.
 * Unaligned source rows are snapshotted before destination writes, preserving
 * the factory overlap ordering. Negative/zero private row widths were unsafe
 * factory inputs and are outside the ordinary clipped-driver domain.
 */
#include "native_gui_packed_operations.h"
#define OP_FN(n) __attribute__((used,noinline,section(".c_" #n)))
static int plus(int a,int b){return (int)((u32)a+(u32)b);}
static int floor4(int a){return (int)(((u32)a>>2)|(a<0?0xc0000000u:0));}
/* Receive the automatic-buffer address before checking the copy loop. Keep
 * the small loop unoptimized so the pinned C33 compiler cannot place a stack
 * address add between its compare and exit branch. */
__attribute__((noinline,optnone)) static void snapshot_row(u8 *to,const volatile u8 *from,int count)
{
    for(int i=0;i<count;++i)to[i]=from[i];
}
OP_FN(native_gui_packed2_ApplyByteOperation)
unsigned native_gui_packed2_ApplyByteOperation(unsigned source,unsigned destination,unsigned operation)
{
    source&=255;destination&=255;operation&=255;
    switch(operation){case 1:return source|destination;case 2:return source&destination;
    case 3:return (~source)&255;case 4:return (~destination)&255;default:return source;}
}
OP_FN(native_gui_packed2_OperationRow)
void native_gui_packed2_OperationRow(volatile u8 *pixels,int x,int y,int width,const volatile u8 *source,unsigned phase,unsigned operation)
{
    x=(short)x;y=(short)y;width=(short)width;phase=(u8)phase;operation=(u8)operation;
    if(width<=0)return;
    u8 snapshot[64];
    if(operation!=4 && (((u32)x&3u)||phase)){
        int count=floor4(plus(width,3))+2;
        snapshot_row(snapshot,source,count);
        source=snapshot;
    }
    int last=plus(x,width-1),first_byte=floor4(x),last_byte=floor4(last);
    int pitch=(int)native_gui_fb_read_width/4;
    for(int byte=first_byte;byte<=last_byte;byte=plus(byte,1)){
        unsigned first_lane=byte==first_byte?((u32)x&3u):0;
        unsigned last_lane=byte==last_byte?((u32)last&3u):3;
        unsigned mask=(255u>>(2*first_lane))&((255u<<(2*(3-last_lane)))&255u);
        int offset=(int)((u32)y*(u32)pitch+(u32)byte);
        unsigned before=*(volatile u8*)((u32)pixels+(u32)offset),packed=0;
        if(operation!=4){
            if(!((u32)x&3u)&&!phase)packed=source[byte-first_byte];
            else for(unsigned lane=first_lane;lane<=last_lane;++lane){
                unsigned pixel=(u32)byte*4u+lane-(u32)x;
                unsigned bit=phase+2u*pixel,value=source[bit>>3],within=bit&7u;
                if(within==7)value=((value<<8)|source[(bit>>3)+1])>>7;
                else value>>=6-within;
                packed|=(value&3u)<<(6-2*lane);
            }
        }
        unsigned after=native_gui_packed2_ApplyByteOperation(packed,before,operation);
        /* At 0200659a and 0200660c the factory driver processes both
         * partial edges, even when they share the same byte. The tail
         * reads the staged leading edge, not the raw source. Inversion
         * therefore also affects lanes before x on these short rows. */
        if(first_byte==last_byte && (first_lane||phase) && last_lane!=3u){
            unsigned lead=255u>>(2*first_lane);
            unsigned staged=(after&lead)|(before&~lead);
            after=native_gui_packed2_ApplyByteOperation(staged,before,operation);
            mask=(255u<<(2*(3-last_lane)))&255u;
        }
        *(volatile u8*)((u32)pixels+(u32)offset)=(u8)((before&~mask)|(after&mask));
    }
}
OP_FN(native_gui_packed2_InvertPackedBox)
void native_gui_packed2_InvertPackedBox(volatile u8 *pixels,int left,int top,int right,int bottom)
{
    for(int row=top;row<=bottom;row=plus(row,1))
        native_gui_packed2_OperationRow(pixels,(short)left,(short)row,(short)plus(right,plus((int)(0u-(u32)left),1)),0,0,4);
}
