/* SPDX-License-Identifier: Apache-2.0
 * Complete callback181 + constructor35 + modal wrapper30 original instructions.
 * No numeric code pointer, old callback, message fixture, or seeded output.
 */
#include "native_status_clock.h"

STATUS_CLOCK_FN(native_status_clock_proc)
int native_status_clock_proc(int window,int message,unsigned wp,unsigned lp)
{
    switch(message){
    case 96:
        if(!native_gui_desk_IsTimerInstalled((unsigned)window,12))native_gui_SetTimer((unsigned)window,12,400);
        STATUS_CLOCK_W(0x2380850u)=1;
        native_gui_InvalidateRect((unsigned)window,0,1);
        native_gui_SetCapture((unsigned)window);
        break;
    case 2:case 18:
        if(!STATUS_CLOCK_W(0x2380850u))return 0;
        native_gui_ReleaseCapture();
        native_gui_SendMessage(window,102,0,0);
        break;
    case 177:{
        _Alignas(4) time_settings_rtc_time time;
        _Alignas(4) time_settings_rtc_date date;
        char date_text[32],time_text[32],title[32];
        native_rtc_GetCurrDateTime(&time,&date);
        native_runtime_sprintf(date_text,(const char *)0x21e5a48u,(unsigned)date.year,(unsigned)date.month,(unsigned)date.day);
        unsigned format;
        if(!(STATUS_CLOCK_B(0x3fddu)>>7)){
            unsigned hour=time.hour;
            unsigned display;
            unsigned period_hour=hour;
            if(!hour)display=12;
            else{
                if(hour>12u)display=(unsigned char)(time.hour-12u);
                else display=time.hour;
                period_hour=time.hour;
            }
            format=period_hour>11u?0x21e5a58u:0x21e5a6cu;
            native_runtime_sprintf(time_text,(const char *)format,display,(unsigned)time.minute,(unsigned)time.second);
        }else native_runtime_sprintf(time_text,(const char *)0x21e5a80u,(unsigned)time.hour,(unsigned)time.minute,(unsigned)time.second);
        native_runtime_strcpy((unsigned)title,0x21e5a90u);
        volatile DC *dc=native_gui_BeginPaint((unsigned)window);
        native_gui_PutImageArea((int)dc,0,0,120,80,(unsigned char *)0x21d63ecu);
        unsigned length=native_runtime_strlen((unsigned)title);
        native_gui_TextOutLen((int)dc,(int)(60u-length*4u),10,(const signed char *)title,-1);
        native_gui_TextOutLen((int)dc,20,30,(const signed char *)date_text,-1);
        length=native_runtime_strlen((unsigned)time_text);
        native_gui_TextOutLen((int)dc,(int)(60u-length*4u),50,(const signed char *)time_text,-1);
        native_gui_EndPaint((unsigned)window,dc);
        break;
    }
    case 324:native_gui_InvalidateRect((unsigned)window,0,1);break;
    case 102:
        native_gui_KillTimer((unsigned)window,12);
        STATUS_CLOCK_W(0x2380850u)=0;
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
    out->style=0x08000000u;
    out->exstyle=8;
    out->caption=0x21e5a2cu;
    out->menu=0;
    out->icon=0;
    out->callback=native_status_clock_proc;
    int left=(int)(STATUS_CLOCK_W(0x23806d4u)-120u)/2;
    out->left=left;
    out->top=50;
    out->right=(int)((unsigned)left+120u);
    out->bottom=129;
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
