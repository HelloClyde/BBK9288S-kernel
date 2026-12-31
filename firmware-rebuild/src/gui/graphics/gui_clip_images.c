/* SPDX-License-Identifier: Apache-2.0
 * SDK GUI 0x3d8/0x3dc and 0x58c/0x590. Stock DC coordinate mapping
 * and two-bit source rows. The source pitch is computed before clipping. */
#include "paint_abi.h"
#undef FN
#include "native_gui_packed_operations.h"
extern volatile int native_gui_screen_width,native_gui_screen_height;
void native_gui_SetRect(volatile Rect *,int,int,int,int);
_Static_assert(offsetof(GC,pixels)==68 && offsetof(DC,gc)==16,"graphic context pixels");

static int map_axis(volatile DC *dc,int coordinate,unsigned axis)
{
    unsigned translated=(unsigned)coordinate-D32(dc,BBK_DC_AT(logical_x)+axis);
    unsigned product=translated*D32(dc,BBK_DC_AT(viewport_width)+axis);
    unsigned value=native_runtime_map_divide(product,D32(dc,BBK_DC_AT(logical_width)+axis));
    value+=D32(dc,BBK_DC_AT(bounds.left)+axis);
    return (int)(value+D32(dc,BBK_DC_AT(viewport_x)+axis));
}

static __attribute__((noinline)) void map_pair(volatile DC *dc,volatile int *x,volatile int *y)
{
    if(dc==&native_gui_screen_dc)return;
    if(!D32(dc,BBK_DC_AT(map_mode))){
        *x=add32(*x,I32(dc,BBK_DC_AT(bounds.left)));
        *y=add32(*y,I32(dc,BBK_DC_AT(bounds.top)));
    }else{
        *x=map_axis(dc,*x,0);
        *y=map_axis(dc,*y,4);
    }
}

FN(native_gui_ExcludeClipRect)
void native_gui_ExcludeClipRect(int handle,int left,int top,int right,int bottom)
{
    volatile DC *dc=screen_if_zero((volatile DC *)(unsigned)handle);
    Rect rect;
    native_gui_SetRect(&rect,left,top,right,bottom);
    native_gui_NormalizeRect(&rect);
    if(native_gui_IsRectEmpty(&rect))return;
    native_gui_SubtractClipRect(&dc->logical,&rect);
    /* The factory maps the original corners here. IncludeClipRect below
     * instead maps the normalized logical rectangle. */
    map_pair(dc,&left,&top);
    map_pair(dc,&right,&bottom);
    native_gui_SetRect(&rect,left,top,right,bottom);
    native_gui_NormalizeRect(&rect);
    native_gui_SubtractClipRect(&dc->effective,&rect);
}

FN(native_gui_IncludeClipRect)
void native_gui_IncludeClipRect(int handle,int left,int top,int right,int bottom)
{
    volatile DC *dc=screen_if_zero((volatile DC *)(unsigned)handle);
    Rect rect;
    native_gui_SetRect(&rect,left,top,right,bottom);
    native_gui_NormalizeRect(&rect);
    if(native_gui_IsRectEmpty(&rect))return;
    native_gui_SubtractClipRect(&dc->logical,&rect);
    native_gui_AddClipRect(&dc->logical,&rect);
    map_pair(dc,&rect.left,&rect.top);
    map_pair(dc,&rect.right,&rect.bottom);
    native_gui_NormalizeRect(&rect);
    if(handle && dc->flags==0x82u){
        native_gui_internal_RefreshDCClip(dc,1);
    }else{
        native_gui_SubtractClipRect(&dc->effective,&rect);
        native_gui_IntersectClipRect(&dc->effective,&rect);
    }
}

FN(native_gui_SysShowPicV)
int native_gui_SysShowPicV(int x,int y,int width,int height,signed char *pic,
                           signed char *pixels,unsigned char mode)
{
    int pitch=add32(width,3)>>2;
    unsigned source=(unsigned)pic;
    unsigned phase=0;
    if(y<0){
        height=add32(height,y);
        source+=(0u-(unsigned)y)*(unsigned)pitch;
        y=0;
    }
    if(x<0){
        int skipped=sub32(0,x);
        width=add32(width,x);
        source+=(unsigned)(skipped>>2);
        phase=((unsigned)skipped&3u)<<1;
        x=0;
    }
    if(x>=native_gui_screen_width || y>=native_gui_screen_height)return 0;
    int limit=native_gui_screen_width;
    if(add32(x,width)>limit)width=sub32(limit,x);
    if(height<=0 || width<=0)return -1;
    for(int row=0;row<height;++row){
        int dest_y=add32(y,row);
        if(dest_y>=native_gui_screen_height)break;
        native_gui_packed2_OperationRow((volatile u8 *)pixels,(short)x,(short)dest_y,
            (short)width,(const volatile u8 *)source,phase,mode);
        source+=(unsigned)pitch;
    }
    return 0;
}

FN(native_gui_SysShowPicS)
void native_gui_SysShowPicS(int handle,int x,int y,int width,int height,signed char *pic,
                            unsigned char mode)
{
    volatile DC *dc=screen_if_zero((volatile DC *)(unsigned)handle);
    map_pair(dc,&x,&y);
    if(native_gui_fb_shadow_enabled)
        native_gui_SysShowPicV(x,y,width,height,pic,(signed char *)native_gui_fb_shadow_pixels,mode);
    volatile GC *gc=(volatile GC *)dc->gc;
    native_gui_SysShowPicV(x,y,width,height,pic,(signed char *)gc->pixels,mode);
}
