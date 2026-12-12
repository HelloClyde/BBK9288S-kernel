/* SPDX-License-Identifier: Apache-2.0 */
#include "paint_abi.h"
#undef FN
#include "raster_pixel.h"
#include "native_gui_bitblt.h"
#include "native_gui_rectangles.h"
unsigned native_gui_update_client_state(unsigned);
void native_gui_SetRect(volatile Rect*,int,int,int,int);
unsigned native_gui_GetWindowRect(unsigned,unsigned*);
int native_gui_EqualRect(const volatile Rect*,const volatile Rect*);
unsigned native_gui_IsControl(unsigned);
/* Keep each callback's native sequence observable; the GAL global and each
 * volatile clip-node link are re-read after the preceding callback. */
static int mapped(volatile DC *dc,int coordinate,unsigned axis)
{
    if(dc==&native_gui_screen_dc)return coordinate;
    if(!I32(dc,112))return add32(coordinate,I32(dc,64+axis));
    unsigned product=(unsigned)sub32(coordinate,I32(dc,132+axis))*(unsigned)I32(dc,124+axis);
    int quotient=(int)native_runtime_map_divide(product,(unsigned)I32(dc,140+axis));
    return add32(add32(quotient,I32(dc,64+axis)),I32(dc,116+axis));
}
FN(native_gui_BitBlt)
void native_gui_BitBlt(int source_handle,int sx,int sy,int width,int height,int destination_handle,int dx,int dy,unsigned rop)
{
    (void)rop;
    volatile DC *src=source_handle?(volatile DC*)(unsigned)source_handle:&native_gui_screen_dc;
    volatile DC *dst=destination_handle?(volatile DC*)(unsigned)destination_handle:&native_gui_screen_dc;
    if(destination_handle&&D32(dst,4)==0x82u&&!native_gui_internal_RefreshDCClip(dst,0))return;
    int ex=add32(sx,width),ey=add32(sy,height);
    sx=mapped(src,sx,0);sy=mapped(src,sy,4);ex=mapped(src,ex,0);ey=mapped(src,ey,4);
    width=ex>sx?sub32(ex,sx):sub32(sx,ex);height=ey>sy?sub32(ey,sy):sub32(sy,ey);
    dx=mapped(dst,dx,0);dy=mapped(dst,dy,4);
    Rect area={dx,dy,add32(dx,width),add32(dy,height)};native_gui_NormalizeRect(&area);
    for(volatile ClipNode *node=dst->effective.head;node;node=node->next){
        if(!native_gui_DoesIntersect(&area,&node->rect))continue;
        native_gui_gal_output->set_clipping((volatile GC*)dst->gc,node->rect.left,node->rect.top,sub32(node->rect.right,1),sub32(node->rect.bottom,1));
        native_gui_gal_output->cross_blit((volatile GC*)src->gc,sx,sy,width,height,(volatile GC*)dst->gc,dx,dy);
    }
}
FN(native_gui_MoveWindow)
unsigned native_gui_MoveWindow(int handle,int x,int y,int width,int height,unsigned paint)
{
    unsigned window=(unsigned)handle;Rect desired,old,actual;
    native_gui_SetRect(&desired,x,y,sub32(add32(x,width),1),sub32(add32(y,height),1));
    native_gui_GetWindowRect(window,(unsigned*)&old);
    native_gui_SendMessage(window,0x25,(unsigned)&desired,(unsigned)&actual);
    if(native_gui_EqualRect(&old,&actual))return 0;
    if(native_gui_IsControl(window)){
        unsigned parent=W32(window,188);
        if((W32(window,36)&0x08000000u)&&(W32(parent,36)&0x08000000u)&&!W32(parent,92)){
            volatile DC *dc=native_gui_GetClientDC(parent);
            native_gui_BitBlt((int)(unsigned)dc,(int)W32(window,4),(int)W32(window,8),sub32((int)W32(window,12),(int)W32(window,4)),sub32((int)W32(window,16),(int)W32(window,8)),(int)(unsigned)dc,actual.left,actual.top,W32(parent,92));
            native_gui_ReleaseDC(dc);W32(window,36)&=~0x08000000u;
            native_gui_InvalidateRect(parent,(const volatile Rect*)(window+4),1);W32(window,36)|=0x08000000u;
        }
    }else native_gui_SendMessage(0,0xf7,window,(unsigned)&actual);
    native_gui_SendMessage(window,0x22,(unsigned)&actual,0);native_gui_update_client_state(window);
    native_gui_SendMessage(window,0xb2,0,0);
    if(paint){native_gui_InvalidateRect(window,0,1);native_gui_SendMessage(window,0xb1,0,0);}
    return 1;
}
