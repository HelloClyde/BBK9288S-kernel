/* SPDX-License-Identifier: Apache-2.0 */
#include "time_settings_abi.h"
TS_FN(native_time_BuildWindow)
void native_time_BuildWindow(volatile native_gui_main_create *c,native_proc4 proc,unsigned caption,unsigned icon,unsigned data)
{
    c->style=0x28000000;c->exstyle=0;c->caption=caption;c->menu=0;c->icon=icon;c->callback=proc;
    c->left=0;c->top=0;c->right=159;c->bottom=219;
    c->background=native_gui_GetSysPixelIndex(15);c->additional_data=data;c->host=0;
}
TS_FN(native_time_FormatWindowProc)
int native_time_FormatWindowProc(int sdk_window,int sdk_message,unsigned wparam,unsigned lparam){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    unsigned low=wparam&65535u,notify=wparam>>16;
    if(message==96){
        TS_LIST=native_gui_CreateWindowEx(0x2230f5c,0,0x08188001,0,10005,0,0,160,200,window,0);
        for(unsigned i=0;i<=20;++i)native_gui_SendMessage(TS_LIST,0xf180,0,0x222fa7c+i*36u);
        native_gui_SendMessage(TS_LIST,0xf19e,TS_FORMAT&63u,0);
        native_gui_SetFocus(TS_LIST);
    }else if((message==16 && low==1) || (message==288 && low==10005 && notify==7)){
        native_gui_SendMessage(window,102,0,0);
    }else if(message==2045){
        time_backend_Help((int)window,(unsigned char*)0x222ffa4);
    }else if(message==102){
        unsigned selection=(unsigned)native_gui_SendMessage(TS_LIST,0xf19f,0,0);
        TS_FORMAT=(unsigned char)((TS_FORMAT&192u)+selection);
        native_gui_DestroyControl(TS_LIST);native_gui_DestroyMainWindow(window);native_gui_PostQuitMessage(window);
        return 0;
    }
    return (unsigned)native_gui_DefaultMainWinProc(window,message,wparam,lparam);
}
TS_FN(native_time_RunFormatPicker)
int native_time_RunFormatPicker(void)
{
    unsigned old=TS_FORMAT&63u;TS.key_hover=255;
    native_gui_main_create create;native_message msg;
    native_time_BuildWindow(&create,native_time_FormatWindowProc,0x2230fa0,0,0);
    unsigned window=native_gui_CreateMainWindow(&create);
    if(window==~0u)return -1;
    native_launcher_visibility(1,0);native_gui_SetActiveWindow(window);
    while(native_gui_GetMessage(&msg,window)){native_gui_TranslateMessage(&msg);native_gui_DispatchMessage(&msg);}
    native_gui_MainWindowCleanup(window);
    int before=*(const volatile int*)(0x222fa9cu+old*36u);
    int after=*(const volatile int*)(0x222fa9cu+(TS_FORMAT&63u)*36u);
    int ok=native_time_AdjustTimezone(before,after,TS_FORMAT>>7,&TS.ampm,&TS.year,&TS.month,&TS.day,&TS.hour,&TS.minute);
    return !(short)ok;
}
static void paint_window(unsigned window)
{
    volatile DC *paint=native_gui_BeginPaint(window);unsigned dc=TS_ADDR(paint);
    native_time_PaintTimeFields(dc,10,12,22);
    TS_TEXT(dc,10,58,0x2230f64);
    native_time_PaintChoices(dc,10,78,4,3,TS_FORMAT>>7,(const char*)0x2230f6c,(const char*)0x2230f70);
    TS_TEXT(dc,10,120,0x2230f74);
    native_time_PaintChoices(dc,10,140,4,3,(TS_FORMAT>>6)&1,(const char*)0x2230f80,(const char*)0x2230f8c);
    if(!(TS_FORMAT>>7)){
        native_gui_SetBrushColor(dc,native_gui_GetSysPixelIndex(1));
        time_backend_FillBox((int)dc,TS.ampm==1?60:84,98,16,16);
        native_gui_SetBrushColor(dc,native_gui_GetSysPixelIndex(15));
        native_time_DrawTextCells(dc,(const signed char*)0x2230f98,60,98);
    }
    native_time_PaintKeypad(window,dc);native_gui_EndPaint(window,paint);
}
TS_FN(native_time_WindowProc)
int native_time_WindowProc(int sdk_window,int sdk_message,unsigned wparam,unsigned lparam){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    int x=(int)(lparam&65535u),y=(int)(lparam>>16);
    if(message==48)native_gui_InvalidateRect(window,0,1);
    else if(message==177)paint_window(window);
    else if(message==1){
        time_settings_paint_state before;native_time_SavePaintState(&before);
        if(!TS.keypad && (short)native_time_HitTimeFields(x,y,50,12,22))TS.keypad=1;
        native_time_SelectFieldAt(50,12,x,y,22);
        if(!(short)native_time_HitChoice(x,y) && TS.keypad){
            unsigned char code;unsigned key=native_time_HitDigitKey(x,y,&code);
            TS.key_hover=(unsigned char)key;TS.key_pressed=(unsigned char)key;
        }
        if(!(TS_FORMAT>>7))native_time_SelectAmPmAt(window,x,y);
        native_time_InvalidateChanges(window,&before);
    }else if(message==4){
        if(TS.key_pressed<=15)native_time_MoveDigitHover(window,x,y);
    }else if(message==2){
        time_settings_paint_state before;native_time_SavePaintState(&before);
        native_time_ReleaseChoice(window,x,y);native_time_ReleaseDigitKey(window,x,y);
        native_time_InvalidateChanges(window,&before);
    }else if(message==16){
        time_settings_paint_state before;native_time_SavePaintState(&before);
        native_time_ProcessKey(window,wparam&65535u);native_time_InvalidateChanges(window,&before);
    }else if(message==2045)time_backend_Help((int)window,(unsigned char*)0x222fd70);
    else if(message==102){
        if(!(wparam&65535u) && !native_time_ConfirmClose(window))return 0;
        native_launcher_visibility(1,0);native_gui_SetActiveWindow(window);
        native_gui_DestroyMainWindow(window);native_gui_PostQuitMessage(window);
    }
    return (unsigned)native_gui_DefaultMainWinProc(window,message,wparam,lparam);
}
