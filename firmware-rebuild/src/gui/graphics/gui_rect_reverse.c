/* SPDX-License-Identifier: Apache-2.0 - SDK RectReverse, 02026fd6..02027234.
 * This preserves the factory overlap-only clip test and original save extent.
 * Multi-byte pixel storage and invalid/offscreen extents are separate unsafe
 * native domains, not ordinary differential test inputs. */
#include "paint_abi.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
static int mapped_axis(volatile DC *dc,int value,unsigned source_origin,
                       unsigned source_scale,unsigned device_scale,
                       unsigned viewport_origin,unsigned screen_origin)
{
    unsigned product=(unsigned)sub32(value,I32(dc,source_origin))*D32(dc,device_scale);
    unsigned quotient=native_runtime_map_divide(product,D32(dc,source_scale));
    return add32(add32((int)quotient,I32(dc,screen_origin)),I32(dc,viewport_origin));
}
static void to_screen(volatile DC *dc,int *x,int *y)
{
    if(dc==&native_gui_screen_dc)return;
    if(!D32(dc,BBK_DC_AT(map_mode))){*x=add32(*x,I32(dc,BBK_DC_AT(bounds.left)));*y=add32(*y,I32(dc,BBK_DC_AT(bounds.top)));return;}
    *x=mapped_axis(dc,*x,BBK_DC_AT(logical_x),BBK_DC_AT(logical_width),BBK_DC_AT(viewport_width),BBK_DC_AT(viewport_x),BBK_DC_AT(bounds.left));
    *y=mapped_axis(dc,*y,BBK_DC_AT(logical_y),BBK_DC_AT(logical_height),BBK_DC_AT(viewport_height),BBK_DC_AT(viewport_y),BBK_DC_AT(bounds.top));
}
static void from_screen(volatile DC *dc,int *x,int *y)
{
    if(dc==&native_gui_screen_dc)return;
    *x=sub32(*x,I32(dc,BBK_DC_AT(bounds.left)));*y=sub32(*y,I32(dc,BBK_DC_AT(bounds.top)));
    if(!D32(dc,BBK_DC_AT(map_mode)))return;
    unsigned product=(unsigned)sub32(*x,I32(dc,BBK_DC_AT(viewport_x)))*D32(dc,BBK_DC_AT(logical_width));
    *x=add32((int)native_runtime_map_divide(product,D32(dc,BBK_DC_AT(viewport_width))),I32(dc,BBK_DC_AT(logical_x)));
    product=(unsigned)sub32(*y,I32(dc,BBK_DC_AT(viewport_y)))*D32(dc,BBK_DC_AT(logical_height));
    *y=add32((int)native_runtime_map_divide(product,D32(dc,BBK_DC_AT(viewport_height))),I32(dc,BBK_DC_AT(logical_y)));
}
FN(native_gui_RectReverse)
void native_gui_RectReverse(int hwnd,int x,int y,int width,int height)
{
    volatile DC *acquired=native_gui_GetClientDC((unsigned)hwnd);
    volatile DC *dc=acquired?acquired:&native_gui_screen_dc;
    /* EXT2 + imm2 is 0x82, not2. The original refreshes only this flag word. */
    if(acquired&&D32(dc,BBK_DC_PREFIX(flags))==0x82u&&!native_gui_internal_RefreshDCClip(dc,0))goto done;
    int right=add32(x,width),bottom=add32(y,height);
    to_screen(dc,&x,&y);to_screen(dc,&right,&bottom);
    Rect overlap={x,y,sub32(right,1),sub32(bottom,1)};
    native_gui_NormalizeRect(&overlap);
    width=add32(sub32(overlap.right,overlap.left),1);
    height=add32(sub32(overlap.bottom,overlap.top),1);
    if(!native_gui_IntersectRect(&overlap,&overlap,&dc->effective.bound))goto done;
    unsigned bytes=(unsigned)width*(unsigned)height;
    unsigned buffer=native_runtime_malloc(bytes);if(!buffer)goto done;
    native_gui_SaveScreenBox(x,y,width,height,buffer);
    for(unsigned i=0;i<bytes;++i){volatile unsigned char *p=(volatile unsigned char*)(buffer+i);*p=(unsigned char)~*p;}
    from_screen(dc,&x,&y);
    native_gui_PutSavedBoxOnDC(acquired,x,y,width,height,buffer);
    native_runtime_free(buffer);
done:
    native_gui_ReleaseDC(acquired);
}
