/* SPDX-License-Identifier: Apache-2.0
 * Factory diagnostic windows. These preserve the original message filters
 * and resources without exposing any new UI entry. */
#include "native_gui_message_calls.h"
#include "native_gui_text_calls.h"
#include "native_diagnostic_rom.h"
#include "native_file_windows.h"
#include "native_power_registers.h"
#include "native_diagnostic_ram.h"
#include "native_service_ram.h"
#include "native_launcher.h"
#include "native_recovered_calls.h"
#include "native_runtime_soft.h"
#include "runtime_format_abi.h"
extern volatile int native_gui_screen_width,native_gui_screen_height;
int native_system_GetBuildStamp(char *);
void native_gui_event_backend_678C8(void);
unsigned native_gui_MoveWindow(int,int,int,int,int,unsigned);
int native_dictionary_SetDesktopLayout(unsigned);

static __attribute__((always_inline)) inline void draw_register(int dc,int y,char *text,
                                                                unsigned format,unsigned port)
{
    (void)native_runtime_sprintf(text,(const char *)format,(unsigned)L_B(port));
    (void)native_gui_TextOutLen(dc,0,y,(const signed char *)text,-1);
}
LAUNCH_FN(native_diagnostic_WindowProc)
int native_diagnostic_WindowProc(int window,int message,unsigned wp,unsigned lp)
{
    if(message==0x144){
        native_gui_event_backend_678C8();
        sf_u64 value=native_soft_int_to_double((int)native_gui_BatteryReading);
        /* Deliberate second read, as in the original signed correction. */
        if((int)native_gui_BatteryReading<0)value=native_soft_double_add(value,0x41f0000000000000ull);
        value=native_soft_double_mul(value,0x400a666666666666ull);
        value=native_soft_double_mul(value,0x4059000000000000ull);
        (void)native_soft_double_to_float(value);
    }else if(message==0xb1){
        char text[32];
        volatile DC *dc=native_gui_GetClientDC(window);
        (void)native_system_GetBuildStamp(text);
        (void)native_gui_TextOutLen((int)dc,0,54,(const signed char *)text,-1);
        draw_register((int)dc,72,text,BBK_DIAG_TEXT(interrupt_enable),C33_REG_ADDR(C33_INTERRUPT.enable[7]));
        draw_register((int)dc,90,text,BBK_DIAG_TEXT(rtc_counter),C33_REG_ADDR(C33_RTC.counter_control));
        draw_register((int)dc,108,text,BBK_DIAG_TEXT(rtc_alarm),C33_REG_ADDR(C33_RTC.alarm_control));
        draw_register((int)dc,126,text,BBK_DIAG_TEXT(alarm_minute),C33_REG_ADDR(C33_RTC.alarm_minute));
        draw_register((int)dc,144,text,BBK_DIAG_TEXT(alarm_hour),C33_REG_ADDR(C33_RTC.alarm_hour));
        native_gui_ReleaseDC(dc);
    }else if(message==0x7fd){
        native_gui_Help(window,(unsigned char *)BBK_DIAG_TEXT(help));
    }else if(message==0x10){
        (void)native_gui_PostMessage(window,0x66,0,0);
    }else if(message==0x66){
        (void)native_gui_MessageBox(window,(const signed char *)BBK_DIAG_TEXT(confirm_exit),
                                    (const signed char *)BBK_DIAG_TEXT(notice),0x100000u);
        (void)native_gui_DestroyMainWindow(window);
        (void)native_gui_PostQuitMessage(window);
        return 0;
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}

static __attribute__((always_inline)) inline void create_fields(volatile native_gui_main_create *create,
    unsigned style,unsigned exstyle,unsigned caption,native_proc4 callback,int width,int height)
{
    create->style=style;
    create->exstyle=exstyle;
    create->caption=caption;
    create->menu=0;
    create->icon=0;
    create->callback=callback;
    create->left=0;
    create->top=0;
    create->right=width?width:native_gui_screen_width;
    create->bottom=height?height:native_gui_screen_height;
    create->background=native_gui_GetSysPixelIndex(15);
    create->additional_data=0;
    create->host=0;
}

LAUNCH_FN(native_diagnostic_Build)
void native_diagnostic_Build(volatile native_gui_main_create *create)
{
    create_fields(create,0x28000000u,0,BBK_DIAG_TEXT(title),native_diagnostic_WindowProc,159,219);
}

LAUNCH_FN(native_diagnostic_BuildFull)
void native_diagnostic_BuildFull(volatile native_gui_main_create *create)
{
    create_fields(create,0x28000000u,0,BBK_DIAG_TEXT(title),native_diagnostic_WindowProc,160,220);
}

LAUNCH_FN(native_diagnostic_RunFull)
int native_diagnostic_RunFull(void)
{
    native_gui_main_create create;
    native_message message;
    DIAG_VIEW.full=1;
    native_diagnostic_BuildFull(&create);
    unsigned window=native_gui_CreateMainWindow(&create);
    if(window==(unsigned)-1)return -1;
    while(native_gui_GetMessage(&message,0)){
        (void)native_gui_TranslateMessage(&message);
        (void)native_gui_DispatchMessage(&message);
    }
    native_gui_MainWindowCleanup(window);
    return 0;
}

LAUNCH_FN(native_diagnostic_RotateProc)
int native_diagnostic_RotateProc(int window,int message,unsigned wp,unsigned lp)
{
    if(message==1){
        unsigned layout=FD_WINDOWS.keyboard_layout^1u;
        FD_WINDOWS.keyboard_layout=layout;
        (void)native_dictionary_SetDesktopLayout(layout!=0);
        int height=native_gui_screen_height;
        (void)native_gui_MoveWindow(window,0,0,native_gui_screen_width,height,1);
        (void)native_gui_MessageBox(window,(const signed char *)BBK_DIAG_TEXT(ok),0,0);
    }else if(message==0xb1){
        volatile DC *dc=native_gui_BeginPaint(window);
        (void)native_gui_TextOutLen((int)dc,10,10,(const signed char *)BBK_DIAG_TEXT(rotate_button),-1);
        native_gui_EndPaint(window,dc);
    }else if(message==0x10 || message==0x66){
        (void)native_gui_DestroyMainWindow(window);
        (void)native_gui_PostQuitMessage(window);
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}

LAUNCH_FN(native_diagnostic_BuildRotate)
void native_diagnostic_BuildRotate(volatile native_gui_main_create *create)
{
    create_fields(create,0x28400000u,0,BBK_DIAG_TEXT(rotate_title),native_diagnostic_RotateProc,0,0);
}

LAUNCH_FN(native_diagnostic_RunRotate)
int native_diagnostic_RunRotate(void)
{
    native_gui_main_create create;
    native_message message;
    native_diagnostic_BuildRotate(&create);
    native_launcher_visibility(0,0);
    unsigned window=native_gui_CreateMainWindow(&create);
    if(window==(unsigned)-1)return -1;
    while(native_gui_GetMessage(&message,window)){
        (void)native_gui_TranslateMessage(&message);
        (void)native_gui_DispatchMessage(&message);
    }
    native_gui_MainWindowCleanup(window);
    native_launcher_visibility(1,1);
    return 0;
}

LAUNCH_FN(native_diagnostic_HeapProc)
int native_diagnostic_HeapProc(int window,int message,unsigned wp,unsigned lp)
{
    if(message!=0x66)return native_gui_DefaultMainWinProc(window,message,wp,lp);
    (void)native_gui_DestroyMainWindow(window);
    (void)native_gui_PostQuitMessage(window);
    return 0;
}

LAUNCH_FN(native_diagnostic_BuildHeap)
void native_diagnostic_BuildHeap(volatile native_gui_main_create *create)
{
    create_fields(create,0x28000000u,8,BBK_DIAG_TEXT(heap_title),native_diagnostic_HeapProc,160,220);
}
