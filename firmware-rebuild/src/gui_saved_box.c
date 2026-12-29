/* SPDX-License-Identifier: Apache-2.0
 * Saved bitmap transfer: preserve original mapped origin and source stride.
 */
#include "paint_abi.h"
static int box_map(volatile DC *dc,int coordinate,unsigned axis)
{
    if(dc==&native_gui_screen_dc)return coordinate;
    if(!I32(dc,BBK_DC_AT(map_mode)))return add32(coordinate,I32(dc,BBK_DC_AT(bounds.left)+axis));
    unsigned product=(unsigned)sub32(coordinate,I32(dc,BBK_DC_AT(logical_x)+axis))*(unsigned)I32(dc,BBK_DC_AT(viewport_width)+axis);
    int quotient=(int)native_runtime_map_divide(product,(unsigned)I32(dc,BBK_DC_AT(logical_width)+axis));
    return add32(add32(quotient,I32(dc,BBK_DC_AT(bounds.left)+axis)),I32(dc,BBK_DC_AT(viewport_x)+axis));
}
FN(native_gui_PutSavedBoxOnDC)
void native_gui_PutSavedBoxOnDC(volatile DC *handle,int x,int y,int width,int height,u32 pixels)
{
    volatile DC *dc=screen_if_zero(handle);
    if(handle&&D32(dc,BBK_DC_PREFIX(flags))==0x82u&&!native_gui_internal_RefreshDCClip(dc,0))return;
    int ex=add32(x,width),ey=add32(y,height);
    x=box_map(dc,x,0);y=box_map(dc,y,4);ex=box_map(dc,ex,0);ey=box_map(dc,ey,4);
    Rect area={x,y,sub32(ex,1),sub32(ey,1)};native_gui_NormalizeRect(&area);
    width=add32(sub32(area.right,area.left),1);height=add32(sub32(area.bottom,area.top),1);
    if(!native_gui_IntersectRect(&area,&area,&dc->effective.bound))return;
    for(volatile ClipNode *node=dc->effective.head;node;node=node->next){
        if(native_gui_DoesIntersect(&area,&node->rect)){
            native_gui_gal_output->set_clipping((volatile struct raster_gc*)dc->gc,node->rect.left,node->rect.top,sub32(node->rect.right,1),sub32(node->rect.bottom,1));
            native_gui_gal_output->put_box((volatile struct raster_gc*)dc->gc,x,y,width,height,(void*)pixels);
        }
    }
}

FN(native_gui_ClipRectIntersect)
void native_gui_ClipRectIntersect(volatile DC *handle,const volatile Rect *rectangle)
{
    volatile DC *dc=screen_if_zero(handle);
    Rect mapped={rectangle->left,rectangle->top,rectangle->right,rectangle->bottom};
    native_gui_NormalizeRect(&mapped);
    if(native_gui_IsRectEmpty(&mapped))return;
    native_gui_IntersectClipRect(&dc->logical,&mapped);
    mapped.left=box_map(dc,mapped.left,0);mapped.top=box_map(dc,mapped.top,4);
    mapped.right=box_map(dc,mapped.right,0);mapped.bottom=box_map(dc,mapped.bottom,4);
    native_gui_NormalizeRect(&mapped);
    native_gui_IntersectClipRect(&dc->effective,&mapped);
}
