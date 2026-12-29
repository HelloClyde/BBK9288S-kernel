/* SPDX-License-Identifier: Apache-2.0
 * System notifications, standby loop and alarm routing. */
#include "native_ros_flag_calls.h"
#include "native_format_screen_rom.h"
#include "native_option_images.h"
#include "native_retained_ram.h"
#include "native_power_display_ram.h"
#include "native_key_scan_ram.h"
#include "native_touch_state.h"
#include "native_screen_layout.h"
#include "native_service_ram.h"
#include "native_boot_io.h"
#include "native_battery_state.h"
#include "native_gui_event_power.h"
#include "native_gui_power_media.h"
#include "native_gui_power_key_tone.h"
#include "native_gui_power_key_sampler.h"
#include "native_gui_system_actions.h"
#include "native_gui_connection_mail.h"
#include "native_gui_raw_event.h"
#include "native_input_pixels.h"
#include "native_input_draw.h"
int native_gui_power_BeginAlarm(int);
void native_gui_power_StopAlarmAudio(void);
int native_alarm_GetNewestAlarmInfo(void);
typedef struct native_gui_power_keys6 {unsigned char pressed[6];} native_gui_power_keys6;
_Static_assert(sizeof(native_gui_power_keys6)==6,"original six key bytes");
#define POWER_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define POWER_U8(a) (*(volatile unsigned char*)(a))
#define POWER_U16(a) (*(volatile unsigned short*)(a))
#define POWER_U32(a) (*(volatile unsigned*)(a))

POWER_FN(native_gui_event_backend_67A02)
void native_gui_event_backend_67A02(void)
{
    native_gui_power_RequestKeyTone(30);
    native_gui_event_backend_679F8();
    native_gui_connection_MaskTouchTransition();
    (void)native_ros_clr_flg(BBK_INPUT_FLAGS,0);
    native_gui_event_backend_680B8(5);
    native_gui_event_AcknowledgeTouch();
}

static void clear_saved_keys(void)
{
    for(unsigned i=0;i<BBK_GUI_KEY_COUNT;++i){
        native_gui_live_input.keys[i]=0;
        native_gui_input_previous_keys[i]=0;
    }
}
static int half_difference(unsigned a,unsigned b)
{return(int)(a-b)/2;}

