/* SPDX-License-Identifier: Apache-2.0 - factory spaced cells and lamp notice. */
#include "native_launcher_flow.h"
FLOW_FN(native_launcher_spaced_grid_hit)
int native_launcher_spaced_grid_hit(int x,int y,int left,int top,int right,int bottom,
                                  int nextleft,int nexttop,int columns,int rows,int total)
{
    unsigned width=(unsigned)right-(unsigned)left;
    int maximum=(int)((unsigned)nextleft+((unsigned)columns-1u)*width);
    if(x>maximum)return -1;
    return native_launcher_grid_hit(x,y,left,top,
        (int)((unsigned)nextleft-(unsigned)left),(int)((unsigned)nexttop-(unsigned)top),
        (int)width,(int)((unsigned)bottom-(unsigned)top),columns,rows,total);
}
FLOW_FN(native_launcher_cell_origin)
launcher_point16 *native_launcher_cell_origin(launcher_point16 *out,unsigned index,
 int left,int top,int right,int bottom,int nextleft,int nexttop,int columns)
{
    (void)right;(void)bottom;
    unsigned byte=(unsigned char)index;
    unsigned column=native_runtime_signed_remainder(byte,(unsigned)columns);
    unsigned row=native_runtime_map_divide(byte,(unsigned)columns);
    short x=(short)((unsigned)left+column*((unsigned)nextleft-(unsigned)left));
    short y=(short)((unsigned)top+row*((unsigned)nexttop-(unsigned)top));
    out->x=x;out->y=y;return out;
}
FLOW_FN(native_launcher_backlight_notify)
void native_launcher_backlight_notify(unsigned enabled)
{
    L_W(0x2380768)=enabled;
    native_backlight_set(L_B(0x2380768));
    native_gui_SendMessage(L_W(0x2380668),0x839,0,0);
}
