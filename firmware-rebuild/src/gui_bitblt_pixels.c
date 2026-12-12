/* SPDX-License-Identifier: Apache-2.0
 * Packed two-bit framebuffer transfers. Pixel expansion is separate from
 * packed row insertion so every overlapping copy reads a complete snapshot.
 */
#include "raster_pixel.h"
#include "native_gui_bitblt.h"
#include "native_runtime.h"
void native_gui_packed2_BlitRow(volatile u8*,int,int,int,const volatile u8*,unsigned);
FN(native_gui_packed2_UnpackRow)
void native_gui_packed2_UnpackRow(const volatile u8 *source,unsigned shift,volatile u8 *out,unsigned width)
{
    shift=(u8)shift;width=(unsigned short)width;
    /* GetRow supplies one of these four two-bit lanes. Constant shifts keep
     * the fixed C33 compiler from lowering each variable shift to a loop.
     * Keep every volatile byte read immediately before its corresponding
     * output store, including overlapping source/output buffers. */
    if(shift<=6 && !(shift&1u)){
        while(width){
            switch(shift){
            case 6:
                *out++=(u8)((*source>>6)&3u);
                if(!--width)return;
            case 4:
                *out++=(u8)((*source>>4)&3u);
                if(!--width)return;
            case 2:
                *out++=(u8)((*source>>2)&3u);
                if(!--width)return;
            case 0:
                *out++=(u8)(*source&3u);
                --width;++source;shift=6;
            }
        }
        return;
    }
    /* Preserve the original byte-sized shift progression for other direct
     * helper inputs; only normal packed-pixel lanes take the fast path. */
    for(unsigned i=0;i<width;i++){
        *out++=(u8)((*source>>(shift&31u))&3u);
        if(shift==0){shift=6;++source;}else shift=(u8)(shift-2u);
    }
}
FN(native_gui_packed2_GetRow)
void native_gui_packed2_GetRow(const volatile u8 *pixels,int x,int y,int width,volatile u8 *out)
{
    unsigned linear=(unsigned)(int)(short)y*native_gui_fb_read_width+(unsigned)(int)(short)x;
    native_gui_packed2_UnpackRow(pixels+(linear>>2),((~linear)&3u)*2u,out,(unsigned short)width);
}
FN(native_gui_packed2_GetBox)
void native_gui_packed2_GetBox(const volatile u8 *pixels,int x,int y,int width,int height,volatile u8 *out,int stride)
{
    x=(short)x;y=(short)y;width=(short)width;int end=y+(short)height;
    for(unsigned row=(unsigned short)y;(int)row<end;row=(unsigned short)(row+1)){
        native_gui_packed2_GetRow(pixels,x,(short)row,width,out);out+=stride;
    }
}
FN(native_gui_packed2_PutBox)
void native_gui_packed2_PutBox(volatile u8 *pixels,int x,int y,int width,int height,const volatile u8 *source,int stride)
{
    x=(short)x;y=(short)y;width=(short)width;int end=y+(short)height;
    /* Retain the fully initialized 72-byte automatic object and the exact
     * old stride-packing path whenever producer and consumer are in bounds.
     * CopyRow's unaligned path writes scratch[1..ceil(width/4)+2] in its
     * 64-byte row-state object, so its limit is stricter than packed[72]. */
    volatile u8 packed[72];for(unsigned i=0;i<72;i++)packed[i]=0;
    unsigned row_bytes=((unsigned short)width+3u)/4u;
    unsigned unaligned=(unsigned)x&3u;
    unsigned consumed=row_bytes+(unaligned?2u:0u);
    if((unsigned)stride<=288u && consumed<=72u && (!unaligned||consumed<64u)){
        for(unsigned row=(unsigned short)y;(int)row<end;row=(unsigned short)(row+1)){
            unsigned at=0;
            for(unsigned col=0;col<(unsigned)stride;col+=4){
                unsigned value=0;
                for(unsigned k=0;k<4;k++)value=(value<<2)|(col+k<(unsigned)stride?(source[col+k]&3u):0u);
                packed[at++]=(u8)value;
            }
            native_gui_packed2_BlitRow(pixels,x,(short)row,width,packed,0);source+=stride;
        }
        return;
    }
    /* Stride is the distance between source rows, not the visible width.
     * Clipped legal images may have a large stride. Pack only their visible
     * pixels. Larger visible rows use bounded chunks so CopyRow also remains
     * inside its source and row-state scratch objects. Each hardware copy
     * completes before BlitRow returns and this object is reused. */
    if(width<=0)return;
    unsigned source_columns=(unsigned)stride;
    if(stride<0)source_columns=0u-source_columns;
    for(unsigned row=(unsigned short)y;(int)row<end;row=(unsigned short)(row+1)){
        for(int left=0;left<width;){
            unsigned chunk=(unsigned)(width-left);if(chunk>160u)chunk=160u;
            for(unsigned i=0;i<72;i++)packed[i]=0;
            unsigned at=0;
            for(unsigned col=0;col<chunk;col+=4){
                unsigned value=0;
                for(unsigned k=0;k<4;k++)value=(value<<2)|(col+k<chunk && (unsigned)left+col+k<source_columns?(source[(unsigned)left+col+k]&3u):0u);
                packed[at++]=(u8)value;
            }
            native_gui_packed2_BlitRow(pixels,(short)((unsigned)x+(unsigned)left),(short)row,(int)chunk,packed,0);
            left+=(int)chunk;
        }
        source+=stride;
    }
}
FN(native_gui_fb2_CopyBox)
void native_gui_fb2_CopyBox(volatile GC *gc,int x,int y,int width,int height,int nx,int ny)
{
    unsigned buffer=native_runtime_malloc((unsigned)width*(unsigned)height);if(!buffer)return;
    native_gui_packed2_GetBox(gc->pixels,x,y,width,height,(volatile u8*)buffer,width);
    if(native_gui_fb_shadow_enabled)native_gui_packed2_PutBox(native_gui_fb_shadow_pixels,nx,ny,width,height,(const volatile u8*)buffer,width);
    native_gui_packed2_PutBox(gc->pixels,nx,ny,width,height,(const volatile u8*)buffer,width);
    native_runtime_free(buffer);
}
FN(native_gui_fb2_Blit)
void native_gui_fb2_Blit(volatile GC *dst,int dx,int dy,int width,int height,volatile GC *src,int sx,int sy)
{
    unsigned buffer=native_runtime_malloc((unsigned)width*(unsigned)height);if(!buffer)return;
    native_gui_packed2_GetBox(src->pixels,sx,sy,width,height,(volatile u8*)buffer,width);
    if(native_gui_fb_shadow_enabled)native_gui_packed2_PutBox(native_gui_fb_shadow_pixels,dx,dy,width,height,(const volatile u8*)buffer,width);
    native_gui_packed2_PutBox(dst->pixels,dx,dy,width,height,(const volatile u8*)buffer,width);
    native_runtime_free(buffer);
}
