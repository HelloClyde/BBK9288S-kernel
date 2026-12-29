/* SPDX-License-Identifier: Apache-2.0 - USB connection panel lifecycle. */
#include "native_status_messages.h"
#include "native_shell_resources.h"
#include "native_gui_ime.h"
#include "native_gui_hook_calls.h"
#include "native_gui_connection.h"
#include "native_resource_timers.h"
#include "native_launcher_font_reload.h"
#include "native_usb_message.h"
#include "native_power_display_ram.h"
#include "native_ime_state_ram.h"
#include "native_screen_layout.h"
#include "native_launcher_resources.h"
#include "native_launcher_flow.h"
#include "native_boot_tasks.h"
/* The connection window is distinct from the start-menu overlay. The
 * latter remembers the prior window and whether to restore input. */
extern volatile unsigned native_gui_desk_excluded[3],native_gui_desk_pinned;
extern volatile unsigned char native_gui_desk_timer_gate;
typedef struct {
    signed char state[32],hint[32];
} UsbPanelText;
__attribute__((used,aligned(4),section(".bss.native_usb_panel_text")))
UsbPanelText native_usb_panel_text;
__attribute__((used,aligned(4),section(".bss.native_usb_panel_return_window")))
volatile unsigned native_usb_panel_return_window;
__attribute__((used,aligned(4),section(".bss.native_usb_panel_timer_id")))
volatile unsigned native_usb_panel_timer_id;
__attribute__((used,aligned(1),section(".bss.native_usb_panel_connected")))
volatile unsigned char native_usb_panel_connected;
__attribute__((used,aligned(4),section(".bss.native_usb_panel_restore_input")))
volatile unsigned native_usb_panel_restore_input;
_Static_assert(sizeof(UsbPanelText)==64 && offsetof(UsbPanelText,hint)==32,"panel text layout");
_Static_assert(sizeof(((struct GuiBank_start_labels *)0)->waiting)<=32 &&
               sizeof(((struct GuiBank_start_labels *)0)->connected)<=32 &&
               sizeof(((struct GuiBank_start_labels *)0)->exit_hint)<=32 &&
               sizeof(((struct GuiBank_start_labels *)0)->input_disabled)<=32,"USB language labels");