POWER_FN(native_gui_event_backend_680B8)
void native_gui_event_backend_680B8(unsigned raw_mode)
{
    unsigned mode=(unsigned char)raw_mode,event;
    unsigned count=0,repeats=0,signal_keys=0,signal_touch=0,alarm_tone=0;
    unsigned automatic=0,pending_key=0;
    const unsigned char *graphic=0;
    native_gui_power_keys6 keys; /* Original key producer may leave it unwritten. */
    volatile native_addr32 packet; /* Mailbox failure has no invented pointer. */
    native_gui_Sys_ClearRepeatMsg();
    if(mode==5){
        native_power_wait_flags.modal_active=1;
        native_gui_connection_DisableInputInterrupts();
        (void)native_gui_WaitPainted((int)signal_touch);
        native_gui_connection_EnableInputInterrupts();
        (void)native_gui_SaveScreen();
        native_input_ClearCalibrationScreen();
        native_input_DrawCalibrationText((unsigned)half_difference(POWER_U32(BBK_SCREEN_WIDTH_ADDR),96),signal_touch,(const unsigned char*)BBK_FORMAT_TEXT(wake_top));
        native_input_DrawCalibrationText((unsigned)half_difference(POWER_U32(BBK_SCREEN_WIDTH_ADDR),96),20,(const unsigned char*)BBK_FORMAT_TEXT(wake_bottom));
        for(;;){
            event=(unsigned char)native_gui_event_WaitRawEvent(1);
            if(event==1)break;
            if(event==2){
                clear_saved_keys();
                if(native_key_scan_started){
                    (void)native_gui_power_ReadHardwareKeys(&keys);
                    if(keys.pressed[5]){pending_key=1;continue;}
                    automatic=0;pending_key=0;count=0;
                    native_power_wait_flags.repeat_armed=0;
                    (void)native_gui_power_ProcessHardwareKeys(&keys);
                    continue;
                }
                if(pending_key){
                    if(!native_power_wait_flags.repeat_armed){
                        count=0;automatic=1;native_power_wait_flags.repeat_armed=1;
                    }else{
                        count=0;native_power_wait_flags.repeat_armed=0;
                        (void)native_gui_RestoreScreen();native_power_wait_flags.modal_active=0;
                        return;
                    }
                }
            }else if(!event&&automatic){
                if(++count>3){pending_key=0;count=0;automatic=0;native_power_wait_flags.repeat_armed=0;}
            }
            if(BBK_RETAINED.alarm_pending){BBK_RETAINED.alarm_pending=0;mode=6;break;}
            if(POWER_U8(BBK_IO_BOARD_EVENT2)){
                POWER_U8(BBK_IO_BOARD_EVENT2)=0;
                native_gui_event_backend_678C8();
                unsigned state=native_gui_BatteryState;
                if(state==4){mode=1;break;}
                if(state==1){mode=2;break;}
                if(state==2){mode=3;break;}
                mode=0;
            }
            if(POWER_U8(BBK_IO_BOARD_EVENT4)){POWER_U8(BBK_IO_BOARD_EVENT4)=0;mode=4;break;}
            if(POWER_U8(BBK_IO_BOARD_EVENT6))POWER_U8(BBK_IO_BOARD_EVENT6)=0;
        }
        native_gui_event_AcknowledgeTouch();
        (void)native_gui_RestoreScreen();native_power_wait_flags.modal_active=0;
    }
    (void)native_gui_SaveScreen();
    count=0;automatic=0;repeats=0;
    switch(mode){
    case 1:graphic=(const unsigned char*)BBK_OPTION_GRAPHIC(power_mode1);automatic=1;break;
    case 2:graphic=(const unsigned char*)BBK_OPTION_GRAPHIC(power_mode2);automatic=1;break;
    case 3:graphic=(const unsigned char*)BBK_OPTION_GRAPHIC(power_mode3);automatic=1;break;
    case 4:graphic=(const unsigned char*)BBK_OPTION_GRAPHIC(power_mode4);automatic=1;break;
    case 6:
        automatic=1;count=0;graphic=0;POWER_U8(BBK_IO_BOARD_EVENT2)=0;
        if((unsigned char)native_gui_power_BeginAlarm(-1)!=1){
            (void)native_alarm_GetNewestAlarmInfo();(void)native_gui_RestoreScreen();return;
        }
        if(!(unsigned char)native_gui_power_AlarmPending())alarm_tone=1;
        else mode=6;
        break;
    case 7:
        graphic=(const unsigned char*)BBK_OPTION_GRAPHIC(power_mode7);
        native_gui_connection_ReceiveNotice(&packet);
        break;
    case 8:
        automatic=1;count=0;graphic=0;alarm_tone=1;
        (void)native_gui_power_BeginAlarm(0);break;
    default:return;
    }
    if(!graphic)goto wait_event;
draw_graphic:
    {
        unsigned width=*(volatile const unsigned short*)(graphic+8);
        native_gui_PowerGraphic.x=(unsigned char)half_difference(POWER_U32(BBK_SCREEN_WIDTH_ADDR),width);
        unsigned height=*(volatile const unsigned short*)(graphic+10);
        native_gui_PowerGraphic.y=(unsigned char)half_difference(POWER_U32(BBK_SCREEN_HEIGHT_ADDR),height);
        native_gui_PowerGraphic.width=*(volatile const unsigned char*)(graphic+8);
        unsigned draw_height=*(volatile const unsigned char*)(graphic+10);
        native_gui_PowerGraphic.height=(unsigned char)draw_height;
        int x=native_gui_PowerGraphic.x;
        int y=native_gui_PowerGraphic.y;
        int draw_width=native_gui_PowerGraphic.width;
        unsigned offset=*(volatile const unsigned short*)graphic;
        const unsigned char *pixels=graphic+offset;
        volatile unsigned char *destination=(volatile unsigned char*)POWER_U32(BBK_LCD_SHADOW_ADDR);
        (void)native_input_BlitCalibrationBox(destination,x,y,draw_width,(int)draw_height,pixels);
    }
wait_event:
    event=(unsigned char)native_gui_event_WaitRawEvent(1);
    if(POWER_U8(BBK_IO_BOARD_EVENT2)&&mode==6){
        POWER_U8(BBK_IO_BOARD_EVENT2)=0;
        native_gui_event_backend_678C8();
        unsigned state=native_gui_BatteryState;
        if(state==4||state==1||state==2){
            native_gui_power_StopAlarmAudio();(void)native_alarm_GetNewestAlarmInfo();
            (void)native_gui_RestoreScreen();(void)native_gui_SaveScreen();
            count=0;automatic=0;repeats=0;
            state=native_gui_BatteryState; /* Original explicitly reloads it. */
            if(state==4){graphic=(const unsigned char*)BBK_OPTION_GRAPHIC(power_mode1);mode=1;}
            else if(state==1){graphic=(const unsigned char*)BBK_OPTION_GRAPHIC(power_mode2);mode=2;}
            else if(state==2){graphic=(const unsigned char*)BBK_OPTION_GRAPHIC(power_mode3);mode=3;}
            else goto draw_graphic; /* Original unsafe domain, no NULL repair. */
            automatic=1;goto draw_graphic;
        }
    }
    {
        /* 02068466..02068480: the delay slot clears R6 on both paths.
         * Only event 1 falls through to reload it, then mode 7 masks it out. */
        if(event==1 && mode!=7u){
            if(native_input_TouchPacket.state==3){signal_touch=1;native_gui_event_AcknowledgeTouch();goto wait_event;}
            signal_touch=0;goto finish;
        }
    }
    if(event==2&&mode!=7){
        clear_saved_keys();signal_keys=1;
        if(!native_key_scan_started)goto wait_event;
        signal_keys=0;goto finish;
    }
    if(event||!automatic)goto wait_event;
    ++count;
    if(mode==6||mode==8){
        if(count>159)goto finish;
        if(!alarm_tone||(count&1u))goto wait_event;
        native_gui_power_RequestKeyTone(30);goto wait_event;
    }
    if(count&1u)goto wait_event;
    native_gui_power_RequestKeyTone(30);
    if(++repeats<=8)goto wait_event;
    /* At 02068540 the old call consumed R6=30 left by the tone call.
     * This provider is the power boundary 0200867C under its legacy alias. */
    if(mode==4||mode==1)native_launcher_backend_audio(30);
finish:
    (void)native_gui_RestoreScreen();
    if(mode==6){native_gui_power_StopAlarmAudio();(void)native_alarm_GetNewestAlarmInfo();}
    if(signal_keys)(void)native_ros_iset_flg(BBK_INPUT_FLAGS,BBK_INPUT_KEY);
    if(signal_touch)(void)native_ros_iset_flg(BBK_INPUT_FLAGS,BBK_INPUT_PEN);
}

