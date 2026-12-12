/* SPDX-License-Identifier: Apache-2.0 - original MyBitmap conversion policy. */
#include "native_gui_bitmap_expand.h"
#include "dc_abi.h"
#include "native_runtime.h"
typedef struct {
    u32 physical;int bytes,bits,width,height,colors;u32 grayscale;
    int (*bytes_fn)(volatile struct raster_gc*);
    u32 unused32[15];
    u32 (*map_color)(volatile struct raster_gc*,const volatile u8*);
} BitmapCompileOutput;
_Static_assert(offsetof(BitmapCompileOutput,map_color)==92,"actual bitmap palette mapping slot");
static inline volatile BitmapCompileOutput *output(void){return (volatile BitmapCompileOutput*)native_gui_gal_output;}
static inline volatile struct raster_gc *context(int hdc)
{return (volatile struct raster_gc*)screen_if_zero((volatile DC*)(u32)hdc)->gc;}
static inline u32 map(int hdc,const T_GUI_Rgb *rgb)
{return output()->map_color(context(hdc),(const volatile u8*)rgb);}
FN(native_gui_bitmap_Pitch)
int native_gui_bitmap_Pitch(int depth,int width,int *pitch,int align)
{
    int bytes=1,value;
    if(depth<=4){
        unsigned scale=depth==1?0u:depth<=2?1u:2u;
        int scaled=(int)((u32)width<<scale);
        value=(int)((u32)scaled+7u);
        /* JRGE after ADD tests N xor V. A positive signed overflow must not
         * take the negative rounding arm (native PSR=5, observed at674E).
         * Test the pre-add value so every 32-bit input has defined C math. */
        if(scaled < -7)value=(int)((u32)value+7u);
        value>>=3;
    }else if(depth<=8)value=width;
    else if(depth<=16){value=(int)((u32)width*2u);bytes=2;}
    else if(depth<=24){value=(int)((u32)width*3u);bytes=3;}
    else{value=(int)((u32)width*4u);bytes=4;}
    if(align)value=(int)(((u32)value+3u)&~3u);
    *pitch=value;return bytes;
}
FN(native_gui_ExpandMyBitmap)
int native_gui_ExpandMyBitmap(int hdc,const T_GUI_MyBitmap *source,const T_GUI_Rgb *palette,T_GUI_Bitmap *bitmap)
{
    int bytes=output()->bytes_fn(context(hdc));
    bitmap->vpBits=(void*)native_runtime_malloc((u32)source->w*(u32)source->h*(u32)bytes);
    if(!bitmap->vpBits)return -6;
    bitmap->wWidth=source->w;bitmap->wHeight=source->h;
    bitmap->uwTransparent=source->transparent<0?0xffffffffu:map(hdc,palette+source->transparent);
    switch(source->depth){
    case 1:{
        u32 background=map(hdc,palette+1),foreground=map(hdc,palette);
        native_gui_ExpandMonoBitmap(hdc,source->w,source->h,source->bits,source->flow,source->pitch,bitmap->vpBits,(int)background,(int)foreground);return 0;
    }
    case 2:native_gui_Expand4CBitmap(hdc,source->w,source->h,source->bits,source->flow,source->pitch,bitmap->vpBits,palette);return 0;
    case 4:native_gui_Expand16CBitmap(hdc,source->w,source->h,source->bits,source->flow,source->pitch,bitmap->vpBits,palette);return 0;
    case 8:native_gui_Expand256CBitmap(hdc,source->w,source->h,source->bits,source->flow,source->pitch,bitmap->vpBits,palette);return 0;
    case 24:native_gui_CompileRGBBitmap(hdc,source->w,source->h,source->bits,source->flow,source->pitch,bitmap->vpBits,source->rgb_order);return 0;
    default:/* The native unsupported-depth return leaves its allocation owned by the caller. */return -5;
    }
}
