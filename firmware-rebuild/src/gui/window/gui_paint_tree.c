/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_window_calls.h"
#include "native_gui_window_style.h"
#include "native_window_fields.h"
#include "paint_abi.h"
#include "native_gui_pixel.h"
#include "native_gui_image_area.h"
#include "rtc_driver_abi.h"

#include "native_gui_metric_palette.h"
#include "native_gui_z_order.h"
extern volatile u8 native_gui_desk_timer_enabled;
u32 native_gui_GetClassName(u32);
u32 native_gui_internal_FindPaintWindow(u32);

FN(native_gui_SetWindowElementRGB)
unsigned native_gui_SetWindowElementRGB(unsigned index,int red,int green,int blue)
{
    if(index>=GUI_ELEMENT_PIXEL_COUNT)return 0;
    native_gui_element_colors[index]=native_gui_RGB2Pixel(0,red,green,blue);
    return 1;
}

FN(native_gui_SetWindowElementPixel)
unsigned native_gui_SetWindowElementPixel(unsigned index,unsigned pixel)
{
    if(index>=GUI_ELEMENT_PIXEL_COUNT)return 0;
    native_gui_element_colors[index]=pixel;
    return 1;
}

FN(native_gui_GetDlgItemClassName)
u32 native_gui_GetDlgItemClassName(u32 window,u32 id)
{
    return native_gui_GetClassName(native_gui_GetDlgItem(window,id));
}

static void invalidate_visible(u32 node)
{
    while(node){
        u32 window=W32(node,offsetof(ZNode,window));
        if(GUI_WINDOW_WORD(window,style)&(unsigned)BBK_WS_VISIBLE)native_gui_InvalidateRect(window,0,1);
        node=W32(node,offsetof(ZNode,link));
    }
}

FN(native_gui_desk_InvalidateVisible)
void native_gui_desk_InvalidateVisible(void)
{
    invalidate_visible((unsigned)native_gui_z_topmost.root);
    invalidate_visible((unsigned)native_gui_z_normal.root);
}

FN(native_gui_desk_EnableTimers)
void native_gui_desk_EnableTimers(void)
{
    native_gui_desk_timer_enabled=1;
}

FN(native_gui_desk_DisableTimers)
void native_gui_desk_DisableTimers(void)
{
    native_gui_desk_timer_enabled=0;
}

FN(native_gui_internal_LastSibling)
u32 native_gui_internal_LastSibling(u32 window)
{
    u32 next;
    while((next=GUI_WINDOW_WORD(window,link.control.next)))window=next;
    return window;
}

FN(native_gui_internal_FindPaintTree)
u32 native_gui_internal_FindPaintTree(u32 window)
{
    /* Search each main window's control tree before descending into its
     * first hosted main window. Continue with its hosted siblings. */
    do {
        u32 result=native_gui_internal_FindPaintWindow(window);
        if(result)return result;
        u32 first=GUI_WINDOW_WORD(window,link.main.first_hosted);
        if(first){
            result=native_gui_internal_FindPaintTree(first);
            if(result)return result;
        }
        window=GUI_WINDOW_WORD(window,link.main.next_hosted);
    }while(window);
    return 0;
}

FN(native_gui_internal_ReadClock)
void native_gui_internal_ReadClock(void)
{
    _Alignas(4) time_settings_rtc_time time;
    _Alignas(4) time_settings_rtc_date date;
    native_rtc_GetCurrDateTime(&time,&date);
}

FN(native_gui_PutClientImage)
void native_gui_PutClientImage(u32 window,int hdc,int x,int y,unsigned char *image)
{
    int width=(image[0]<<8)|image[1];
    int height=(image[2]<<8)|image[3];
    native_gui_ClientToScreen(window,&x,&y);
    native_gui_PutImageArea(hdc,x,y,width,height,image+4);
}

/* Fixed uninitialized storage. Only existing GUI routines write it. */
__attribute__((used,aligned(4),section(".bss.native_gui_element_colors")))
volatile unsigned native_gui_element_colors[GUI_ELEMENT_PIXEL_COUNT];
_Static_assert(sizeof(native_gui_element_colors)==148,"native_gui_element_colors RAM extent");
