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
    if(!D32(dc,112)){r->left=add32(r->left,I32(dc,64));r->top=add32(r->top,I32(dc,68));}
    else{r->left=map_value(dc,r->left,132,124,140,116,64);r->top=map_value(dc,r->top,136,128,144,120,68);}
    if(!D32(dc,112)){r->right=add32(r->right,I32(dc,64));r->bottom=add32(r->bottom,I32(dc,68));}
    else{r->right=map_value(dc,r->right,132,124,140,116,64);r->bottom=map_value(dc,r->bottom,136,128,144,120,68);}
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
