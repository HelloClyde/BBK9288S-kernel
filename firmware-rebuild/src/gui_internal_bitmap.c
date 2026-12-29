/* SPDX-License-Identifier: Apache-2.0
 * Second ROM bitmap family (0201ED6A..0201F64E). Its data starts at
 * 02099D50, separate from the SDK expansion table at 02099C28. */
#include "native_rom_tail_views.h"
#include "paint_abi.h"
#include "native_gui_bitmap_expand.h"
#include "native_runtime_console.h"

int native_gui_bitmap_OutputAligned(const void *,int);

static inline unsigned mapped(volatile DC *dc,const u8 *rgb)
{
    volatile GALPrefix *ops=native_gui_gal_output;
    return ops->map_color((volatile struct raster_gc *)dc->gc,rgb);
}

static inline int depth(volatile DC *dc)
{
    return native_gui_gal_output->bytes_fn((volatile struct raster_gc *)dc->gc);
}

static int check_output(const void *address,int size,unsigned reason)
{
    if(native_gui_bitmap_OutputAligned(address,size))return 1;
    native_runtime_printf((const char *)BBK_ROM_DRAW(internal_draw.format),(const char *)BBK_ROM_DRAW(internal_draw.invalid_destination));
    native_runtime_printf((const char *)BBK_ROM_DRAW(internal_draw.format),(const char *)reason);
    return 0;
}

static inline void emit_pixel(volatile u8 *out,unsigned value,int size)
{
    out[0]=(u8)value;
    if(size>1)out[1]=(u8)(value>>8);
    if(size>2)out[2]=(u8)(value>>16);
    if(size>3)out[3]=(u8)(value>>24);
}

static inline const u8 *row_at(const signed char *input,int height,int flow,int pitch,int row)
{
    unsigned index=flow==2?(unsigned)height-1u-(unsigned)row:(unsigned)row;
    return (const u8 *)((unsigned)input+index*(unsigned)pitch);
}

FN(native_gui_internal_ExpandMonoBitmap)
void native_gui_internal_ExpandMonoBitmap(int hdc,int width,int height,const signed char *input,
                                         int flow,int pitch,signed char *bitmap,int set,int clear)
{
    int size=depth(screen_if_zero((volatile DC *)hdc));
    if(!check_output(bitmap,size,BBK_ROM_DRAW(internal_draw.expand_mono)))return;
    u8 *out=(u8 *)bitmap;
    for(int y=0;y<height;y++){
        const u8 *row=row_at(input,height,flow,pitch,y);
        unsigned bits=0;
        for(int x=0;x<width;x++){
            if(!(x&7))bits=*row++;
            emit_pixel(out,(bits&128)?set:clear,size);
            out+=size;
            bits<<=1;
        }
    }
}

static void expand_indexed(int hdc,int width,int height,const signed char *input,int flow,
                           int pitch,signed char *bitmap,const T_GUI_Rgb *palette,int bits)
{
    volatile DC *dc=screen_if_zero((volatile DC *)hdc);
    int size=depth(dc);
    if(!check_output(bitmap,size,bits==8?BBK_ROM_DRAW(internal_draw.expand_256):BBK_ROM_DRAW(internal_draw.expand_16)))return;
    unsigned base=palette?(unsigned)palette:BBK_ROM_DRAW(internal_draw.palette);
    u8 *out=(u8 *)bitmap;
    for(int y=0;y<height;y++){
        const u8 *row=row_at(input,height,flow,pitch,y);
        unsigned packed=0;
        for(int x=0;x<width;x++){
            unsigned index;
            if(bits==2){
                if(!(x&3))packed=*row++;
                index=(packed>>6)&3u;
                packed<<=2;
            }else if(bits==4){
                if(!(x&1))packed=*row++;
                index=(packed>>4)&15u;
                packed<<=4;
            }else index=*row++;
            unsigned value=mapped(dc,(const u8 *)(base+3u*index));
            emit_pixel(out,value,size);
            out+=size;
        }
    }
}

