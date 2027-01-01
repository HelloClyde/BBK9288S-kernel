/* Actual logical/effective DC selection; backend rendering remains separate. */
#include "paint_abi.h"
static __attribute__((noinline)) int map_value(volatile DC *dc,int value,unsigned origin,unsigned scale,unsigned divisor,unsigned viewport,unsigned offset)
{
    unsigned product=(unsigned)sub32(value,I32(dc,origin))*D32(dc,scale);
    unsigned q=native_runtime_map_divide(product,D32(dc,divisor));return add32(add32((int)q,I32(dc,offset)),I32(dc,viewport));
}
static __attribute__((noinline)) void device_rect(volatile DC *dc,volatile Rect *r)
{
    if(dc==&native_gui_screen_dc)return;
    if(!D32(dc,BBK_DC_AT(map_mode))){r->left=add32(r->left,I32(dc,BBK_DC_AT(bounds.left)));r->top=add32(r->top,I32(dc,BBK_DC_AT(bounds.top)));}
    else{r->left=map_value(dc,r->left,BBK_DC_AT(logical_x),BBK_DC_AT(viewport_width),BBK_DC_AT(logical_width),BBK_DC_AT(viewport_x),BBK_DC_AT(bounds.left));r->top=map_value(dc,r->top,BBK_DC_AT(logical_y),BBK_DC_AT(viewport_height),BBK_DC_AT(logical_height),BBK_DC_AT(viewport_y),BBK_DC_AT(bounds.top));}
    if(!D32(dc,BBK_DC_AT(map_mode))){r->right=add32(r->right,I32(dc,BBK_DC_AT(bounds.left)));r->bottom=add32(r->bottom,I32(dc,BBK_DC_AT(bounds.top)));}
    else{r->right=map_value(dc,r->right,BBK_DC_AT(logical_x),BBK_DC_AT(viewport_width),BBK_DC_AT(logical_width),BBK_DC_AT(viewport_x),BBK_DC_AT(bounds.left));r->bottom=map_value(dc,r->bottom,BBK_DC_AT(logical_y),BBK_DC_AT(viewport_height),BBK_DC_AT(logical_height),BBK_DC_AT(viewport_y),BBK_DC_AT(bounds.top));}
}
FN(native_gui_SelectClipRect)
void native_gui_SelectClipRect(volatile DC *handle,const volatile Rect *input)
{
    volatile DC *dc=screen_if_zero(handle);Rect rect;
    if(input){
        bytes_copy(&rect,input,16);native_gui_NormalizeRect(&rect);if(native_gui_IsRectEmpty(&rect))return;
        native_gui_SetClipRgn(&dc->logical,&rect);device_rect(dc,&rect);native_gui_NormalizeRect(&rect);
        if(!native_gui_IntersectRect(&rect,&rect,R64(dc)))return;
    }else{native_gui_EmptyClipRgn(&dc->logical);bytes_copy(&rect,R64(dc),16);}
    if(handle && handle->flags==0x82)native_gui_internal_RefreshDCClip(dc,1);
    else native_gui_SetClipRgn(&dc->effective,&rect);
}
FN(native_gui_SelectClipRegion)
void native_gui_SelectClipRegion(volatile DC *handle,const volatile ClipRgn *region)
{
    volatile DC *dc=screen_if_zero(handle);volatile ClipNode *node=region->head;if(!node)return;
    native_gui_SetClipRgn(&dc->logical,&node->rect);
    while((node=node->next)){
        native_gui_SubtractClipRect(&dc->logical,&node->rect);native_gui_AddClipRect(&dc->logical,&node->rect);
    }
    if(handle && handle->flags==0x82)native_gui_internal_RefreshDCClip(dc,1);
}

/* The stock reset clears 0x424 bytes. InitCachedRegions creates five
 * pairs of logical/effective clip lists. Do not infer an extra DC from
 * the original <= 5 acquisition loop. If all five contexts are busy,
 * the factory scans into the next allocation, the clip-node heap.
 * This is a known invalid path, not additional cache capacity. */
__attribute__((used,aligned(4),section(".bss.native_gui_cached_dc")))
volatile DC native_gui_cached_dc[5];
_Static_assert(sizeof(native_gui_cached_dc)==0x424,"five private contexts");
_Static_assert(BBK_DC_SCREEN_ADDR+sizeof(DC)+sizeof(native_gui_cached_dc)==0x2292f00,
               "screen, cache and clip allocator boundary");
