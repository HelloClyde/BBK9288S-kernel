/* GDI point mapping, effective-region search and RGB/pixel dispatch. */
#include "dc_abi.h"
#undef FN
#include "pixel_color.h"
int native_gui_internal_RefreshDCClip(volatile DC*,unsigned);
int native_gui_PtInRect(const volatile Rect*,int,int);
static inline volatile GC *gc(volatile DC *dc){return (volatile GC*)dc->gc;}
static inline int prepare(volatile DC *handle,volatile DC **out)
{
    volatile DC *dc=screen_if_zero(handle);*out=dc;
    return !handle || dc->flags!=0x82 || native_gui_internal_RefreshDCClip(dc,0);
}
static __attribute__((noinline)) int mapped(volatile DC *dc,int value,unsigned origin,unsigned scale,unsigned divisor,unsigned viewport,unsigned offset)
{
    u32 product=(u32)sub32(value,I32(dc,origin))*D32(dc,scale);
    u32 quotient=native_runtime_map_divide(product,D32(dc,divisor));
    return add32(add32((int)quotient,I32(dc,offset)),I32(dc,viewport));
}
static inline void map_point(volatile DC *dc,int *x,int *y)
{
    if(dc==&native_gui_screen_dc)return;
    if(!D32(dc,BBK_DC_AT(map_mode))){*x=add32(*x,I32(dc,BBK_DC_AT(bounds.left)));*y=add32(*y,I32(dc,BBK_DC_AT(bounds.top)));}
    else{*x=mapped(dc,*x,BBK_DC_AT(logical_x),BBK_DC_AT(viewport_width),BBK_DC_AT(logical_width),BBK_DC_AT(viewport_x),BBK_DC_AT(bounds.left));*y=mapped(dc,*y,BBK_DC_AT(logical_y),BBK_DC_AT(viewport_height),BBK_DC_AT(logical_height),BBK_DC_AT(viewport_y),BBK_DC_AT(bounds.top));}
}
static inline int intersects(volatile DC *dc,int x,int y)
{Rect point={sub32(x,1),sub32(y,1),add32(x,1),add32(y,1)};return native_gui_IntersectRect(&point,&point,&dc->effective.bound);}
static inline volatile ClipNode *find(volatile DC *dc,int x,int y)
{
    volatile ClipNode *node=dc->effective.head;
    while(node){if(native_gui_PtInRect(&node->rect,x,y))return node;node=node->next;}
    return 0;
}
static inline void select_node(volatile DC *dc,volatile ClipNode *node)
{
    native_gui_gal_output->set_clipping(gc(dc),node->rect.left,node->rect.top,sub32(node->rect.right,1),sub32(node->rect.bottom,1));
}
static inline void draw(volatile DC *dc,int x,int y,u32 color)
{
    volatile ClipNode *node=find(dc,x,y);
    if(node){select_node(dc,node);native_gui_gal_output->draw_pixel(gc(dc),x,y,color);}
}
FN(native_gui_SetPixel)
void native_gui_SetPixel(volatile DC *handle,int x,int y,u32 color)
{
    volatile DC *dc;if(!prepare(handle,&dc))return;
    map_point(dc,&x,&y);if(!intersects(dc,x,y))return;
    u32 old;native_gui_gal_output->get_foreground(gc(dc),&old);
    __typeof__(((GALPrefix*)0)->set_foreground) set=native_gui_gal_output->set_foreground;if(set)set(gc(dc),color);
    draw(dc,x,y,color);
    set=native_gui_gal_output->set_foreground;if(set)set(gc(dc),old);
}
FN(native_gui_SetPixelRGB)
void native_gui_SetPixelRGB(volatile DC *handle,int x,int y,int red,int green,int blue)
{
    volatile DC *dc;if(!prepare(handle,&dc))return;
    map_point(dc,&x,&y);if(!intersects(dc,x,y))return;
    u32 old;native_gui_gal_output->get_foreground(gc(dc),&old);
    u8 rgb[3]={(u8)red,(u8)green,(u8)blue};u32 color=native_gui_gal_output->map_color(gc(dc),rgb);
    __typeof__(((GALPrefix*)0)->set_foreground) set=native_gui_gal_output->set_foreground;if(set)set(gc(dc),color);
    draw(dc,x,y,color);
    set=native_gui_gal_output->set_foreground;if(set)set(gc(dc),old);
}
FN(native_gui_GetPixel)
u32 native_gui_GetPixel(volatile DC *handle,int x,int y)
{
    volatile DC *dc;if(!prepare(handle,&dc))return 0xffffffffu;
    map_point(dc,&x,&y);if(!intersects(dc,x,y))return 0xffffffffu;
    u32 color=0;volatile ClipNode *node=find(dc,x,y);
    if(node){select_node(dc,node);native_gui_gal_output->get_pixel(gc(dc),x,y,&color);}
    return color;
}
FN(native_gui_GetPixelRGB)
void native_gui_GetPixelRGB(volatile DC *handle,int x,int y,volatile int *red,volatile int *green,volatile int *blue)
{
    volatile DC *dc=screen_if_zero(handle);
    *red=-1;*green=-1;*blue=-1;
    if(handle && dc->flags==0x82 && !native_gui_internal_RefreshDCClip(dc,0))return;
    map_point(dc,&x,&y);if(!intersects(dc,x,y))return;
    volatile ClipNode *node=find(dc,x,y);
    if(node){
        select_node(dc,node);
        u32 color=0;native_gui_gal_output->get_pixel(gc(dc),x,y,&color);
        /* Explicit input-domain correction: unsupported native depths leave
         * this stack byte array uninitialized. Keep supported depths strict;
         * report deterministic zero channels for the unsupported path. */
        u8 rgb[3]={0,0,0};native_gui_gal_output->unmap_pixel(gc(dc),color,rgb);
        *red=rgb[0];*green=rgb[1];*blue=rgb[2];
    }
}
FN(native_gui_RGB2Pixel)
u32 native_gui_RGB2Pixel(volatile DC *handle,int red,int green,int blue)
{
    u8 rgb[4]={(u8)red,(u8)green,(u8)blue,0};
    return native_gui_gal_output->map_color(gc(screen_if_zero(handle)),rgb);
}
