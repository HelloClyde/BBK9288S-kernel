/* SPDX-License-Identifier: Apache-2.0
 * Public bitmap color replacement and DC-to-DC scaled transfer.
 */
#include "native_rom_tail_views.h"
#include "paint_abi.h"
#include "native_gui_bitmap_expand.h"
#include "native_runtime.h"
#include "native_runtime_console.h"

FN(native_gui_ReplaceBitmapColor)
void native_gui_ReplaceBitmapColor(int hdc,T_GUI_Bitmap *bitmap,int old_color,int new_color)
{
    volatile DC *dc=screen_if_zero((volatile DC*)(u32)hdc);
    int bytes=native_gui_gal_output->bytes_fn((volatile struct raster_gc*)dc->gc);
    volatile T_GUI_Bitmap *bm=bitmap;
    int length=(int)((u32)bm->wWidth*(u32)bm->wHeight*(u32)bytes);
    u32 data=(u32)bm->vpBits;
    if(!native_gui_bitmap_PixelStorageCompatible((void*)data,bytes)){
        native_runtime_printf((const char*)BBK_ROM_DRAW(public_draw.format),(const char*)BBK_ROM_DRAW(public_draw.invalid_destination));
        native_runtime_printf((const char*)BBK_ROM_DRAW(public_draw.format),(const char*)BBK_ROM_DRAW(public_draw.replace_color));
        return;
    }
    /* Factory iterates contiguous storage and ignores wWidthBytes. Its
     * byte loads are signed. Only the first comparison in the 24-bit path
     * and the entire comparison in the 32-bit path narrow the key to u8. */
    for(int i=0;i<length;i=add32(i,bytes)){
        u32 address=data+(u32)i;
        volatile signed char *p=(volatile signed char*)address;
        switch(bytes){
        case 1:
            if(*p==old_color)*p=(signed char)new_color;
            break;
        case 2:
            if(*(volatile unsigned short*)address==old_color)
                *(volatile unsigned short*)address=(unsigned short)new_color;
            break;
        case 3:
            if(p[0]==(u8)old_color && p[1]==(old_color>>8) && p[2]==(old_color>>16)){
                p[0]=(signed char)new_color;
                p[1]=(signed char)(new_color>>8);
                p[2]=(signed char)(new_color>>16);
            }
            break;
        case 4:
            if(*(volatile int*)address==(u8)old_color)*(volatile int*)address=new_color;
            break;
        default:return;
        }
    }
}

static int stretch_map(volatile DC *dc,int value,unsigned axis)
{
    if(dc==&native_gui_screen_dc)return value;
    if(!I32(dc,BBK_DC_AT(map_mode)))return add32(value,I32(dc,BBK_DC_AT(bounds.left)+axis));
    u32 product=(u32)sub32(value,I32(dc,BBK_DC_AT(logical_x)+axis))*(u32)I32(dc,BBK_DC_AT(viewport_width)+axis);
    int q=(int)native_runtime_map_divide(product,(u32)I32(dc,BBK_DC_AT(logical_width)+axis));
    return add32(add32(q,I32(dc,BBK_DC_AT(bounds.left)+axis)),I32(dc,BBK_DC_AT(viewport_x)+axis));
}

FN(native_gui_StretchBlt)
void native_gui_StretchBlt(int hsdc,int sx,int sy,int sw,int sh,
                           int hddc,int dx,int dy,int dw,int dh,unsigned rop)
{
    (void)rop;
    volatile DC *src=screen_if_zero((volatile DC*)(u32)hsdc);
    volatile DC *dst=screen_if_zero((volatile DC*)(u32)hddc);
    if(hddc && dst->flags==0x82 && !native_gui_internal_RefreshDCClip(dst,0))return;

    int ex=add32(sx,sw),ey=add32(sy,sh);
    sx=stretch_map(src,sx,0);
    sy=stretch_map(src,sy,4);
    ex=stretch_map(src,ex,0);
    ey=stretch_map(src,ey,4);
    sw=ex>sx ? sub32(ex,sx) : sub32(sx,ex);
    sh=ey>sy ? sub32(ey,sy) : sub32(sy,ey);

    ex=add32(dx,dw);
    ey=add32(dy,dh);
    dx=stretch_map(dst,dx,0);
    dy=stretch_map(dst,dy,4);
    ex=stretch_map(dst,ex,0);
    ey=stretch_map(dst,ey,4);
    /* Only the intersection test uses normalized destination bounds. */
    Rect bound={dx,dy,ex,ey};
    native_gui_NormalizeRect(&bound);
    dw=sub32(ex,dx);
    dh=sub32(ey,dy);

    /* Both allocations use the source GC, including the second query. */
    int bytes=native_gui_gal_output->bytes_fn((volatile struct raster_gc*)src->gc);
    void *input=(void*)native_runtime_malloc((u32)sw*(u32)sh*(u32)bytes);
    if(!input)return;
    bytes=native_gui_gal_output->bytes_fn((volatile struct raster_gc*)src->gc);
    void *output=(void*)native_runtime_malloc((u32)dw*(u32)dh*(u32)bytes);
    if(output){
        native_gui_gal_output->get_box((struct T_GAL_GraphicContext*)src->gc,sx,sy,sw,sh,input);
        native_gui_gal_output->scale_box((volatile struct raster_gc*)src->gc,sw,sh,input,dw,dh,output);
        for(volatile ClipNode *node=dst->effective.head;node;node=node->next){
            if(!native_gui_DoesIntersect(&bound,&node->rect))continue;
            native_gui_gal_output->set_clipping((volatile struct raster_gc*)dst->gc,
                node->rect.left,node->rect.top,sub32(node->rect.right,1),sub32(node->rect.bottom,1));
            native_gui_gal_output->put_box((volatile struct raster_gc*)dst->gc,dx,dy,dw,dh,output);
        }
    }
    native_runtime_free((u32)input);
    if(output)native_runtime_free((u32)output);
}