__attribute__((used,aligned(4),section(".bss.native_gui_PowerGraphic")))
__typeof__(native_gui_PowerGraphic) native_gui_PowerGraphic;
_Static_assert(sizeof(native_gui_PowerGraphic)==4,"gui_PowerGraphic extent");

__attribute__((used,aligned(2),section(".bss.native_power_wait_flags")))
__typeof__(native_power_wait_flags) native_power_wait_flags;
_Static_assert(sizeof(native_power_wait_flags)==2,"native_power_wait_flags extent");

__attribute__((used,aligned(4),section(".bss.native_status_power_display")))
__typeof__(native_status_power_display) native_status_power_display;
_Static_assert(sizeof(native_status_power_display)==20,"native_status_power_display extent");

__attribute__((used,aligned(4),section(".bss.native_status_lighting")))
__typeof__(native_status_lighting) native_status_lighting;
_Static_assert(sizeof(native_status_lighting)==12,"native_status_lighting extent");

__attribute__((used,aligned(2),section(".bss.native_status_usb_panel_open")))
__typeof__(native_status_usb_panel_open) native_status_usb_panel_open;
_Static_assert(sizeof(native_status_usb_panel_open)==2,"native_status_usb_panel_open extent");

__attribute__((used,aligned(2),section(".bss.native_status_alt_display")))
__typeof__(native_status_alt_display) native_status_alt_display;
_Static_assert(sizeof(native_status_alt_display)==2,"native_status_alt_display extent");
