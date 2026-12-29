/* SPDX-License-Identifier: Apache-2.0
 * GUI task 0203863e..02038968 and its format callback 02038968..02038996.
 * No user-media test harness is installed. Preserve even the factory -2
 * automatic format path and its second mount attempt.
 */
#include "native_gui_core_resources.h"
#include "native_retained_ram.h"
#include "native_power_registers.h"
#include "native_screen_layout.h"
#include "native_battery_state.h"
#include "native_settings_record.h"
#include "native_gui_boot.h"
#include "native_fs_format_contract.h"
#include "native_gui_connection.h"
#include "native_input_draw.h"
#include "native_input_pixels.h"
#include "native_gui_messagebox_api.h"
#include "gui_event_internal.h"
#include "physical_read_cpu.h"
#include "runtime_format_abi.h"

unsigned native_gui_fb2_InitializeBuffers(void);
void native_launcher_gui_gate_open(void);
unsigned native_settings_LoadSettings(void);
void native_gui_FileDlgInit(void);
int native_gui_SetDesktopRect(int,int,int,int);
unsigned native_gui_EmptyMessages(int);
unsigned native_settings_RegisterSlider(void);
void native_settings_UnregisterSlider(void);
int native_alarm_GetNewestAlarmInfo(void);

BOOT_FN(native_gui_boot_FormatProgress)
int native_gui_boot_FormatProgress(int progress)
{
    char text[12];
    native_runtime_sprintf(text,(const char *)GUI_STARTUP_TEXT(percent),progress);
    native_input_DrawCalibrationText(104,40,(const unsigned char *)text);
    return 1;
}

_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_boot_FormatProgress),
                                            ft_progress_callback),
               "startup progress must use the FS callback ABI");

static inline void boot_line(unsigned y,unsigned address)
{
    native_input_DrawCalibrationText(0,y,(const unsigned char *)address);
}
static __attribute__((always_inline)) inline void boot_filesystem(void)
{
    if(native_fs_init()!=-2)return;
    native_input_ClearCalibrationScreen();
    boot_line(0,GUI_STARTUP_TEXT(fs_init));
    boot_line(20,GUI_STARTUP_TEXT(fs_failure));
    boot_line(40,GUI_STARTUP_TEXT(format_start));
    native_fs_format((const char *)GUI_STARTUP_TEXT(model),native_gui_boot_FormatProgress);
    native_gui_boot_Delay(500);
    boot_line(40,GUI_STARTUP_TEXT(format_done));
    if(native_fs_init()!=-2)return;
    boot_line(0,GUI_STARTUP_TEXT(fs_corrupt));
    boot_line(20,GUI_STARTUP_TEXT(poweroff));
    boot_line(40,GUI_STARTUP_TEXT(spaces));
    if(BBK_RETAINED.boot_marker==0x55u)BBK_RETAINED.restart_flag=0x55u;
    native_launcher_backend_audio(0);
}

BOOT_FN(native_gui_task)
int native_gui_task(int start_code)
{
    (void)start_code;
    BOOT_W(BBK_LCD_MODE_ADDR)=0;
    BOOT_W(BBK_SCREEN_WIDTH_ADDR)=BBK_LCD_COLUMNS;
    BOOT_W(BBK_SCREEN_HEIGHT_ADDR)=BBK_LCD_ROWS;
    physical_atomic_clear(C33_REG_ADDR(C33_PORTS.pins[0]),2);
    BBK_IO_SELECTORS[0]&=0xcfu;
    physical_atomic_set(C33_REG_ADDR(C33_PORTS.pins[2]),2);
    physical_atomic_clear(C33_REG_ADDR(C33_PORTS.pins[1]),2);
    native_gui_connection_MaskTouchTransition();
    native_gui_power_RequestKeyTone(30);
    native_gui_fb2_InitializeBuffers();
    native_gui_boot_ReadMarker();
    (void)BBK_RETAINED.boot_marker;
    if(BBK_RETAINED.boot_marker!=0xaau){
        BBK_RETAINED.clock_format=0xc0;
        BBK_RETAINED.ime.low=0;
    }
    native_gui_boot_ReadMarker();
    native_gui_boot_ConfigureTimer();
    native_gui_boot_InitFlags();
    native_gui_lifecycle_InputTouchReset();
    native_backlight_init();
    native_gui_boot_ReadMarker();
    native_gui_boot_BatteryLimits();
    native_gui_boot_ReadMarker();
    native_gui_event_backend_678C8();
    unsigned reason=native_gui_BatteryState;
    if(reason==1){
        native_input_ClearCalibrationScreen();
        native_gui_event_backend_680B8(2);
    }else if(reason==4){
        (void)BBK_RETAINED.boot_marker;
        if(BBK_RETAINED.boot_marker==0x55u)BBK_RETAINED.restart_flag=0x55u;
        native_input_ClearCalibrationScreen();
        native_gui_event_backend_680B8(1);
        native_launcher_backend_audio(0);
    }
    native_gui_boot_ReadMarker();
    boot_filesystem();
    native_gui_boot_ReadMarker();
    if(native_gui_InitGUI()!=0){
        native_runtime_printf((const char *)GUI_STARTUP_TEXT(gui_init));
        return -1;
    }
    native_gui_boot_ReadMarker();
    native_launcher_gui_gate_open();
    native_settings_LoadSettings();
    native_gui_boot_ReadMarker();
    native_gui_boot_InitRTC();
    unsigned temporary=NATIVE_SETTINGS_AT.key_tone==0;
    if(temporary)NATIVE_SETTINGS_AT.key_tone=1;
    native_gui_boot_InitTouch();
    if(temporary)NATIVE_SETTINGS_AT.key_tone=0;
    native_gui_boot_ReadMarker();
    native_gui_FileDlgInit();
    native_gui_boot_ReadMarker();
    native_gui_boot_ClearAlarmRecords();
    native_gui_boot_ReadMarker();
    unsigned width=BOOT_W(BBK_SCREEN_WIDTH_ADDR);
    unsigned height=BOOT_W(BBK_SCREEN_HEIGHT_ADDR);
    native_gui_SetDesktopRect(0,0,(int)width,(int)height);
    native_gui_EmptyMessages(0);
    native_gui_boot_ReadMarker();
    native_gui_boot_RegisterDictView();
    native_settings_RegisterSlider();
    native_gui_boot_ReadMarker();
    if(BBK_RETAINED.alarm_pending){
        (void)BBK_RETAINED.alarm.time.hour;
        (void)BBK_RETAINED.alarm.time.minute;
        (void)BBK_RETAINED.alarm.time.dayfrom1900;
        (void)BBK_RETAINED.alarm.time.attr;
        BBK_RETAINED.alarm_pending=0;
        native_input_ClearCalibrationScreen();
        native_gui_event_backend_680B8(6);
    }else{
        native_alarm_GetNewestAlarmInfo();
    }
    native_gui_boot_ReadMarker();
    native_gui_boot_ReadMarker();
    if(native_gui_boot_UserLogin()==-1){
        native_gui_MessageBox(0,(const signed char *)GUI_STARTUP_TEXT(login),(const signed char *)GUI_STARTUP_TEXT(notice),0x100000u);
        native_launcher_backend_audio(1);
    }
    native_gui_boot_ReadMarker();
    native_gui_boot_CreateStart();
    native_gui_boot_ReadMarker();
    native_gui_boot_LauncherLoop();
    native_gui_TerminateGUI();
    native_settings_UnregisterSlider();
    return 0;
}
