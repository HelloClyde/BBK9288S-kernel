/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_control_messages.h"
#include "native_window_fields.h"
#include "paint_abi.h"
#include "native_scroll_services.h"
#include "native_runtime.h"

unsigned native_gui_geometry_HScrollRect(unsigned,unsigned);
unsigned native_gui_geometry_VScrollRect(unsigned,unsigned);
void native_gui_InflateRect(volatile Rect*,int,int);

FN(native_gui_internal_ShowScrollBar)
unsigned native_gui_internal_ShowScrollBar(int window,int bar,unsigned shown)
{
    volatile native_scrollbar_state *state=native_gui_scroll_select(window,bar);
    if(!state)return 0;
    int hidden=!!(state->flags&2u);
    if(!!shown!=hidden)return 0;
    if(shown)state->flags&=(u8)~2u;
    else state->flags|=2u;
    native_gui_SendMessage(window,BBK_MSG_CHANGESIZE,0,0);
    Rect area,outer,client;
    if(bar==2)native_gui_geometry_VScrollRect((unsigned)window,(unsigned)&area);
    else native_gui_geometry_HScrollRect((unsigned)window,(unsigned)&area);
    native_gui_InflateRect(&area,1,1);
    /* This second scrollbar entry snapshots both rectangles and writes
     * the client copy back, with no call to update_client_state. */
    native_runtime_memcpy((unsigned)&outer,GUI_WINDOW_ADDR(window,outer),sizeof(outer));
    native_runtime_memcpy((unsigned)&client,GUI_WINDOW_ADDR(window,client),sizeof(client));
    native_runtime_memcpy(GUI_WINDOW_ADDR(window,client),(unsigned)&client,sizeof(client));
    if(!shown){
        int x=(int)GUI_WINDOW_WORD(window,client.left),y=(int)GUI_WINDOW_WORD(window,client.top);
        area.left=sub32(area.left,x);
        area.top=sub32(area.top,y);
        area.right=sub32(area.right,x);
        area.bottom=sub32(area.bottom,y);
    }
    native_gui_SendMessage(window,BBK_MSG_NCPAINT,0,0);
    if(!shown)native_gui_InvalidateRect((unsigned)window,&area,1);
    return 1;
}

static int map_origin(volatile DC *dc,int coordinate,unsigned axis)
{
    if(dc==&native_gui_screen_dc)return coordinate;
    if(!D32(dc,BBK_DC_AT(map_mode)))return add32(coordinate,I32(dc,BBK_DC_AT(bounds.left)+axis));
    unsigned value=((unsigned)coordinate-D32(dc,BBK_DC_AT(logical_x)+axis))*D32(dc,BBK_DC_AT(viewport_width)+axis);
    value=native_runtime_map_divide(value,D32(dc,BBK_DC_AT(logical_width)+axis));
    return (int)(value+D32(dc,BBK_DC_AT(bounds.left)+axis)+D32(dc,BBK_DC_AT(viewport_x)+axis));
}

FN(native_gui_internal_CopyExposed)
void native_gui_internal_CopyExposed(int source_x,int source_y,volatile DC *dc,int x,int y)
{
    if(!dc || dc->flags!=0x82 || !native_gui_internal_RefreshDCClip(dc,0))return;
    int dx=sub32(source_x,map_origin(dc,x,0));
    int dy=sub32(source_y,map_origin(dc,y,4));
    native_gui_gal_output->disable_clipping((volatile struct raster_gc *)dc->gc);
    for(volatile ClipNode *node=dc->effective.head;node;node=node->next){
        int left=node->rect.left,top=node->rect.top;
        int width=sub32(node->rect.right,left),height=sub32(node->rect.bottom,top);
        native_gui_gal_output->copy_box((volatile struct raster_gc *)dc->gc,
             add32(left,dx),add32(top,dy),width,height,left,top);
    }
    native_gui_gal_output->enable_clipping((volatile struct raster_gc *)dc->gc);
}
