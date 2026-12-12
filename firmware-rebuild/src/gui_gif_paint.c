/* SPDX-License-Identifier: Apache-2.0 - one memory GIF frame per timer tick. */
#include "native_gui_gif.h"
#undef FN
#include "dc_abi.h"
#include "native_runtime.h"
typedef struct {
    u32 physical;int bytes,bits,width,height,colors;u32 grayscale;
    u32 unused28;
    int (*bits_fn)(SDKGC*);
    u32 unused36[2];
    int (*colors_fn)(SDKGC*);
    u32 unused48[15];
    int (*get_palette)(SDKGC*,int,int,GCColor*);
} GifOutput;
_Static_assert(offsetof(GifOutput,bits_fn)==32 && offsetof(GifOutput,colors_fn)==44 && offsetof(GifOutput,get_palette)==108,"actual GIF GAL fields");
static inline volatile GifOutput *output(void){return (volatile GifOutput*)native_gui_gal_output;}
static int word16(const u8 *p){return p[0]|((unsigned)p[1]<<8);}
FN(native_gui_gif_PaintNextFrame)
int native_gui_gif_PaintNextFrame(int hdc,int x,int y,int width,int height,NativeGifState *state)
{
    volatile DC *dc=screen_if_zero((volatile DC*)(u32)hdc);
    /* GetPalette writes four bytes at each RGB3 position. The extra byte is
     * explicitly owned; the original final write reaches the later header
     * scratch, which is overwritten before it is consumed. */
    u8 palette_bytes[769];T_GUI_Rgb *palette=(T_GUI_Rgb*)palette_bytes;
    u8 planes[768],header[16];int gray=0;
    /* Native flow/size and unused expanded fields are uninitialized locals.
     * Define them here; this is an explicit input-domain difference to audit,
     * never a mask on decoded output, pixels, heap or state. */
    T_GUI_MyBitmap bitmap;T_GUI_Bitmap expanded;
    native_runtime_zero_bytes((u32)&bitmap,sizeof bitmap);
    native_runtime_zero_bytes((u32)&expanded,sizeof expanded);
    bitmap.frames=1;bitmap.transparent=-1;bitmap.rgb_order=1;
    if(output()->bits_fn((SDKGC*)dc->gc)<=8){
        for(int i=0;i<output()->colors_fn((SDKGC*)dc->gc);++i)output()->get_palette((SDKGC*)dc->gc,i,1,(GCColor*)(palette_bytes+3*i));
    }
    bitmap.flags=output()->grayscale?1:0;
    const u8 *cursor=state->cursor;
    if(state->needs_header){
        native_runtime_memcpy((u32)header,(u32)cursor,6);cursor+=6;
        if(native_runtime_strncmp((u32)header,(u32)"GIF",3))return -1;
        u8 version[4];native_runtime_strncpy((u32)version,(u32)header+3,3);version[3]=0;
        if(native_runtime_strcmp((u32)version,(u32)"87a") && native_runtime_strcmp((u32)version,(u32)"89a"))return -5;
        state->transparent=-1;state->delay=-1;state->user_input=-1;state->disposal=0;
        native_runtime_memcpy((u32)header,(u32)cursor,7);cursor+=7;
        state->width=word16(header);state->height=word16(header+2);
        unsigned packed=header[4];state->global_colors=2<< (packed&7);
        /* The native color-resolution field shifts by three, not four. */
        state->color_resolution=((packed&0x70)>>3)+1;state->background=header[5];state->aspect=header[6];
        if(packed&0x80){
            if(native_gui_gif_ReadPalette(&cursor,state->global_colors,state->palette_planes,&state->gray))return -7;
        }
    }
    for(int remaining=500;remaining;--remaining){
        u8 marker;native_runtime_memcpy((u32)&marker,(u32)cursor,1);++cursor;
        if(marker==0x3b)return 0;
        if(marker==0x21){
            u8 label;native_runtime_memcpy((u32)&label,(u32)cursor,1);++cursor;
            native_gui_gif_ReadExtension(&cursor,label,state);continue;
        }
        if(marker!=0x2c)continue;
        native_runtime_memcpy((u32)header,(u32)cursor,9);cursor+=9;
        int colors;const u8 *selected;int selected_gray;
        if(header[8]&0x80){
            colors=1<<((header[8]&7)+1);
            if(native_gui_gif_ReadPalette(&cursor,colors,planes,&gray))return -7;
            selected=planes;selected_gray=gray;
        }else{colors=state->global_colors;selected=state->palette_planes;selected_gray=state->gray;}
        native_gui_gif_ReadImage(&cursor,&bitmap,palette,word16(header+4),word16(header+6),colors,selected,selected_gray,(header[8]>>6)&1,0);
        if(state->transparent>0)bitmap.transparent=state->transparent;
        int result=native_gui_ExpandMyBitmap(hdc,&bitmap,palette,&expanded);
        if(result){native_runtime_free((u32)bitmap.bits);native_runtime_free((u32)expanded.vpBits);return result;}
        native_runtime_free((u32)bitmap.bits);
        /* The original overwrites the mapped transparent key before drawing. */
        expanded.uwTransparent=0xffffffffu;
        native_gui_FillBoxWithBitmap(hdc,x,y,width,height,&expanded);
        native_runtime_free((u32)expanded.vpBits);state->cursor=cursor;return 1;
    }
    return 0;
}
