/* SPDX-License-Identifier: Apache-2.0 */
#ifndef GUI_SYS_DRAW_POINT_H
#define GUI_SYS_DRAW_POINT_H
#include "dc_abi.h"
static inline void sys_draw_point(volatile DC *dc,int *x,int *y)
{
    if(dc==&native_gui_screen_dc)return;
    if(!D32(dc,BBK_DC_AT(map_mode))){
        *x=(int)((unsigned)*x+D32(dc,BBK_DC_AT(bounds.left)));
        *y=(int)((unsigned)*y+D32(dc,BBK_DC_AT(bounds.top)));
    }else{
        unsigned u=((unsigned)*x-D32(dc,BBK_DC_AT(logical_x)))*D32(dc,BBK_DC_AT(viewport_width));
        u=native_runtime_map_divide(u,D32(dc,BBK_DC_AT(logical_width)));
        *x=(int)(u+D32(dc,BBK_DC_AT(bounds.left))+D32(dc,BBK_DC_AT(viewport_x)));
        unsigned v=((unsigned)*y-D32(dc,BBK_DC_AT(logical_y)))*D32(dc,BBK_DC_AT(viewport_height));
        v=native_runtime_map_divide(v,D32(dc,BBK_DC_AT(logical_height)));
        *y=(int)(v+D32(dc,BBK_DC_AT(bounds.top))+D32(dc,BBK_DC_AT(viewport_y)));
    }
}
#endif
