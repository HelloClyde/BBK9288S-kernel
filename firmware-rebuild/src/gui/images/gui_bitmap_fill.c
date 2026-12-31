/* SPDX-License-Identifier: Apache-2.0
 * Expanded bitmap placement: DC mapping, optional nearest scaling, clipping,
 * transparent-key dispatch and owned temporary-buffer release.
 */
#include "paint_abi.h"
#include "native_gui_bitmap.h"
#include "native_runtime.h"
static int bitmap_map(volatile DC *dc,int n,unsigned axis)
{
    if(dc==&native_gui_screen_dc)return n;
    if(!I32(dc,BBK_DC_AT(map_mode)))return add32(n,I32(dc,BBK_DC_AT(bounds.left)+axis));
    u32 product=(u32)sub32(n,I32(dc,BBK_DC_AT(logical_x)+axis))*(u32)I32(dc,BBK_DC_AT(viewport_width)+axis);
    int q=(int)native_runtime_map_divide(product,(u32)I32(dc,BBK_DC_AT(logical_width)+axis));
    return add32(add32(q,I32(dc,BBK_DC_AT(bounds.left)+axis)),I32(dc,BBK_DC_AT(viewport_x)+axis));
}
FN(native_gui_FillBoxWithBitmap)
void native_gui_FillBoxWithBitmap(int handle,int x,int y,int width,int height,T_GUI_Bitmap *bitmap)
{
    volatile T_GUI_Bitmap *bm=bitmap;int sw=bm->wWidth,sh=bm->wHeight;
    if(width<=0||height<=0){width=sw;height=sh;}
    volatile DC *dc=handle?(volatile DC*)(u32)handle:&native_gui_screen_dc;
    if(handle&&D32(dc,BBK_DC_PREFIX(flags))==0x82u&&!native_gui_internal_RefreshDCClip(dc,0))return;
    int ex=add32(x,width),ey=add32(y,height);
    x=bitmap_map(dc,x,0);y=bitmap_map(dc,y,4);ex=bitmap_map(dc,ex,0);ey=bitmap_map(dc,ey,4);
    Rect area={x,y,sub32(ex,1),sub32(ey,1)};native_gui_NormalizeRect(&area);
    width=add32(sub32(area.right,area.left),1);height=add32(sub32(area.bottom,area.top),1);
    if(!native_gui_IntersectRect(&area,&area,&dc->effective.bound))return;
    void *bits;
    if(width==sw&&height==sh)bits=bm->vpBits;
    else{
        int bytes=native_gui_gal_output->bytes_fn((volatile GC*)dc->gc);
        bits=(void*)native_runtime_malloc((u32)width*(u32)height*(u32)bytes);if(!bits)return;
        native_gui_gal_output->scale_box((volatile GC*)dc->gc,sw,sh,bm->vpBits,width,height,bits);
    }
    for(volatile ClipNode *node=dc->effective.head;node;node=node->next){
        if(native_gui_DoesIntersect(&area,&node->rect)){
            native_gui_gal_output->set_clipping((volatile GC*)dc->gc,node->rect.left,node->rect.top,sub32(node->rect.right,1),sub32(node->rect.bottom,1));
            if(bm->uwTransparent==0xffffffffu)native_gui_gal_output->put_box((volatile GC*)dc->gc,x,y,width,height,bits);
            else native_gui_gal_output->put_box_mask((volatile GC*)dc->gc,x,y,width,height,bits,bm->uwTransparent);
        }
    }
    if(width!=sw||height!=sh)native_runtime_free((u32)bits);
}