FN(native_gui_internal_Expand4CBitmap)
void native_gui_internal_Expand4CBitmap(int hdc,int width,int height,const signed char *input,
                                       int flow,int pitch,signed char *out,const T_GUI_Rgb *palette)
{
    expand_indexed(hdc,width,height,input,flow,pitch,out,palette,2);
}

FN(native_gui_internal_Expand16CBitmap)
void native_gui_internal_Expand16CBitmap(int hdc,int width,int height,const signed char *input,
                                        int flow,int pitch,signed char *out,const T_GUI_Rgb *palette)
{
    expand_indexed(hdc,width,height,input,flow,pitch,out,palette,4);
}

FN(native_gui_internal_Expand256CBitmap)
void native_gui_internal_Expand256CBitmap(int hdc,int width,int height,const signed char *input,
                                         int flow,int pitch,signed char *out,const T_GUI_Rgb *palette)
{
    expand_indexed(hdc,width,height,input,flow,pitch,out,palette,8);
}

FN(native_gui_internal_CompileRGBBitmap)
void native_gui_internal_CompileRGBBitmap(int hdc,int width,int height,const signed char *input,
                                          int flow,int pitch,signed char *bitmap,int order)
{
    volatile DC *dc=screen_if_zero((volatile DC *)hdc);
    int size=depth(dc);
    if(!check_output(bitmap,size,BBK_ROM_DRAW(internal_draw.compile_rgb)))return;
    u8 *out=(u8 *)bitmap;
    for(int y=0;y<height;y++){
        const u8 *row=row_at(input,height,flow,pitch,y);
        for(int x=0;x<width;x++){
            u8 rgb[3]={row[order==1?2:0],row[1],row[order==1?0:2]};
            emit_pixel(out,mapped(dc,rgb),size);
            row+=3;
            out+=size;
        }
    }
}

FN(native_gui_internal_ReplaceBitmapColor)
void native_gui_internal_ReplaceBitmapColor(int hdc,T_GUI_Bitmap *bitmap,int key,int value)
{
    int size=depth(screen_if_zero((volatile DC *)hdc));
    int length=(int)((unsigned)bitmap->wWidth*(unsigned)bitmap->wHeight*(unsigned)size);
    signed char *data=bitmap->vpBits;
    if(!check_output(data,size,BBK_ROM_DRAW(internal_draw.replace_color)))return;
    for(int i=0;i<length;i=add32(i,size)){
        volatile signed char *p=data+i;
        int matches;
        if(size==1)matches=p[0]==key;
        else if(size==2)matches=*(volatile unsigned short *)p==key;
        else if(size==3)matches=p[0]==(u8)key && p[1]==(key>>8) && p[2]==(key>>16);
        else matches=*(volatile int *)p==(u8)key;
        if(matches)emit_pixel((volatile u8 *)p,(unsigned)value,size);
    }
}

FN(native_gui_internal_DrawHVDotLine)
void native_gui_internal_DrawHVDotLine(int hdc,int x,int y,int length,unsigned horizontal)
{
    if(length<=0)return;
    volatile DC *dc=screen_if_zero((volatile DC *)hdc);
    int size=depth(dc);
    /* R4 is still the pixel count at 0201F3A8. Reserve a complete
     * two-pixel pair even for an odd number of multi-byte pixels. */
    unsigned total=((unsigned)length+((unsigned)length&1u))*(unsigned)size;
    u8 *buffer=(u8 *)native_runtime_malloc(total);
    if(!buffer || !check_output(buffer,size,BBK_ROM_DRAW(internal_draw.draw_dotted)))return;
    for(int i=0;i<(int)total;i=add32(i,size*2)){
        emit_pixel(buffer+i,D32(dc,BBK_DC_AT(pen_colour)),size);
        emit_pixel(buffer+i+size,D32(dc,BBK_DC_AT(brush_colour)),size);
    }
    native_gui_PutSavedBoxOnDC((volatile DC *)hdc,x,y,horizontal?length:1,horizontal?1:length,(unsigned)buffer);
    native_runtime_free((unsigned)buffer);
}
