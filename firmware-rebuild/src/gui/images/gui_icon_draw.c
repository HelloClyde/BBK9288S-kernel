/* SPDX-License-Identifier: Apache-2.0 - expanded SDK AND/XOR icon rendering. */
#include "paint_abi.h"
#include "native_gui_treeview.h"
#include "native_gui_stock_images.h"
static int icon_map(volatile DC *dc,int value,unsigned axis)
{
    if(dc==&native_gui_screen_dc)return value;
    if(!I32(dc,BBK_DC_AT(map_mode)))return add32(value,I32(dc,BBK_DC_AT(bounds.left)+axis));
    unsigned product=(unsigned)sub32(value,I32(dc,BBK_DC_AT(logical_x)+axis))*(unsigned)I32(dc,BBK_DC_AT(viewport_width)+axis);
    return add32(add32((int)native_runtime_map_divide(product,(unsigned)I32(dc,BBK_DC_AT(logical_width)+axis)),I32(dc,BBK_DC_AT(bounds.left)+axis)),I32(dc,BBK_DC_AT(viewport_x)+axis));
}
FN(native_gui_DrawIcon)
void native_gui_DrawIcon(int handle,int x,int y,int width,int height,int icon_handle)
{
    volatile NativeIcon *icon=(volatile NativeIcon*)(unsigned)icon_handle;
    volatile DC *dc=handle?(volatile DC*)(unsigned)handle:&native_gui_screen_dc;
    if(handle&&dc->flags==0x82u&&!native_gui_internal_RefreshDCClip(dc,0))return;
    if(width<=0)width=icon->width;if(height<=0)height=icon->height;
    int end_x=add32(x,width),end_y=add32(y,height);
    x=icon_map(dc,x,0);y=icon_map(dc,y,4);end_x=icon_map(dc,end_x,0);end_y=icon_map(dc,end_y,4);
    Rect bound={x,y,sub32(end_x,1),sub32(end_y,1)};native_gui_NormalizeRect(&bound);
    width=add32(sub32(bound.right,bound.left),1);height=add32(sub32(bound.bottom,bound.top),1);
    /* The original intentionally continues even when this intersection fails. */
    native_gui_IntersectRect(&bound,&bound,&dc->effective.bound);
    volatile GC *gc=(volatile GC*)dc->gc;
    if(native_gui_gal_output->set_gc)native_gui_gal_output->set_gc((struct T_GAL_GraphicContext*)gc);
    int bytes=native_gui_gal_output->bytes_fn(gc);
    unsigned size=(unsigned)width*(unsigned)height*(unsigned)bytes;
    unsigned char *screen=(unsigned char*)native_runtime_malloc(size),*and_bits=0,*xor_bits=0;
    if(screen){
        if(width!=icon->width||height!=icon->height){
            and_bits=(unsigned char*)native_runtime_malloc(size);xor_bits=(unsigned char*)native_runtime_malloc(size);
            if(!and_bits||!xor_bits)goto release;
            native_gui_gal_output->scale_box(gc,icon->width,icon->height,icon->and_bits,width,height,and_bits);
            native_gui_gal_output->scale_box(gc,icon->width,icon->height,icon->xor_bits,width,height,xor_bits);
        }else{and_bits=(unsigned char*)icon->and_bits;xor_bits=(unsigned char*)icon->xor_bits;}
        native_gui_gal_output->get_box((struct T_GAL_GraphicContext*)gc,x,y,width,height,screen);
        for(unsigned i=0;i<size;++i)screen[i]=(unsigned char)((screen[i]&and_bits[i])^xor_bits[i]);
        for(volatile ClipNode *node=dc->effective.head;node;node=node->next){
            if(!native_gui_DoesIntersect(&bound,&node->rect))continue;
            native_gui_gal_output->set_clipping(gc,node->rect.left,node->rect.top,sub32(node->rect.right,1),sub32(node->rect.bottom,1));
            native_gui_gal_output->put_box(gc,x,y,width,height,screen);
        }
    }
release:
    native_runtime_free((unsigned)screen);
    if(width!=icon->width||height!=icon->height){native_runtime_free((unsigned)and_bits);native_runtime_free((unsigned)xor_bits);}
}
