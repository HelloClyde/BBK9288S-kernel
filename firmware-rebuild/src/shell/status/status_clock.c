/* SPDX-License-Identifier: Apache-2.0
 * Complete callback181 + constructor35 + modal wrapper30 original instructions.
 * No numeric code pointer, old callback, message fixture, or seeded output.
 */
#include "native_shell_resources.h"
#include "native_retained_ram.h"
#include "native_screen_layout.h"
#include "native_launcher_resources.h"
#include "native_status_clock.h"
#include "native_gui_control_messages.h"
#include "native_desktop_messages.h"

/* All 30 bytes of a row are packed four pixels per byte. The constructor
 * uses the full width as its right edge delta and height-1 at the bottom. */
enum NativeClockPopup {
    CLOCK_POPUP_TOP = 50,
    CLOCK_POPUP_WIDTH = sizeof(((struct GuiBank_shell_images*)0)->clock_popup.rows[0])*4,
    CLOCK_POPUP_HEIGHT = sizeof(((struct GuiBank_shell_images*)0)->clock_popup.rows)/
                         sizeof(((struct GuiBank_shell_images*)0)->clock_popup.rows[0]),
    CLOCK_POPUP_TOPMOST = 8,
    CLOCK_POPUP_TIMER = 12,
    CLOCK_POPUP_INTERVAL = 400
};
_Static_assert(CLOCK_POPUP_WIDTH==120 && CLOCK_POPUP_HEIGHT==80, "clock popup bitmap");

/* strlen counts bytes. Each byte advances the clock text by eight pixels.
 * The factory uses a word-sized subtraction even for long captions. */
static inline int clock_text_left(unsigned bytes)
{
    return (int)(CLOCK_POPUP_WIDTH/2u-bytes*4u);
}

__attribute__((used,aligned(4),section(".bss.native_status_clock_armed")))
volatile unsigned native_status_clock_armed;
STATUS_CLOCK_FN(native_status_clock_proc)
int native_status_clock_proc(int window,int message,unsigned wp,unsigned lp)
{
    switch(message){
    case BBK_MSG_CREATE:
        if(!native_gui_desk_IsTimerInstalled((unsigned)window,CLOCK_POPUP_TIMER))native_gui_SetTimer((unsigned)window,CLOCK_POPUP_TIMER,CLOCK_POPUP_INTERVAL);
        native_status_clock_armed=1;
        native_gui_InvalidateRect((unsigned)window,0,1);
        native_gui_SetCapture((unsigned)window);
        break;
    case BBK_MSG_LBUTTONUP:case BBK_MSG_KEYUP:
        if(!native_status_clock_armed)return 0;
        native_gui_ReleaseCapture();
        native_gui_SendMessage(window,BBK_MSG_CLOSE,0,0);
        break;
    case BBK_MSG_PAINT:{
        _Alignas(4) time_settings_rtc_time time;
        _Alignas(4) time_settings_rtc_date date;
        char date_text[32],time_text[32],title[32];
        native_rtc_GetCurrDateTime(&time,&date);
        native_runtime_sprintf(date_text,(const char *)START_TEXT(date),(unsigned)date.year,(unsigned)date.month,(unsigned)date.day);
        unsigned format;
        if(!(BBK_RETAINED.clock_format>>7)){
            unsigned hour=time.hour;
            unsigned display;
            unsigned period_hour=hour;
            if(!hour)display=12;
            else{
                if(hour>12u)display=(unsigned char)(time.hour-12u);
                else display=time.hour;
                period_hour=time.hour;
            }
            format=period_hour>11u?START_TEXT(pm):START_TEXT(am);
            native_runtime_sprintf(time_text,(const char *)format,display,(unsigned)time.minute,(unsigned)time.second);
        }else native_runtime_sprintf(time_text,(const char *)START_TEXT(time),(unsigned)time.hour,(unsigned)time.minute,(unsigned)time.second);
        native_runtime_strcpy((unsigned)title,START_TEXT(model));
        volatile DC *dc=native_gui_BeginPaint((unsigned)window);
        native_gui_PutImageArea((int)dc,0,0,CLOCK_POPUP_WIDTH,CLOCK_POPUP_HEIGHT,(unsigned char *)BBK_SHELL_IMAGE(clock_popup));
        unsigned length=native_runtime_strlen((unsigned)title);
        native_gui_TextOutLen((int)dc,clock_text_left(length),10,(const signed char *)title,-1);
        native_gui_TextOutLen((int)dc,20,30,(const signed char *)date_text,-1);
        length=native_runtime_strlen((unsigned)time_text);
        native_gui_TextOutLen((int)dc,clock_text_left(length),50,(const signed char *)time_text,-1);
        native_gui_EndPaint((unsigned)window,dc);
        break;
    }
    case DESK_MSG_TIMER:native_gui_InvalidateRect((unsigned)window,0,1);break;
    case BBK_MSG_CLOSE:
        native_gui_KillTimer((unsigned)window,CLOCK_POPUP_TIMER);
        native_status_clock_armed=0;
        native_gui_DestroyMainWindow((unsigned)window);
        native_gui_PostQuitMessage((unsigned)window);
        return 0;
    default:break;
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}

STATUS_CLOCK_FN(native_status_clock_create)
void native_status_clock_create(volatile native_gui_main_create *out,unsigned host)
{
    out->style=BBK_WS_VISIBLE;
    out->exstyle=CLOCK_POPUP_TOPMOST;
    out->caption=START_TEXT(empty);
    out->menu=0;
    out->icon=0;
    out->callback=native_status_clock_proc;
    int left=(int)(STATUS_CLOCK_W(BBK_SCREEN_WIDTH_ADDR)-CLOCK_POPUP_WIDTH)/2;
    out->left=left;
    out->top=CLOCK_POPUP_TOP;
    out->right=(int)((unsigned)left+CLOCK_POPUP_WIDTH);
    out->bottom=CLOCK_POPUP_TOP+CLOCK_POPUP_HEIGHT-1;
    out->background=native_gui_GetSysPixelIndex(15);
    out->additional_data=0;
    out->host=host;
}

STATUS_CLOCK_FN(native_status_backend_42C30)
int native_status_backend_42C30(unsigned host)
{
    native_gui_main_create create;
    native_message message;
    native_status_clock_create(&create,host);
    unsigned window=native_gui_CreateMainWindow(&create);
    if(window==~0u)return -1;
    while(native_gui_GetMessage(&message,window)){
        native_gui_TranslateMessage(&message);
        native_gui_DispatchMessage(&message);
    }
    native_gui_ThrowAwayMessages(window);
    native_gui_MainWindowCleanup(window);
    return 0;
}
