/* SPDX-License-Identifier: Apache-2.0 - native scaled/cropped bitmap placement. */
#include "paint_abi.h"
#include "native_gui_bitmap.h"
#include "native_runtime.h"
static int part_map(volatile DC *dc,int value,unsigned axis)
{
    if(dc==&native_gui_screen_dc)return value;
    if(!I32(dc,BBK_DC_AT(map_mode)))return add32(value,I32(dc,BBK_DC_AT(bounds.left)+axis));
    unsigned product=(unsigned)sub32(value,I32(dc,BBK_DC_AT(logical_x)+axis))*(unsigned)I32(dc,BBK_DC_AT(viewport_width)+axis);
    return add32(add32((int)native_runtime_map_divide(product,(unsigned)I32(dc,BBK_DC_AT(logical_width)+axis)),I32(dc,BBK_DC_AT(bounds.left)+axis)),I32(dc,BBK_DC_AT(viewport_x)+axis));
}
FN(native_gui_bitmap_CopyPart)
void native_gui_bitmap_CopyPart(unsigned bytes,int width,int height,void *destination,int source_width,int source_height,const void *source,int x,int y)
{
    (void)source_height;
    unsigned stride=(unsigned)source_width*bytes,row_bytes=(unsigned)width*bytes;
    unsigned offset=((unsigned)source_width*(unsigned)y+(unsigned)x)*bytes;
    unsigned cursor=(unsigned)destination;
    for(int row=0;row<height;++row){
        native_runtime_memcpy(cursor,(unsigned)source+offset,row_bytes);cursor+=row_bytes;offset+=stride;
    }
}
FN(native_gui_FillBoxWithBitmapPart)
void native_gui_FillBoxWithBitmapPart(int handle,int x,int y,int width,int height,int bitmap_width,int bitmap_height,T_GUI_Bitmap *bitmap,int source_x,int source_y)
{
    volatile T_GUI_Bitmap *bm=bitmap;int original_width=bm->wWidth,original_height=bm->wHeight;
    volatile DC *dc=handle?(volatile DC*)(unsigned)handle:&native_gui_screen_dc;
    unsigned bytes=(unsigned)native_gui_gal_output->bytes_fn((volatile GC*)dc->gc);
    if(handle&&dc->flags==0x82u&&!native_gui_internal_RefreshDCClip(dc,0))return;
    int end_x=add32(x,width),end_y=add32(y,height);
    x=part_map(dc,x,0);y=part_map(dc,y,4);end_x=part_map(dc,end_x,0);end_y=part_map(dc,end_y,4);
    Rect bound={x,y,sub32(end_x,1),sub32(end_y,1)};native_gui_NormalizeRect(&bound);
    width=add32(sub32(bound.right,bound.left),1);height=add32(sub32(bound.bottom,bound.top),1);
    if(!native_gui_IntersectRect(&bound,&bound,&dc->effective.bound))return;
    void *pixels=0,*cropped=0;
    if(bitmap_width<=0||bitmap_height<=0){pixels=bm->vpBits;bitmap_width=original_width;bitmap_height=original_height;}
    else if(bitmap_width==original_width&&bitmap_height==original_height)pixels=bm->vpBits;
    else{
        pixels=(void*)native_runtime_malloc((unsigned)bitmap_width*(unsigned)bitmap_height*bytes);
        if(!pixels)goto release;
        native_gui_gal_output->scale_box((volatile GC*)dc->gc,original_width,original_height,bm->vpBits,bitmap_width,bitmap_height,pixels);
    }
    cropped=(void*)native_runtime_malloc((unsigned)width*(unsigned)height*bytes);if(!cropped)goto release;
    native_gui_bitmap_CopyPart(bytes,width,height,cropped,bitmap_width,bitmap_height,pixels,source_x,source_y);
    for(volatile ClipNode *node=dc->effective.head;node;node=node->next){
        if(!native_gui_DoesIntersect(&bound,&node->rect))continue;
        native_gui_gal_output->set_clipping((volatile GC*)dc->gc,node->rect.left,node->rect.top,sub32(node->rect.right,1),sub32(node->rect.bottom,1));
        if(bm->uwTransparent==0xffffffffu)native_gui_gal_output->put_box((volatile GC*)dc->gc,x,y,width,height,cropped);
        else native_gui_gal_output->put_box_mask((volatile GC*)dc->gc,x,y,width,height,cropped,bm->uwTransparent);
    }
release:
    if(bitmap_width!=original_width||bitmap_height!=original_height)native_runtime_free((unsigned)pixels);
    native_runtime_free((unsigned)cropped);
}
