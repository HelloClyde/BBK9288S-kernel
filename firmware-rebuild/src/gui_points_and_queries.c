/* SPDX-License-Identifier: Apache-2.0 */
#include "native_gui_message_calls.h"
#include "native_gui_window_calls.h"
#include "native_button_progress_protocol.h"
#include "native_desktop_requests.h"
#include "native_screen_layout.h"
#include "native_gui_stock_images.h"
#include "native_gui_mapping.h"
#include "native_gui_bitmap.h"
#include "dc_abi.h"

static int device_axis(volatile DC *dc,unsigned axis,unsigned position)
{
    position-=D32(dc,BBK_DC_AT(logical_x)+axis);
    position*=D32(dc,BBK_DC_AT(viewport_width)+axis);
    position=native_runtime_map_divide(position,D32(dc,BBK_DC_AT(logical_width)+axis));
    return (int)(position+D32(dc,BBK_DC_AT(viewport_x)+axis));
}
static int logical_axis(volatile DC *dc,unsigned axis,unsigned position)
{
    position-=D32(dc,BBK_DC_AT(viewport_x)+axis);
    position*=D32(dc,BBK_DC_AT(logical_width)+axis);
    position=native_runtime_map_divide(position,D32(dc,BBK_DC_AT(viewport_width)+axis));
    return (int)(position+D32(dc,BBK_DC_AT(logical_x)+axis));
}

FN(native_gui_LPtoDP)
void native_gui_LPtoDP(int hdc,T_GUI_Point *point)
{
    volatile DC *dc=screen_if_zero((volatile DC *)hdc);
    if(D32(dc,BBK_DC_AT(map_mode))){
        point->x=device_axis(dc,0,point->x);
        point->y=device_axis(dc,4,point->y);
    }
}

FN(native_gui_DPtoLP)
void native_gui_DPtoLP(int hdc,T_GUI_Point *point)
{
    volatile DC *dc=screen_if_zero((volatile DC *)hdc);
    if(D32(dc,BBK_DC_AT(map_mode))){
        point->x=logical_axis(dc,0,point->x);
        point->y=logical_axis(dc,4,point->y);
    }
}

FN(native_gui_SPtoLP)
void native_gui_SPtoLP(int hdc,T_GUI_Point *point)
{
    volatile DC *dc=(volatile DC *)hdc;
    if(!dc || dc==&native_gui_screen_dc)return;
    unsigned x=(unsigned)point->x-D32(dc,BBK_DC_AT(bounds.left));
    point->x=(int)x;
    point->y=(int)((unsigned)point->y-D32(dc,BBK_DC_AT(bounds.top)));
    if(D32(dc,BBK_DC_AT(map_mode))){
        point->x=logical_axis(dc,0,x);
        point->y=logical_axis(dc,4,point->y);
    }
}

FN(native_gui_GetLCDProperty)
int native_gui_GetLCDProperty(int which)
{
    switch(which){
    case 0:return (int)W32(BBK_SCREEN_WIDTH_ADDR,0);
    case 1:return (int)W32(BBK_SCREEN_HEIGHT_ADDR,0);
    case 2:return 2;
    case 3:return 1;
    default:return -1;
    }
}

FN(native_gui_GetSystemBitmap)
T_GUI_Bitmap *native_gui_GetSystemBitmap(int id)
{
    if((unsigned)id>=GUI_STOCK_BITMAP_COUNT)return 0;
    return (T_GUI_Bitmap *)native_gui_stock_bitmaps[id];
}

FN(native_gui_ResetTimer)
unsigned native_gui_ResetTimer(int window,int id,int speed)
{
    /* The desktop handler reads the first three words. The fourth
     * word of this caller's 16-byte frame is not initialized. */
    struct NativeTimerRequest request;
    request.window=(unsigned)window;
    request.id=(unsigned)id;
    request.ticks=(unsigned)speed;
    return (unsigned)native_gui_SendMessage(0,DESK_RESET_TIMER,0,(unsigned)&request);
}

FN(native_gui_CheckDlgButton)
void native_gui_CheckDlgButton(int dialog,int id,int check)
{
    unsigned item=native_gui_GetDlgItem(dialog,id);
    if(!item)return;
    unsigned flags=native_gui_SendMessage(item,BBK_MSG_GETDLGCODE,0,0);
    if(flags&BBK_DLGCODE_BUTTON)check=check!=0;
    else if(!(flags&BBK_DLGCODE_3STATE))return;
    native_gui_SendMessage(item,BBK_MSG_BTN_SETCHECK,(unsigned)check,0);
}