FLOW_FN(native_launcher_gui_gate_open)
void native_launcher_gui_gate_open(void){native_gui_desk_timer_gate=1;}
FLOW_FN(native_launcher_gui_gate_close)
void native_launcher_gui_gate_close(void){native_gui_desk_timer_gate=0;}
FLOW_FN(native_launcher_restore_input)
int native_launcher_restore_input(void)
{
    if(native_gui_desk_pinned)return -1;
    unsigned target=L_W(IME_RECOGNITION_ADDR(owner));
    if(!target)target=native_gui_GetActiveWindow();
    (void)native_gui_OpenImeWindow((int)target);return 0;
}
FLOW_FN(native_launcher_usb_panel_gate)
void native_launcher_usb_panel_gate(unsigned show)
{
    if(!native_gui_desk_excluded[2])return;
    if(show){
        native_usb_panel_return_window=native_gui_desk_FirstVisible();
        native_launcher_gui_gate_close();
        if(native_gui_desk_pinned){native_usb_panel_restore_input=1;native_gui_messagebox_CloseIME();}
        else native_usb_panel_restore_input=0;
        native_gui_ShowWindow(native_gui_desk_excluded[2],BBK_SW_SHOWNORMAL);
        PWR_USB_OPEN=1;PWR_DISPLAY.usb_image_active=1;
        native_gui_InvalidateRect(native_gui_desk_excluded[0],0,0);
    }else{
        if(!native_gui_IsWindowVisible(native_gui_desk_excluded[2]))return;
        native_gui_ReleaseCapture();(void)native_gui_messagebox_UnregisterHook((int)PWR_LIGHT.mouse_hook);
        PWR_LIGHT.mouse_hook=0xffffffffu;native_launcher_gui_gate_open();
        native_gui_ShowWindow(native_gui_desk_excluded[2],BBK_SW_HIDE);PWR_DISPLAY.usb_image_active=0;PWR_USB_OPEN=0;
        native_gui_InvalidateRect(native_gui_desk_excluded[0],0,0);
        unsigned restore=native_usb_panel_return_window;
        if(restore){native_gui_SetActiveWindow(restore);native_usb_panel_return_window=0;}
        if(native_usb_panel_restore_input==1)native_launcher_restore_input();
    }
}
FLOW_FN(native_launcher_usb_panel_create)
void native_launcher_usb_panel_create(volatile native_gui_main_create *out)
{
    out->style=BBK_WS_VISIBLE;out->exstyle=USB_PANEL_TOPMOST;out->caption=START_TEXT(empty);
    out->menu=0;out->icon=0;out->callback=native_launcher_usb_panel_proc;
    out->left=0;out->top=0;out->right=native_gui_screen_width;out->bottom=native_gui_screen_height;
    out->background=native_gui_GetSysPixelIndex(15);out->additional_data=0;out->host=0;
}
FLOW_FN(native_launcher_usb_panel_proc)
int native_launcher_usb_panel_proc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    switch(message){
    case BBK_MSG_CREATE:
        native_runtime_strcpy(L_ADDR(native_usb_panel_text.state),START_TEXT(waiting));
        native_runtime_strcpy(L_ADDR(native_usb_panel_text.hint),START_TEXT(exit_hint));
        if(!native_gui_desk_IsTimerInstalled(window,native_usb_panel_timer_id))native_gui_SetTimer(window,native_usb_panel_timer_id,USB_PANEL_TIMER_INTERVAL);
        break;
    case DESK_MSG_TIMER:native_resource_ResetAutoPowerCountdown();break;
    case BBK_USB_WINDOW_ATTACH:
        native_usb_panel_connected=1;
        native_runtime_strcpy(L_ADDR(native_usb_panel_text.state),START_TEXT(connected));
        native_runtime_strcpy(L_ADDR(native_usb_panel_text.hint),START_TEXT(input_disabled));
        native_gui_InvalidateRect(window,0,1);break;
    case BBK_USB_WINDOW_DETACH:native_usb_panel_connected=0;native_gui_SendMessage(window,BBK_MSG_CLOSE,0,0);break;
    case BBK_MSG_PAINT:{
        volatile DC *dc=native_gui_BeginPaint(window);
        native_gui_PutImageArea((int)dc,0,0,(int)native_gui_screen_width,(int)native_gui_screen_height,(unsigned char*)BBK_SHELL_IMAGE(usb_panel));
        native_gui_TextOutLen((int)(L_ADDR(dc)),45,102,native_usb_panel_text.state,-1);
        native_gui_TextOutLen((int)(L_ADDR(dc)),0,220,native_usb_panel_text.hint,-1);
        native_gui_EndPaint(window,dc);break;
    }
    case BBK_MSG_KEYUP:
        if((unsigned short)wp==BBK_SCANCODE_ESCAPE && !native_usb_panel_connected){
            native_ros_sus_tsk(BOOT_USB_TASK);native_gui_SendMessage(window,BBK_MSG_CLOSE,0,0);
        }break;
    case BBK_MSG_LBUTTONUP:if(native_usb_panel_connected)native_gui_connection_MaskTouchTransition();break;
    case BBK_MSG_CLOSE:
        native_gui_KillTimer(window,native_usb_panel_timer_id);native_ros_sus_tsk(BOOT_USB_TASK);
        native_launcher_ReloadFontAndPen(window);native_gui_DestroyMainWindow(window);native_gui_PostQuitMessage(window);return 0;
    default:break;
    }
    return (unsigned)native_gui_DefaultMainWinProc(window,message,wp,lp);
}
__attribute__((used,noinline))
void native_launcher_compat_shell_activate(unsigned show){native_launcher_usb_panel_gate(show);}
