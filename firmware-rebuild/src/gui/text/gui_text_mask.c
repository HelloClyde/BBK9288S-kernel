/* SPDX-License-Identifier: Apache-2.0
 * Packed glyph preparation and the native ten-byte-row screen path. */
#include "native_gui_core_resources.h"
#include "native_gui_packed_rows.h"

static inline void write_pixel(volatile u8 *p,unsigned color,int size)
{
    p[0]=(u8)color;
    if(size>1)p[1]=(u8)(color>>8);
    if(size>2)p[2]=(u8)(color>>16);
    if(size>3)p[3]=(u8)(color>>24);
}

FN(native_gui_text_RasterMask)
int native_gui_text_RasterMask(int width,int height,const u8 *mask,int size,volatile u8 *dest,
        unsigned bg,unsigned fg,int opaque,int bold,int italic)
{
    int stride=(int)((u32)size*((u32)width+(u32)bold+(u32)italic));
    if(size<1 || size>4)return stride;
    for(int y=0;y<height;y++){
        int shift=italic ? (height-y)/2 : 0;
        int origin=(int)((u32)shift*(u32)size);
        if(opaque){
            /* At 24 bits the factory starts its background at a byte
             * offset of (remaining rows)/8, independent of the pen. */
            int first=size==3 && italic ? (height-y)/8 : origin;
            for(int i=first;i<stride;i=add32(i,size))write_pixel(dest+i,bg,size);
        }
        unsigned bits=0;
        for(int x=0;x<width;x++){
            if(!(x&7))bits=*mask++;
            if(bits&0x80){
                volatile u8 *pixel=dest+origin+(u32)x*(u32)size;
                write_pixel(pixel,fg,size);
                if(bold)write_pixel(pixel+size,fg,size);
            }
            bits<<=1;
        }
        if(y<height-1)dest+=stride;
    }
    return stride;
}

/* The eight data bytes have a carry lane on each end. Shift in place
 * starting at the end opposite the spill to avoid overwriting input. */
FN(native_gui_text_ShiftMask)
void native_gui_text_ShiftMask(volatile u8 *row,unsigned offset,unsigned left)
{
    unsigned shift=offset&31u,other=(8u-offset)&31u;
    unsigned carry=0;
    if((u8)left){
        row[9]=0;
        for(int i=8;i>0;i--){
            unsigned bits=row[i];
            row[i]=(u8)((bits<<shift)|carry);
            carry=bits>>other;
        }
        row[0]=(u8)carry;
    }else{
        row[0]=0;
        for(int i=1;i<=8;i++){
            unsigned bits=row[i];
            row[i]=(u8)((bits>>shift)|carry);
            carry=bits<<other;
        }
        row[9]=(u8)carry;
    }
}

static inline void merge_edge(volatile u8 *pixel,const volatile u8 *src,unsigned keep)
{
    unsigned saved=*pixel&keep;
    *pixel=(u8)saved;
    *pixel=(u8)(saved|(*src&~keep));
}

static void paint_rows(volatile u8 *output,int pitch,const volatile u8 *src,
                       int height,int columns,unsigned first,unsigned last)
{
    if(columns==1)first|=last;
    for(int i=0;i<height;i++){
        merge_edge(output,src,first);
        if(columns!=1){
            int j=1;
            for(;j<columns-1;j++)output[j]=src[j];
            merge_edge(output+j,src+j,last);
        }
        if(i<height-1){
            output+=pitch;
            src+=10;
        }
    }
}

FN(native_gui_text_PutMask)
int native_gui_text_PutMask(volatile GC *gc,int x,int y,int width,int height,volatile u8 *buffer)
{
    int pitch=gc->pitch;
    if(width<=0 || height<=0)return -1;
    int dx=0,dy=0;
    if(gc->clipping){
        if(sub32(add32(x,width),1)<gc->min_x || x>gc->max_x ||
           sub32(add32(y,height),1)<gc->min_y || y>gc->max_y)return -1;
        if(y<gc->min_y){
            dy=sub32(gc->min_y,y);
            height=sub32(height,dy);
            y=gc->min_y;
        }
        if(x<gc->min_x){
            dx=sub32(gc->min_x,x);
            width=sub32(width,dx);
            x=gc->min_x;
        }
        if(sub32(add32(y,height),1)>gc->max_y)height=add32(sub32(gc->max_y,y),1);
        if(sub32(add32(x,width),1)>gc->max_x)width=add32(sub32(gc->max_x,x),1);
    }else{
        if(add32(x,width)<=0 || x>=gc->width || add32(y,height)<=0 || y>=gc->height)return -1;
        if(y<0){dy=sub32(0,y);height=add32(height,y);y=0;}
        if(x<0){dx=sub32(0,x);width=add32(width,x);x=0;}
        if(sub32(add32(y,height),1)>=gc->height)height=sub32(gc->height,y);
        if(sub32(add32(x,width),1)>=gc->width)width=sub32(gc->width,x);
    }
    int left=dx>x;
    unsigned shift=((left?(unsigned)dx-(unsigned)x:(unsigned)x-(unsigned)dx)&3u)*2u;
    volatile u8 *first=buffer+(u32)dy*10u;
    if(shift){
        for(int i=0;i<height;i++)native_gui_text_ShiftMask(first+10u*(u32)i,shift,left);
    }
    int columns=(u8)(sub32(add32(x%4,width),1)/4+1);
    unsigned keep_first=*(const volatile u8 *)(GUI_DRAW_DATA(keep_first)+(u32)(x%4));
    unsigned keep_last=*(const volatile u8 *)((GUI_DRAW_DATA(keep_last) + sizeof(((struct GuiBank_drawing *)0)->keep_last))-(u32)(add32(x,width)%4));
    const volatile u8 *src=first+dx/4+(left?0:1);
    int offset=(int)((u32)y*(u32)pitch+(u32)(x/4));
    if(native_gui_fb_shadow_enabled)
        paint_rows(native_gui_fb_shadow_pixels+offset,pitch,src,height,columns,keep_first,keep_last);
    paint_rows(gc->pixels+offset,pitch,src,height,columns,keep_first,keep_last);
    return 0;
}
