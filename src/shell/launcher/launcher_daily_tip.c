/* SPDX-License-Identifier: Apache-2.0 - factory daily-tip modal window. */
#include "native_modal_layout.h"
#include "native_shell_resources.h"
#include "native_power_display_ram.h"
#include "native_screen_layout.h"
#include "native_launcher_resources.h"
#include "native_launcher_flow.h"
/* Page numbers are one based. Index with target-width integer arithmetic:
 * setup may still report page zero. Keep the factory word read preceding
 * the image table in that case, without an out-of-range C array index. */
__attribute__((used,aligned(1),section(".bss.native_launcher_tip_page")))
volatile unsigned char native_launcher_tip_page;
__attribute__((used,aligned(4),section(".bss.native_launcher_tip_images")))
volatile unsigned native_launcher_tip_images[TIP_PAGE_COUNT];
__attribute__((used,aligned(4),section(".bss.native_launcher_tip_input")))
volatile struct {
    unsigned key_held,pointer_held,disabled,pressed;
} native_launcher_tip_input;
_Static_assert(sizeof(native_launcher_tip_input)==16 && sizeof(native_launcher_tip_images)==68,
               "launcher tip ROM layout");

static int tip_hit(unsigned packed)
{
    return native_launcher_spaced_grid_hit((unsigned short)packed,(int)(packed>>16),
            TIP_FIRST_X,TIP_BUTTON_Y,TIP_FIRST_RIGHT,TIP_BUTTON_BOTTOM,
            TIP_SECOND_X,TIP_BUTTON_BOTTOM,TIP_BUTTON_COUNT,TIP_BUTTON_ROWS,TIP_LAST_INDEX);
}
static void next_tip(void)
{
    native_launcher_tip_page=(unsigned char)(native_launcher_tip_page+1u);
    if(native_launcher_tip_page>TIP_PAGE_COUNT)native_launcher_tip_page=1;
}
static void tip_button(unsigned window,unsigned index,unsigned image)
{
    launcher_point16 point;
    native_launcher_cell_origin(&point,index,TIP_FIRST_X,TIP_BUTTON_Y,TIP_FIRST_RIGHT,
        TIP_BUTTON_BOTTOM,TIP_SECOND_X,TIP_BUTTON_BOTTOM,TIP_BUTTON_COUNT);
    volatile DC *dc=native_gui_GetClientDC(window);native_gui_SetInstantPaint(1);
    /* Halfword loads in the original zero-extend the stored coordinates. */
    unsigned x=(unsigned short)point.x,y=(unsigned short)point.y;
    native_gui_PutSubImageArea((int)L_ADDR(dc),(int)x,(int)y,TIP_BUTTON_WIDTH,TIP_BUTTON_HEIGHT,(unsigned char*)image,(int)x,(int)y);
    native_gui_SetInstantPaint(0);native_gui_ReleaseDC(dc);
}
FLOW_FN(native_launcher_daily_tip_proc)
int native_launcher_daily_tip_proc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    switch(message){
    case BBK_MSG_CREATE:native_launcher_backlight_notify(1);native_launcher_tip_page=native_settings_GetLanguage();break;
    case BBK_MSG_KEYDOWN:native_launcher_tip_input.key_held=1;break;
    case BBK_MSG_KEYUP:{
        if(!native_launcher_tip_input.key_held)return 0;
        native_launcher_tip_input.key_held=0;unsigned key=(unsigned short)wp;
        if(key==BBK_SCANCODE_CURSORBLOCKUP||key==BBK_SCANCODE_CURSORBLOCKLEFT){
            native_launcher_tip_page=(unsigned char)(native_launcher_tip_page-1u);
            if(!native_launcher_tip_page)native_launcher_tip_page=TIP_PAGE_COUNT;
            native_gui_InvalidateRect(window,0,0);
        }else if(key==BBK_SCANCODE_CURSORBLOCKDOWN||key==BBK_SCANCODE_CURSORBLOCKRIGHT){next_tip();native_gui_InvalidateRect(window,0,0);}
        else if(key==BBK_SCANCODE_ENTER){
            native_status_lighting.backlight.word=!native_status_lighting.backlight.word;native_launcher_backlight_notify(native_status_lighting.backlight.word);
        }else if(key==BBK_SCANCODE_ESCAPE)native_gui_SendMessage(window,BBK_MSG_CLOSE,0,0);
        break;
    }
    case BBK_MSG_KILLFOCUS:native_gui_SendMessage(window,BBK_MSG_CLOSE,0,0);break;
    case BBK_MSG_LBUTTONDOWN:{
        int index=tip_hit(lp);if(index==-1)return 0;
        native_launcher_tip_input.pressed=(unsigned)index;native_launcher_tip_input.pointer_held=1;
        tip_button(window,(unsigned)index,BBK_SHELL_IMAGE(tip_pressed));native_gui_SetCapture(window);break;
    }
    case BBK_MSG_LBUTTONUP:{
        int x=(unsigned short)lp,y=(int)(lp>>16);
        native_gui_ScreenToClient(window,&x,&y);native_gui_ReleaseCapture();
        if(!native_launcher_tip_input.pointer_held)return 0;
        native_launcher_tip_input.pointer_held=0;
        int index=native_launcher_spaced_grid_hit(x,y,
            TIP_FIRST_X,TIP_BUTTON_Y,TIP_FIRST_RIGHT,TIP_BUTTON_BOTTOM,
            TIP_SECOND_X,TIP_BUTTON_BOTTOM,TIP_BUTTON_COUNT,TIP_BUTTON_ROWS,TIP_LAST_INDEX);
        if((unsigned)index!=native_launcher_tip_input.pressed){
            tip_button(window,L_B(L_ADDR(&native_launcher_tip_input.pressed)),BBK_SHELL_IMAGE(tip_background));return 0;
        }
        if(index==-1)return 0;
        native_launcher_tip_input.pressed=0xffffffffu;
        if(index==TIP_ACTION_DISABLE){native_launcher_tip_input.disabled=!native_launcher_tip_input.disabled;native_gui_InvalidateRect(window,0,0);}
        else if(index==TIP_ACTION_NEXT){next_tip();native_gui_InvalidateRect(window,0,0);}
        else if(index==TIP_ACTION_CLOSE)native_gui_SendMessage(window,BBK_MSG_CLOSE,0,0);
        break;
    }
    case BBK_MSG_PAINT:{
        volatile DC *dc=native_gui_BeginPaint(window);
        native_gui_PutImageArea((int)dc,0,0,TIP_IMAGE_WIDTH,TIP_IMAGE_HEIGHT,(unsigned char*)BBK_SHELL_IMAGE(tip_background));
        unsigned image=L_W(L_ADDR(native_launcher_tip_images)+((unsigned)native_launcher_tip_page-1u)*4u);
        native_gui_PutImageArea((int)dc,28,28,117,42,(unsigned char*)image);
        if(native_launcher_tip_input.disabled)native_gui_PutImageArea((int)dc,TIP_FIRST_X,TIP_BUTTON_Y,TIP_BUTTON_WIDTH,TIP_BUTTON_HEIGHT,(unsigned char*)BBK_SHELL_IMAGE(tip_disabled));
        native_gui_EndPaint(window,dc);break;
    }
    case BBK_MSG_CLOSE:{
        unsigned char value=0;
        if(!native_launcher_tip_input.disabled){next_tip();value=native_launcher_tip_page;}
        native_settings_SetLanguage(value,1);
        native_gui_DestroyMainWindow(window);native_gui_PostQuitMessage(window);return 0;
    }
    default:break;
    }
    return (unsigned)native_gui_DefaultMainWinProc(window,message,wp,lp);
}
FLOW_FN(native_launcher_daily_tip_create)
void native_launcher_daily_tip_create(volatile native_gui_main_create *out,unsigned host)
{
    out->style=BBK_WS_VISIBLE;out->exstyle=TIP_TOPMOST;out->caption=START_TEXT(daily_tip);out->menu=0;out->icon=0;
    out->callback=native_launcher_daily_tip_proc;
    int left=(int)(L_W(BBK_SCREEN_WIDTH_ADDR)-TIP_IMAGE_WIDTH)/2;out->left=left;
    /* Original height load follows the left-field store: out may alias
     * the screen-size globals, so do not hoist this load above that store. */
    int top=(int)(L_W(BBK_SCREEN_HEIGHT_ADDR)-TIP_IMAGE_HEIGHT)/2;out->top=top;
    out->right=(int)((unsigned)left+TIP_RIGHT_DELTA);out->bottom=(int)((unsigned)top+TIP_BOTTOM_DELTA);
    out->background=native_gui_GetSysPixelIndex(16);out->additional_data=0;out->host=host;
}
FLOW_FN(native_launcher_show_daily_tip)
int native_launcher_show_daily_tip(unsigned host)
{
    native_gui_main_create create;native_message message;
    native_launcher_daily_tip_create(&create,host);
    unsigned window=native_gui_CreateMainWindow(&create);if(window==0xffffffffu)return -1;
    while(native_gui_GetMessage(&message,window)){
        native_gui_TranslateMessage(&message);native_gui_DispatchMessage(&message);
    }
    native_gui_ThrowAwayMessages(window);native_gui_MainWindowCleanup(window);
    native_gui_SetActiveWindow(native_gui_desk_FirstVisible());
    native_launcher_select_category(host,0,0);return 0;
}
__attribute__((used,noinline))
void native_launcher_compat_return_home(unsigned host){(void)native_launcher_show_daily_tip(host);}
