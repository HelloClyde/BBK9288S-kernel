/* Packed row bit alignment and partial-byte merge. DMA submission is the
 * separately declared original hardware leaf, never a pixel-result fixture. */
#include "native_gui_rom_views.h"
#include "native_gui_packed_rows.h"
#define S native_gui_row_state
static inline u32 scratch_address(void){return (u32)&S.scratch[0];}
static inline void dma(const volatile u8 *src,volatile u8 *dst,int size)
{
    S.dma_source=(u32)src;S.dma_destination=(u32)dst;
    native_gui_hw_CopyBytes(src,dst,(u32)size,0x77000000u);
}
FN(native_gui_packed2_CopyRow)
void native_gui_packed2_CopyRow(void)
{
    S.use_dma=S.width>24;
    int pitch=(int)native_gui_fb_read_width/4;
    S.destination_offset=add32((int)((u32)pitch*(u32)(int)S.y),asr2(S.x));
    if(!((u32)(unsigned short)S.x&3u)&&!S.source_phase){
        S.destination=S.pixels+(u32)S.destination_offset;
        if(!S.use_dma){
            for(int i=0;i<asr2(S.width);i=add32(i,1))
                store_at(S.destination,i,load_at(S.source,i));
        }else dma((const volatile u8*)S.source,(volatile u8*)S.destination,asr2(S.width));
        int tail=(unsigned short)S.width&3;
        if(!tail)return;
        S.destination+=(u32)asr2(S.width);S.phase=tail*2;
        S.last_index=sub32(asr2(add32(S.width,3)),1);
        u8 part=load_at(S.source,S.last_index)&GUI_ROW_KEEP_HIGH[S.phase];S.partial=part;
        store_at(S.destination,0,(u8)((load_at(S.destination,0)&GUI_ROW_KEEP_LOW[S.phase])|part));
        return;
    }
    S.scratch_length=add32(asr2(add32(S.width,3)),2);
    if(!S.use_dma){
        int size=S.scratch_length;u32 source=S.source;
        for(int i=0;i<size;i=add32(i,1))store_at(scratch_address(),i+1,load_at(source,i));
    }else dma((const volatile u8*)S.source,&S.scratch[1],S.scratch_length);
    S.phase=((unsigned short)S.x&3)*2;
    S.first_bits=8-S.phase;S.carry=0;
    S.shift=add32(S.source_phase,S.first_bits);
    if(S.shift>8){S.shift=sub32(S.shift,8);S.carry=1;}
    if(S.shift==8)S.carry=1;
    else{
        S.complement=sub32(8,S.shift);S.scratch[0]=0;S.index=0;
        int count=S.scratch_length;unsigned right=(u8)S.complement,left=(u8)S.shift;int i=0;
        for(;i<count;i=add32(i,1)){
            u32 next=load_at(scratch_address(),i+1);
            store_at(scratch_address(),i,(u8)(load_at(scratch_address(),i)|(next>>(right&31))));
            store_at(scratch_address(),i+1,(u8)(load_at(scratch_address(),i+1)<<(left&31)));
        }
        S.index=i;
    }
    S.destination=S.pixels+(u32)S.destination_offset;
    u32 first=scratch_address()+(u32)S.carry;
    u8 part=load_at(first,0)&GUI_ROW_KEEP_LOW[S.phase];store_at(first,0,part);
    store_at(first,0,(u8)((load_at(S.destination,0)&GUI_ROW_KEEP_HIGH[S.phase])|part));
    int edge=(int)((u32)sub32(S.width,1)*2u);
    if(edge>=S.shift)S.last_index=add32(S.carry,add32(edge,S.phase)/8);
    else S.last_index=S.carry;
    S.phase=8-((add32(S.x,S.width)&3)*2);
    if(S.phase!=8){
        int bits=8-S.phase;
        S.partial=load_at(scratch_address(),S.last_index)&GUI_ROW_KEEP_HIGH[bits];
        pitch=(int)native_gui_fb_read_width/4;
        S.destination=S.pixels+(u32)pitch*(u32)(int)S.y+(u32)asr2(sub32(add32(S.x,S.width),1));
        S.partial=(u8)((load_at(S.destination,0)&GUI_ROW_KEEP_LOW[bits])|S.partial);
        store_at(scratch_address(),S.last_index,S.partial);
    }
    S.destination=S.pixels+(u32)S.destination_offset;
    if(!S.use_dma){
        for(int i=0;i<sub32(S.last_index,sub32(S.carry,1));i=add32(i,1))
            store_at(S.destination,i,load_at(scratch_address(),add32(i,S.carry)));
    }else{
        int start=S.carry;
        dma((const volatile u8*)(scratch_address()+(u32)start),(volatile u8*)S.destination,sub32(S.last_index,sub32(start,1)));
    }
}
FN(native_gui_packed2_BlitRow)
void native_gui_packed2_BlitRow(volatile u8 *pixels,int x,int y,int width,const volatile u8 *source,unsigned phase)
{
    S.pixels=(u32)pixels;S.x=(short)x;S.y=(short)y;S.width=(short)width;
    S.source=(u32)source;S.source_phase=(u8)phase;native_gui_packed2_CopyRow();
}
FN(native_gui_packed2_SolidRow)
void native_gui_packed2_SolidRow(volatile u8 *pixels,int x,int y,int width,unsigned color)
{
    u8 pattern[62];u8 byte=(u8)((color&3u)*85u);
    for(unsigned i=0;i<62;++i)pattern[i]=byte;
    native_gui_packed2_BlitRow(pixels,(short)x,(short)y,(short)width,pattern,0);
}
FN(native_gui_fb2_DrawHLine)
void native_gui_fb2_DrawHLine(volatile GC *gc,int x,int y,int width,unsigned color)
{
    if(native_gui_fb_shadow_enabled)native_gui_packed2_SolidRow(native_gui_fb_shadow_pixels,x,y,width,(u8)color);
    native_gui_packed2_SolidRow(gc->pixels,x,y,width,(u8)color);
}
FN(native_gui_fb2_DrawVLine)
void native_gui_fb2_DrawVLine(volatile GC *gc,int x,int y,int height,unsigned color)
{
    int end=add32(y,height);
    for(;y<end;y=add32(y,1))native_gui_fb2_DrawPixel(gc,x,y,color&3u);
}
FN(native_gui_gc_FillRect)
void native_gui_gc_FillRect(volatile GC *gc,int x,int y,int width,int height,unsigned color)
{
    u32 remaining=(u32)height;
    while(remaining){
        RawAxis draw=gc->draw_hline;
        draw(gc,x,y,width,color);y=add32(y,1);--remaining;
    }
}

/* Existing GUI initialization owns all writes, including cold startup. */
__attribute__((used,aligned(4),section(".bss.native_gui_row_state")))
__typeof__(native_gui_row_state) native_gui_row_state;
_Static_assert(sizeof(native_gui_row_state)==140,"native_gui_row_state RAM extent");

/* Fixed uninitialized storage. Only existing GUI routines write it. */
__attribute__((used,aligned(4),section(".bss.native_gui_fb_shadow_enabled")))
__typeof__(native_gui_fb_shadow_enabled) native_gui_fb_shadow_enabled;
_Static_assert(sizeof(native_gui_fb_shadow_enabled)==4,"native_gui_fb_shadow_enabled RAM extent");
