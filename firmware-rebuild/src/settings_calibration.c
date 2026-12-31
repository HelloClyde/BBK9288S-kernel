#include "native_option_images.h"
#include "native_preferences_rom.h"
#include "native_settings_windows.h"
#include "native_launcher_selection.h"
#include "native_power_display_ram.h"
#include "native_touch_state.h"
#include "native_options_ram.h"
/* SPDX-License-Identifier: Apache-2.0
 * Stock settings calibration window. Touch-down latches a press. Only
 * the matching release samples an untransformed pair from the controller. */
#include "native_launcher.h"
#include "native_input_calibration.h"
#include "native_recovered_calls.h"
extern volatile int native_gui_screen_width,native_gui_screen_height;
void native_launcher_backlight_notify(unsigned);
#include "native_resource_timers.h"
unsigned native_gui_TranslateMessage(native_message *);
void native_rtc_EnableAlarmTime(void);
void native_rtc_DisableAlarmTime(void);
int native_gui_TextOutLen(int,int,int,const signed char *,int);

#define ACTIVE BBK_OPTIONS_RAM.calibration_active
#define ACCEPTED BBK_OPTIONS_RAM.calibration_accepted
#define STAGE BBK_OPTIONS_RAM.stage
#define TARGETS CALIBRATION_POINTS.targets
#define SAMPLES CALIBRATION_POINTS.samples
#define CURRENT (&CALIBRATION_CURSOR.current)
#define LAST (&CALIBRATION_CURSOR.previous)
#define RAW16_AT(a) (*(volatile unsigned short *)(a))

LAUNCH_FN(native_input_CaptureRawTouch)
void native_input_CaptureRawTouch(volatile native_input_sample *out)
{
    out->x=TOUCH_FIXED_TouchPacket.raw.x;
    out->y=TOUCH_FIXED_TouchPacket.raw.y;
}

static __attribute__((always_inline)) inline unsigned scaled(int dimension,sf_u64 scale)
{
    sf_u64 value=native_soft_int_to_double(dimension);
    return native_soft_double_to_int(native_soft_double_mul(value,scale));
}
static __attribute__((always_inline)) inline void copy_point(volatile native_input_sample *target,
                                                            const volatile native_input_sample *src)
{
    unsigned short x=src->x;
    unsigned short y=src->y;
    target->x=x;
    target->y=y;
}
static __attribute__((always_inline)) inline void draw_target(int dc,const volatile native_input_sample *point,
                                                             unsigned bitmap)
{
    int x=point->x;
    int y=point->y;
    native_gui_PutImageArea(dc,x-13,y-13,15,15,(unsigned char *)bitmap);
}

LAUNCH_FN(native_settings_CalibrationProc)
int native_settings_CalibrationProc(int window,int message,unsigned wp,unsigned lp)
{
    if(message==0x60){
        TARGETS[0].x=scaled(native_gui_screen_width,0x3fb999999999999aull);
        TARGETS[0].y=scaled(native_gui_screen_height,0x3fb999999999999aull);
        TARGETS[1].x=scaled(native_gui_screen_width,0x3fe0000000000000ull);
        TARGETS[1].y=scaled(native_gui_screen_height,0x3fe0000000000000ull);
        TARGETS[2].x=scaled(native_gui_screen_width,0x3feccccccccccccdull);
        TARGETS[2].y=scaled(native_gui_screen_height,0x3feccccccccccccdull);
        copy_point(CURRENT,TARGETS);
        copy_point(LAST,CURRENT);
        native_rtc_DisableAlarmTime();
    }else if(message==0x10){
        native_launcher_backlight_notify(native_status_lighting.backlight.word==0);
    }else if(message==1){
        ACTIVE=1;
    }else if(message==2){
        if(!ACTIVE)return 0;
        ACTIVE=0;
        unsigned stage=STAGE;
        if(stage==0)native_input_CaptureRawTouch(SAMPLES);
        else if(stage==1)native_input_CaptureRawTouch(SAMPLES+2);
        else if(stage==2){
            native_input_CaptureRawTouch(SAMPLES+1);
            if((unsigned char)native_input_ComputeCalibration(SAMPLES))ACCEPTED=1;
        }
        unsigned char next=(unsigned char)(STAGE+1u);
        STAGE=next;
        if(next==3){
            unsigned accepted=ACCEPTED;
            if(accepted)(void)native_gui_SendMessage(window,0x66,0,0);
            STAGE=0;
            ACCEPTED=0;
            if(accepted)return native_gui_DefaultMainWinProc(window,message,wp,lp);
        }
        (void)native_gui_InvalidateRect(window,0,1);
    }else if(message==0xb1){
        volatile DC *dc=native_gui_BeginPaint(window);
        (void)native_gui_TextOutLen((int)dc,56,60,(const signed char *)BBK_PREF_TEXT(tap),-1);
        (void)native_gui_TextOutLen((int)dc,32,80,(const signed char *)BBK_PREF_TEXT(crosshair),-1);
        unsigned stage=STAGE;
        if(stage<=2){
            copy_point(CURRENT,TARGETS+(stage==1?2:stage==2?1:0));
            draw_target((int)dc,LAST,BBK_OPTION_GRAPHIC(calibration_last));
            draw_target((int)dc,CURRENT,BBK_OPTION_GRAPHIC(calibration_current));
            copy_point(LAST,CURRENT);
        }
        native_gui_EndPaint(window,dc);
    }else if(message==0x66){
        STAGE=0;
        native_rtc_EnableAlarmTime();
        (void)native_gui_DestroyMainWindow(window);
        (void)native_gui_PostQuitMessage(window);
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}

LAUNCH_FN(native_settings_BuildCalibration)
void native_settings_BuildCalibration(volatile native_gui_main_create *create,unsigned host)
{
    create->style=0x08000000u;
    create->exstyle=0;
    create->caption=BBK_PREF_TEXT(calibrate_caption);
    create->menu=0;
    create->icon=0;
    create->callback=native_settings_CalibrationProc;
    create->left=0;
    create->top=0;
    create->right=native_gui_screen_width;
    create->bottom=native_gui_screen_height;
    create->background=native_gui_GetSysPixelIndex(15);
    create->additional_data=0;
    create->host=host;
}

LAUNCH_FN(native_settings_RunCalibration)
int native_settings_RunCalibration(unsigned host)
{
    native_message msg;
    native_gui_main_create create;
    native_launcher_visibility(0,0);
    native_resource_SetStandbyEnabled(0);
    native_settings_BuildCalibration(&create,host);
    unsigned window=native_gui_CreateMainWindow(&create);
    native_launcher_settings_window=window;
    if(window==(unsigned)-1)return -1;
    while(native_gui_GetMessage(&msg,window)){
        (void)native_gui_TranslateMessage(&msg);
        (void)native_gui_DispatchMessage(&msg);
    }
    (void)native_gui_ThrowAwayMessages(window);
    native_gui_MainWindowCleanup(window);
    native_launcher_visibility(1,0);
    native_resource_SetStandbyEnabled(1);
    (void)native_gui_SetActiveWindow(native_gui_desk_FirstVisible());
    return 0;
}

__attribute__((used,aligned(4),section(".bss.native_calibration_cursor")))
volatile struct CalibrationCursor native_calibration_cursor;

__attribute__((used,aligned(4),section(".bss.native_calibration_points")))
volatile struct CalibrationPoints native_calibration_points;
