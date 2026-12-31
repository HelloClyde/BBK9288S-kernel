/* SPDX-License-Identifier: Apache-2.0
 * Original 9288S format dialog, with both on-device confirmation dialogs.
 * The separate progress callback is the filesystem's int(int) consumer. */
#include "native_format_screen_rom.h"
#include "native_retained_ram.h"
#include "native_battery_state.h"
#include "resource_manager_abi.h"
#include "native_audio_control.h"
#include "native_gui_connection.h"
#include "native_gui_boot.h"
#include "fs_volume_abi.h"

int native_gui_TextOutLen(int,int,int,const signed char *,int);
unsigned native_settings_SetBrightness(unsigned char,unsigned);
void native_rtc_ClearAlarmIRQ(void);
void native_system_MaskInterrupts(void);
void native_system_WarmRestart(void);
void native_gui_event_backend_678C8(void);
void native_gui_event_backend_680B8(unsigned);

extern volatile unsigned native_format_ProgressBar;
#define FORMAT_BAR native_format_ProgressBar

RM_FN(native_format_Progress)
int native_format_Progress(int value)
{
    /* Preserve wrapping ADD followed by the original signed remainder. */
    if(native_runtime_signed_remainder((unsigned)value+1u,10u)==0){
        native_gui_SetInstantPaint(1);
        (void)native_gui_SendMessage((int)FORMAT_BAR,0xf0a4,0,0);
        (void)native_gui_SendMessage((int)FORMAT_BAR,0xb1,0,0);
        native_gui_SetInstantPaint(0);
    }
    return 1;
}
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_format_Progress),ft_progress_callback),
               "format callback must use the 32-bit SDK ABI");

static inline void format_line(volatile struct native_gui_device_context *dc,int y,unsigned text)
{
    (void)native_gui_TextOutLen((int)dc,0,y,(const signed char *)text,-1);
}

static void paint_format_notice(int window)
{
    volatile struct native_gui_device_context *dc=native_gui_BeginPaint((unsigned)window);
    (void)native_gui_SetBkColor((unsigned)dc,native_gui_GetSysPixelIndex(8));
    format_line(dc,0,BBK_FORMAT_TEXT(warning_top));
    format_line(dc,20,BBK_FORMAT_TEXT(warning_bottom));
    format_line(dc,40,BBK_FORMAT_TEXT(press_ok));
    format_line(dc,60,BBK_FORMAT_TEXT(restart_note));
    native_gui_EndPaint((unsigned)window,dc);
}

static void confirm_format(int window)
{
    native_audio_status status;
    (void)native_gui_SaveScreen();
    /* No side effects on the volume until both prompts return IDYES. */
    if(RM_MESSAGE_BOX(window,BBK_FORMAT_TEXT(first_confirm),BBK_FORMAT_TEXT(caption),0x122u)!=6 ||
       RM_MESSAGE_BOX(window,BBK_FORMAT_TEXT(repeat_confirm),BBK_FORMAT_TEXT(caption),0x122u)!=6){
        (void)native_gui_RestoreScreen();
        return;
    }
    if(native_audio_GetStatus(0,&status) && status.IsRunning)
        (void)native_audio_CloseAll();
    native_gui_event_backend_678C8();
    unsigned state=native_gui_BatteryState;
    if(state==1u || state==4u){
        if(state==1u)native_gui_event_backend_680B8(2);
        else{
            native_gui_event_backend_680B8(1);
            native_launcher_backend_audio(0);
        }
        /* Only these two branches reload the state after dispatch. */
        if(native_gui_BatteryState==1u){
            (void)native_gui_RestoreScreen();
            return;
        }
    }
    native_gui_connection_MaskTouchTransition();
    native_gui_connection_DisableInputInterrupts();
    native_rtc_ClearAlarmIRQ();
    native_system_MaskInterrupts();
    (void)native_gui_RestoreScreen();
    native_gui_SetInstantPaint(1);
    volatile struct native_gui_device_context *dc=native_gui_GetClientDC((unsigned)window);
    (void)native_gui_SetBkColor((unsigned)dc,native_gui_GetSysPixelIndex(8));
    format_line(dc,160,BBK_FORMAT_TEXT(in_progress));
    native_gui_SetInstantPaint(0);
    /* Original ignores the format result and continues the restart sequence. */
    (void)native_fs_format((const char *)BBK_FORMAT_TEXT(volume_label),native_format_Progress);
    native_gui_SetInstantPaint(1);
    format_line(dc,160,BBK_FORMAT_TEXT(complete));
    native_gui_SetInstantPaint(0);
    native_gui_ReleaseDC(dc);
    (void)native_settings_SetBrightness(30,0);
    BBK_RETAINED.alarm.time.attr=0;
    (void)native_gui_boot_Delay(1000);
    native_gui_SetInstantPaint(1);
    native_gui_SetInstantPaint(0);
    native_system_WarmRestart();
}

RM_FN(native_format_WindowProc)
int native_format_WindowProc(int window,int message,unsigned wp,unsigned lp)
{
    if(message==0x60){
        paint_format_notice(window);
        unsigned bar=native_gui_CreateWindowEx(BBK_FORMAT_TEXT(progress_class),0,0x08000000u,0,
                                               100,10,90,140,20,(unsigned)window,0);
        FORMAT_BAR=bar;
        (void)native_gui_SendMessage((int)bar,0xf0a0,0,100);
        (void)native_gui_SendMessage((int)FORMAT_BAR,0xf0a1,10,0);
    }else if(message==0x10){
        if((unsigned short)wp==0x1c)confirm_format(window);
        else if((unsigned short)wp==1)(void)native_gui_PostMessage(window,0x66,0,0);
    }else if(message==0x7fd){
        native_gui_Help(window,(unsigned char *)BBK_FORMAT_TEXT(help));
    }else if(message==0xb1){
        paint_format_notice(window);
    }else if(message==0x66){
        (void)native_gui_DestroyControl(FORMAT_BAR);
        (void)native_gui_DestroyMainWindow((unsigned)window);
        (void)native_gui_PostQuitMessage((unsigned)window);
        return 0;
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_format_WindowProc),native_proc4),
               "format main window callback signature");

/* Per-object NOLOAD storage. No implicit reset or clearing. */
__attribute__((used,aligned(4),section(".bss.native_format_ProgressBar")))
__typeof__(native_format_ProgressBar) native_format_ProgressBar;
_Static_assert(sizeof(native_format_ProgressBar)==4,"native_format_ProgressBar extent");
