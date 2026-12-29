/* SPDX-License-Identifier: Apache-2.0 - original public image placement. */
#include "native_gui_encoded_image.h"
#include "paint_abi.h"
#include "native_gui_image_area.h"
static int image_map(volatile DC *dc,int value,unsigned axis)
{
    if(dc==&native_gui_screen_dc)return value;
    if(!I32(dc,BBK_DC_AT(map_mode)))return add32(value,I32(dc,BBK_DC_AT(bounds.left)+axis));
    unsigned product=(unsigned)sub32(value,I32(dc,BBK_DC_AT(logical_x)+axis))*(unsigned)I32(dc,BBK_DC_AT(viewport_width)+axis);
    int q=(int)native_runtime_map_divide(product,(unsigned)I32(dc,BBK_DC_AT(logical_width)+axis));
    return add32(add32(q,I32(dc,BBK_DC_AT(bounds.left)+axis)),I32(dc,BBK_DC_AT(viewport_x)+axis));
}
FN(native_gui_PutImageArea)
void native_gui_PutImageArea(int handle,int x,int y,int width,int height,unsigned char *image)
{
    volatile DC *dc=handle?(volatile DC*)(unsigned)handle:&native_gui_screen_dc;
    if(handle&&D32(dc,BBK_DC_PREFIX(flags))==0x82&&!native_gui_internal_RefreshDCClip(dc,0))return;
    if(!image)return;
    unsigned image_width=*(volatile unsigned short*)(image+GUI_BMP_OFFSET(width));
    if(width!=(int)image_width||height!=(int)*(volatile unsigned short*)(image+GUI_BMP_OFFSET(height))){
        width=*(volatile unsigned short*)(image+GUI_BMP_OFFSET(width));height=*(volatile unsigned short*)(image+GUI_BMP_OFFSET(height));
    }
    int ex=add32(x,width),ey=add32(y,height);
    x=image_map(dc,x,0);y=image_map(dc,y,4);ex=image_map(dc,ex,0);ey=image_map(dc,ey,4);
    Rect area={x,y,sub32(ex,1),sub32(ey,1)};native_gui_NormalizeRect(&area);
    width=add32(sub32(area.right,area.left),1);height=add32(sub32(area.bottom,area.top),1);
    if(!native_gui_IntersectRect(&area,&area,&dc->effective.bound))return;
    for(volatile ClipNode *node=dc->effective.head;node;node=node->next){
        if(native_gui_DoesIntersect(&area,&node->rect)){
            native_gui_gal_output->set_clipping((volatile struct raster_gc*)dc->gc,node->rect.left,node->rect.top,sub32(node->rect.right,1),sub32(node->rect.bottom,1));
            ((volatile NativeGuiOutput*)native_gui_gal_output)->put_image_area((struct T_GAL_GraphicContext*)dc->gc,x,y,width,height,image);
        }
    }
}

/* The original entry passes mapped origin, normalized size and unchanged
 * source deltas to GAL.  The GAL and GC layers perform the actual clipping. */
FN(native_gui_PutSubImageArea)
void native_gui_PutSubImageArea(int handle,int x,int y,int width,int height,
                              unsigned char *image,int delta_x,int delta_y)
{
    volatile DC *dc=handle?(volatile DC*)(unsigned)handle:&native_gui_screen_dc;
    if(handle&&D32(dc,BBK_DC_PREFIX(flags))==0x82&&!native_gui_internal_RefreshDCClip(dc,0))return;
    int ex=add32(x,width),ey=add32(y,height);
    x=image_map(dc,x,0);y=image_map(dc,y,4);
    ex=image_map(dc,ex,0);ey=image_map(dc,ey,4);
    Rect area={x,y,sub32(ex,1),sub32(ey,1)};
    native_gui_NormalizeRect(&area);
    width=add32(sub32(area.right,area.left),1);
    height=add32(sub32(area.bottom,area.top),1);
    if(!native_gui_IntersectRect(&area,&area,&dc->effective.bound))return;
    for(volatile ClipNode *node=dc->effective.head;node;node=node->next){
        if(native_gui_DoesIntersect(&area,&node->rect)){
            native_gui_gal_output->set_clipping((volatile struct raster_gc*)dc->gc,
                node->rect.left,node->rect.top,sub32(node->rect.right,1),sub32(node->rect.bottom,1));
            ((volatile NativeGuiOutput*)native_gui_gal_output)->put_subimage_area(
                (struct T_GAL_GraphicContext*)dc->gc,x,y,width,height,image,delta_x,delta_y);
        }
    }
}
