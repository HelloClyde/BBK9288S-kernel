/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_control_messages.h"
#include "native_gui_window_style.h"
#include "native_window_fields.h"
#include "paint_abi.h"
#undef FN
#include "raster_pixel.h"
#include "native_gui_bitblt.h"
#include "native_gui_rectangles.h"
unsigned native_gui_update_client_state(unsigned);
void native_gui_SetRect(volatile Rect*,int,int,int,int);
unsigned native_gui_GetWindowRect(unsigned,unsigned*);
int native_gui_EqualRect(const volatile Rect*,const volatile Rect*);
#include "native_gui_window_lifecycle_api.h"
/* Keep each callback's native sequence observable; the GAL global and each
 * volatile clip-node link are re-read after the preceding callback. */
static int mapped(volatile DC *dc,int coordinate,unsigned axis)
{
    if(dc==&native_gui_screen_dc)return coordinate;
    if(!I32(dc,BBK_DC_AT(map_mode)))return add32(coordinate,I32(dc,BBK_DC_AT(bounds.left)+axis));
    unsigned product=(unsigned)sub32(coordinate,I32(dc,BBK_DC_AT(logical_x)+axis))*(unsigned)I32(dc,BBK_DC_AT(viewport_width)+axis);
    int quotient=(int)native_runtime_map_divide(product,(unsigned)I32(dc,BBK_DC_AT(logical_width)+axis));
    return add32(add32(quotient,I32(dc,BBK_DC_AT(bounds.left)+axis)),I32(dc,BBK_DC_AT(viewport_x)+axis));
}
FN(native_gui_BitBlt)
void native_gui_BitBlt(int source_handle,int sx,int sy,int width,int height,int destination_handle,int dx,int dy,unsigned rop)
{
    (void)rop;
    volatile DC *src=source_handle?(volatile DC*)(unsigned)source_handle:&native_gui_screen_dc;
    volatile DC *dst=destination_handle?(volatile DC*)(unsigned)destination_handle:&native_gui_screen_dc;
    if(destination_handle&&D32(dst,BBK_DC_PREFIX(flags))==0x82u&&!native_gui_internal_RefreshDCClip(dst,0))return;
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
    native_gui_SendMessage(window,BBK_MSG_SIZECHANGING,(unsigned)&desired,(unsigned)&actual);
    if(native_gui_EqualRect(&old,&actual))return 0;
    if(native_gui_IsControl(window)){
        unsigned parent=GUI_WINDOW_WORD(window,parent);
        if((GUI_WINDOW_WORD(window,style)&(unsigned)BBK_WS_VISIBLE)&&(GUI_WINDOW_WORD(parent,style)&(unsigned)BBK_WS_VISIBLE)&&!GUI_WINDOW_WORD(parent,paint_depth)){
            volatile DC *dc=native_gui_GetClientDC(parent);
            native_gui_BitBlt((int)(unsigned)dc,
                (int)GUI_WINDOW_WORD(window,outer.left),(int)GUI_WINDOW_WORD(window,outer.top),
                sub32((int)GUI_WINDOW_WORD(window,outer.right),(int)GUI_WINDOW_WORD(window,outer.left)),
                sub32((int)GUI_WINDOW_WORD(window,outer.bottom),(int)GUI_WINDOW_WORD(window,outer.top)),
                (int)(unsigned)dc,actual.left,actual.top,GUI_WINDOW_WORD(parent,paint_depth));
            native_gui_ReleaseDC(dc);GUI_WINDOW_WORD(window,style)&=~(unsigned)BBK_WS_VISIBLE;
            native_gui_InvalidateRect(parent,(const volatile Rect*)(window+offsetof(struct NativeWindowFields,outer)),1);GUI_WINDOW_WORD(window,style)|=(unsigned)BBK_WS_VISIBLE;
        }
    }else native_gui_SendMessage(0,BBK_MSG_MOVEMAINWIN,window,(unsigned)&actual);
    native_gui_SendMessage(window,BBK_MSG_CHANGESIZE,(unsigned)&actual,0);native_gui_update_client_state(window);
    native_gui_SendMessage(window,BBK_MSG_NCPAINT,0,0);
    if(paint){native_gui_InvalidateRect(window,0,1);native_gui_SendMessage(window,BBK_MSG_PAINT,0,0);}
    return 1;
}
