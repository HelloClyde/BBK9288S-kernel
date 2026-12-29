/* SPDX-License-Identifier: Apache-2.0
 * Packed page operations for SysGUI. Each byte holds four pixels.
 */
#include "native_screen_layout.h"
#include "native_gui_core_resources.h"
#include "gui_sys_draw_point.h"
void native_gui_hw_CopyBytes(const volatile u8 *,volatile u8 *,unsigned,unsigned);
static inline u8 load_at(unsigned base,int offset){return *(const volatile u8 *)(base+offset);}
static inline void store_at(unsigned base,int offset,u8 bits){*(volatile u8 *)(base+offset)=bits;}

#define PAGE_FN(n) __attribute__((used,noinline,section(".c_" #n)))
static inline u8 mask(unsigned base,unsigned count)
{
    return *(const volatile u8 *)(base+count);
}

static inline unsigned row_offset(int y)
{
    int width=(int)W32(BBK_SCREEN_WIDTH_ADDR,0);
    int pitch=(width+(width<0 ? 3 : 0))>>2;
    return (unsigned)pitch*(unsigned)y;
}

/* 020066e0 has distinct masks for aligned and unaligned left edges.
 * For an unaligned span within one byte the second update reads the
 * already modified byte. Preserve both stores and the original masks. */
PAGE_FN(native_gui_packed2_ClearLine)
void native_gui_packed2_ClearLine(volatile u8 *page,int x,int y,int width)
{
    x=(short)x;y=(short)y;width=(short)width;
    unsigned first=(unsigned)page+row_offset(y)+(unsigned)(x>>2);
    unsigned phase=((unsigned)x&3u)*2u;
    if(!phase){
        int whole=width>>2;
        for(int i=0;i<whole;++i)store_at(first,i,255);
        unsigned last=((unsigned)width&3u)*2u;
        if(last){
            u8 bits=load_at(first,whole)&mask(GUI_PAGE_DATA(lead),last);
            store_at(first,whole,bits|mask(GUI_PAGE_DATA(tail[8])-last,0));
        }
        return;
    }
    u8 bits=load_at(first,0)&mask(GUI_PAGE_DATA(right),phase);
    store_at(first,0,bits|mask(GUI_PAGE_DATA(left),phase));
    int end=x+width;
    unsigned tail=(unsigned)page+row_offset(y)+(unsigned)((end-1)>>2);
    unsigned keep=8u-(((unsigned)end&3u)*2u);
    int limit=(int)(tail-first);
    if(keep==8)limit=add32(limit,1);
    else{
        bits=load_at(tail,0)&mask(GUI_PAGE_DATA(lead),keep);
        store_at(tail,0,bits|mask(GUI_PAGE_DATA(tail),keep));
    }
    for(int i=1;i<limit;++i)store_at(first,i,255);
}

PAGE_FN(native_gui_packed2_ClearArea)
void native_gui_packed2_ClearArea(volatile u8 *page,int left,int top,int right,int bottom)
{
    int width=(short)((short)right-(short)left+1);
    for(int y=(short)top;y<=(short)bottom;++y)
        native_gui_packed2_ClearLine(page,(short)left,(short)y,width);
}

PAGE_FN(native_gui_ClearRect)
void native_gui_ClearRect(int hdc,int left,int top,int right,int bottom)
{
    if(left>right || top>bottom)return;
    volatile DC *dc=screen_if_zero((volatile DC *)hdc);
    sys_draw_point(dc,&left,&top);
    sys_draw_point(dc,&right,&bottom);
    if(W32(BBK_LCD_SHADOW_ENABLED_ADDR,0))
        native_gui_packed2_ClearArea((volatile u8 *)W32(BBK_LCD_SHADOW_ADDR,0),(short)left,(short)top,
                                     (short)right,(short)bottom);
    volatile u8 *page=(volatile u8 *)W32(D32(dc,BBK_DC_PREFIX(gc)),68);
    native_gui_packed2_ClearArea(page,(short)left,(short)top,(short)right,(short)bottom);
}

/* The 0200560c DMA fetch includes two bytes beyond the output pitch.
 * Only returned bytes need realignment. As in the original, the caller
 * must supply a readable source margin and a row fitting scratch[64].
 * An aligned crop copies its last byte without a partial-byte mask. */
PAGE_FN(native_gui_packed2_CropArea)
void native_gui_packed2_CropArea(const volatile u8 *src,int left,int top,int right,int bottom,
                                  int width,int height,volatile u8 *dest)
{
    (void)height;
    left=(short)left;top=(short)top;right=(short)right;bottom=(short)bottom;
    unsigned pixels=(unsigned short)(right-left+1);
    unsigned output=(pixels+3u)>>2;
    int span=(short)width+3;
    unsigned pitch=(unsigned short)((span+(span<0 ? 3 : 0))>>2);
    unsigned phase=(unsigned char)((left%4)*2);
    unsigned line=(unsigned)src+pitch*(unsigned)top+(unsigned)(left>>2);
    volatile u8 scratch[64];
    for(int y=top;y<=bottom;++y){
        native_gui_hw_CopyBytes((const volatile u8 *)line,scratch,output+2,0x77000000u);
        if(phase){
            for(unsigned i=0;i<output;++i){
                unsigned a=(unsigned)scratch[i]<<(phase&31);
                unsigned b=(unsigned)scratch[i+1]>>((8-phase)&31);
                scratch[i]=(u8)(a|b);
            }
            scratch[output-1]&=mask(GUI_PAGE_DATA(right),(pixels&3u)*2u);
        }
        native_gui_hw_CopyBytes(scratch,dest,output,0x77000000u);
        line+=pitch;
        dest+=output;
    }
}

PAGE_FN(native_gui_GetPartPicData)
unsigned native_gui_GetPartPicData(int width,int height,int x1,int y1,int x2,int y2,
                                   signed char *source,signed char *destination)
{
    if(x1>x2 || y1>y2 || x2>=width || y2>=height)return 0;
    native_gui_packed2_CropArea((const volatile u8 *)source,(short)x1,(short)y1,(short)x2,
                                (short)y2,(short)width,(short)height,(volatile u8 *)destination);
    return 1;
}
