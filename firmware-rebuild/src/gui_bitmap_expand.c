/* SPDX-License-Identifier: Apache-2.0
 * Palette/true-color expansion preserves the original row-flow, byte order,
 * alignment rejection and the two-color argument order of the native entry.
 */
#include "native_rom_tail_views.h"
#include "native_gui_bitmap_expand.h"
#include "dc_abi.h"
#include "native_runtime_console.h"

static inline volatile GALPrefix *output(void){return native_gui_gal_output;}
static inline volatile struct raster_gc *context(int hdc)
{return (volatile struct raster_gc*)screen_if_zero((volatile DC*)(u32)hdc)->gc;}
static inline u32 color(int hdc,const void *rgb)
{return output()->map_color(context(hdc),(const volatile u8*)rgb);}
static inline int bytes_per_pixel(int hdc){return output()->bytes_fn(context(hdc));}
static inline void invalid_storage(u32 reason)
{
    native_runtime_printf((const char*)BBK_ROM_DRAW(public_draw.format),(const char*)BBK_ROM_DRAW(public_draw.invalid_destination));
    native_runtime_printf((const char*)BBK_ROM_DRAW(public_draw.format),(const char*)reason);
}
static inline void store_pixel(u8 **destination,int bytes,u32 value)
{
    for(int j=0;j<bytes;++j)(*destination)[j]=(u8)(value>>(8*j));
    *destination+=bytes;
}
static inline const u8 *source_row(const signed char *bits,int height,int flow,int pitch,int row)
{
    u32 index=flow==2?(u32)height-1u-(u32)row:(u32)row;
    return (const u8*)((u32)bits+index*(u32)pitch);
}
FN(native_gui_bitmap_PixelStorageCompatible)
int native_gui_bitmap_PixelStorageCompatible(const void *buffer,int bytes)
{
    switch(bytes){
    case 1:case 3:return 1;
    case 2:return ((u32)buffer&1u)==0;
    case 4:return ((u32)buffer&3u)==0;
    default:return 0;
    }
}
FN(native_gui_ExpandMonoBitmap)
void native_gui_ExpandMonoBitmap(int hdc,int width,int height,const signed char *bits,int flow,int pitch,signed char *bitmap,int background,int foreground)
{
    int bytes=bytes_per_pixel(hdc);
    if(!native_gui_bitmap_PixelStorageCompatible(bitmap,bytes)){invalid_storage(BBK_ROM_DRAW(public_draw.expand_mono));return;}
    u8 *out=(u8*)bitmap;
    for(int y=0;y<height;++y){
        const u8 *row=source_row(bits,height,flow,pitch,y);
        for(int x=0;x<width;++x){
            /* The factory uses argument eight for a set source bit. */
            u32 value=(row[(u32)x>>3]&(128u>>(x&7)))?(u32)background:(u32)foreground;
            store_pixel(&out,bytes,value);
        }
    }
}
static inline void expand_palette(int hdc,int width,int height,const signed char *bits,int flow,int pitch,signed char *bitmap,const T_GUI_Rgb *palette,int depth,u32 reason)
{
    int bytes=bytes_per_pixel(hdc);
    if(!native_gui_bitmap_PixelStorageCompatible(bitmap,bytes)){invalid_storage(reason);return;}
    if(!palette)palette=(const T_GUI_Rgb*)BBK_ROM_DRAW(public_draw.palette);
    u8 *out=(u8*)bitmap;
    for(int y=0;y<height;++y){
        const u8 *row=source_row(bits,height,flow,pitch,y);
        for(int x=0;x<width;++x){
            unsigned index;
            if(depth==2)index=(row[(u32)x>>2]>>(6-2*(x&3)))&3u;
            else if(depth==4)index=(row[(u32)x>>1]>>(4-4*(x&1)))&15u;
            else index=row[x];
            store_pixel(&out,bytes,color(hdc,palette+index));
        }
    }
}
FN(native_gui_Expand4CBitmap)
void native_gui_Expand4CBitmap(int hdc,int width,int height,const signed char *bits,int flow,int pitch,signed char *bitmap,const T_GUI_Rgb *palette)
{expand_palette(hdc,width,height,bits,flow,pitch,bitmap,palette,2,BBK_ROM_DRAW(public_draw.expand_16));}
FN(native_gui_Expand16CBitmap)
void native_gui_Expand16CBitmap(int hdc,int width,int height,const signed char *bits,int flow,int pitch,signed char *bitmap,const T_GUI_Rgb *palette)
{expand_palette(hdc,width,height,bits,flow,pitch,bitmap,palette,4,BBK_ROM_DRAW(public_draw.expand_16));}
FN(native_gui_Expand256CBitmap)
void native_gui_Expand256CBitmap(int hdc,int width,int height,const signed char *bits,int flow,int pitch,signed char *bitmap,const T_GUI_Rgb *palette)
{expand_palette(hdc,width,height,bits,flow,pitch,bitmap,palette,8,BBK_ROM_DRAW(public_draw.expand_256));}
FN(native_gui_CompileRGBBitmap)
void native_gui_CompileRGBBitmap(int hdc,int width,int height,const signed char *bits,int flow,int pitch,signed char *bitmap,int order)
{
    int bytes=bytes_per_pixel(hdc);
    if(!native_gui_bitmap_PixelStorageCompatible(bitmap,bytes)){invalid_storage(BBK_ROM_DRAW(public_draw.compile_rgb));return;}
    u8 *out=(u8*)bitmap;
    for(int y=0;y<height;++y){
        const u8 *row=source_row(bits,height,flow,pitch,y);
        for(int x=0;x<width;++x){
            unsigned at=(u32)x*3u;
            u8 rgb[3]={row[at+(order==1?2:0)],row[at+1],row[at+(order==1?0:2)]};
            store_pixel(&out,bytes,color(hdc,rgb));
        }
    }
}
