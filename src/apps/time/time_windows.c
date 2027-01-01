/* SPDX-License-Identifier: Apache-2.0 */
#include "native_time_city_rom.h"
#include "native_resource_window_rom.h"
#include "time_settings_abi.h"
TS_FN(native_time_BuildWindow)
void native_time_BuildWindow(volatile native_gui_main_create *c,native_proc4 proc,unsigned caption,unsigned icon,unsigned data)
{
    c->style=BBK_WS_CAPTION|BBK_WS_VISIBLE;c->exstyle=0;c->caption=caption;c->menu=0;c->icon=icon;c->callback=proc;
    c->left=0;c->top=0;c->right=TS_WINDOW_WIDTH-1;c->bottom=TS_WINDOW_HEIGHT-1;
    c->background=native_gui_GetSysPixelIndex(15);c->additional_data=data;c->host=0;
}
TS_FN(native_time_FormatWindowProc)
int native_time_FormatWindowProc(int sdk_window,int sdk_message,unsigned wparam,unsigned lparam){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    unsigned low=wparam&65535u,notify=wparam>>16;
    if(message==BBK_MSG_CREATE){
        TS_RAM.FormatList=native_gui_CreateWindowEx(BBK_TIME_AND_HELP(listbox),0,
            BBK_WS_VISIBLE | BBK_WS_THINFRAME | BBK_WS_VSCROLL |
            BBK_STY_LB_MANUALPAINT | BBK_STY_LB_NOTIFY,0,TS_ID_CITIES,0,0,TS_WINDOW_WIDTH,TS_WINDOW_HEIGHT-TS_TITLE_HEIGHT,window,0);
        for(unsigned i=0;i<BBK_CITY_COUNT;++i)native_gui_SendMessage(TS_RAM.FormatList,BBK_MSG_LB_ADDSTRING,0,BBK_CITY_FIELD(i,name));
        native_gui_SendMessage(TS_RAM.FormatList,BBK_MSG_LB_SETCARETINDEX,TS_FORMAT & TS_CITY_MASK,0);
        native_gui_SetFocus(TS_RAM.FormatList);
    }else if((message==BBK_MSG_KEYDOWN && low==BBK_SCANCODE_ESCAPE) || (message==BBK_MSG_COMMAND && low==TS_ID_CITIES && notify==BBK_SIG_LB_CLICKED)){
        native_gui_SendMessage(window,BBK_MSG_CLOSE,0,0);
    }else if(message==BBK_MSG_HELP){
        native_gui_Help((int)window,(unsigned char*)BBK_EVENT_TEXT(city_help));
    }else if(message==BBK_MSG_CLOSE){
        unsigned selection=(unsigned)native_gui_SendMessage(TS_RAM.FormatList,BBK_MSG_LB_GETCARETINDEX,0,0);
        TS_FORMAT=(unsigned char)((TS_FORMAT & TS_KEEP_FLAGS)+selection);
        native_gui_DestroyControl(TS_RAM.FormatList);native_gui_DestroyMainWindow(window);native_gui_PostQuitMessage(window);
        return 0;
    }
    return (unsigned)native_gui_DefaultMainWinProc(window,message,wparam,lparam);
}
TS_FN(native_time_RunFormatPicker)
int native_time_RunFormatPicker(void)
{
    unsigned old=TS_FORMAT & TS_CITY_MASK;TS_RAM.Edit.key_hover=TS_NO_TARGET;
    native_gui_main_create create;native_message msg;
    native_time_BuildWindow(&create,native_time_FormatWindowProc,BBK_TIME_AND_HELP(title),0,0);
    unsigned window=native_gui_CreateMainWindow(&create);
    if(window==~0u)return -1;
    native_launcher_visibility(1,0);native_gui_SetActiveWindow(window);
    while(native_gui_GetMessage(&msg,window)){native_gui_TranslateMessage(&msg);native_gui_DispatchMessage(&msg);}
    native_gui_MainWindowCleanup(window);
    int before=*(const volatile int*)(BBK_CITY_FIELD(old,offset_minutes));
    int after=*(const volatile int*)(BBK_CITY_FIELD(TS_FORMAT & TS_CITY_MASK,offset_minutes));
    int ok=native_time_AdjustTimezone(before,after,TS_FORMAT >> TS_24H_SHIFT,&TS_RAM.Edit.ampm,&TS_RAM.Edit.year,&TS_RAM.Edit.month,&TS_RAM.Edit.day,&TS_RAM.Edit.hour,&TS_RAM.Edit.minute);
    return !(short)ok;
}
static void paint_window(unsigned window)
{
    volatile DC *paint=native_gui_BeginPaint(window);unsigned dc=TS_ADDR(paint);
    native_time_PaintTimeFields(dc,TS_LABEL_X,TS_FIELDS_Y,TS_ROW_STEP);
    TS_TEXT(dc,10,58,BBK_TIME_AND_HELP(hours));
    native_time_PaintChoices(dc,10,78,4,3,TS_FORMAT >> TS_24H_SHIFT,(const char*)BBK_TIME_AND_HELP(time24),(const char*)BBK_TIME_AND_HELP(time12));
    TS_TEXT(dc,10,120,BBK_TIME_AND_HELP(city));
    native_time_PaintChoices(dc,10,140,4,3,(TS_FORMAT >> TS_LOCAL_SHIFT)&1,(const char*)BBK_TIME_AND_HELP(local_city),(const char*)BBK_TIME_AND_HELP(world_city));
    if(!(TS_FORMAT >> TS_24H_SHIFT)){
        native_gui_SetBrushColor(dc,native_gui_GetSysPixelIndex(1));
        native_gui_FillBox((int)dc,TS_RAM.Edit.ampm==1?TS_AM_X:TS_PM_X,TS_AMPM_Y,TS_FIELD_WIDTH,TS_FIELD_HEIGHT);
        native_gui_SetBrushColor(dc,native_gui_GetSysPixelIndex(15));
        native_time_DrawTextCells(dc,(const signed char*)BBK_TIME_AND_HELP(am_pm),TS_AM_X,TS_AMPM_Y);
    }
    native_time_PaintKeypad(window,dc);native_gui_EndPaint(window,paint);
}
TS_FN(native_time_WindowProc)
int native_time_WindowProc(int sdk_window,int sdk_message,unsigned wparam,unsigned lparam){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    int x=(int)(lparam&65535u),y=(int)(lparam>>16);
    if(message==BBK_MSG_SETFOCUS)native_gui_InvalidateRect(window,0,1);
    else if(message==BBK_MSG_PAINT)paint_window(window);
    else if(message==BBK_MSG_LBUTTONDOWN){
        time_settings_paint_state before;native_time_SavePaintState(&before);
        if(!TS_RAM.Edit.keypad && (short)native_time_HitTimeFields(x,y,TS_FIELDS_X,TS_FIELDS_Y,TS_ROW_STEP))TS_RAM.Edit.keypad=1;
        native_time_SelectFieldAt(TS_FIELDS_X,TS_FIELDS_Y,x,y,TS_ROW_STEP);
        if(!(short)native_time_HitChoice(x,y) && TS_RAM.Edit.keypad){
            unsigned char code;unsigned key=native_time_HitDigitKey(x,y,&code);
            TS_RAM.Edit.key_hover=(unsigned char)key;TS_RAM.Edit.key_pressed=(unsigned char)key;
        }
        if(!(TS_FORMAT >> TS_24H_SHIFT))native_time_SelectAmPmAt(window,x,y);
        native_time_InvalidateChanges(window,&before);
    }else if(message==BBK_MSG_MOUSEMOVE){
        if(TS_RAM.Edit.key_pressed<=TS_KEYPAD_LAST)native_time_MoveDigitHover(window,x,y);
    }else if(message==BBK_MSG_LBUTTONUP){
        time_settings_paint_state before;native_time_SavePaintState(&before);
        native_time_ReleaseChoice(window,x,y);native_time_ReleaseDigitKey(window,x,y);
        native_time_InvalidateChanges(window,&before);
    }else if(message==BBK_MSG_KEYDOWN){
        time_settings_paint_state before;native_time_SavePaintState(&before);
        native_time_ProcessKey(window,wparam&65535u);native_time_InvalidateChanges(window,&before);
    }else if(message==BBK_MSG_HELP)native_gui_Help((int)window,(unsigned char*)BBK_EVENT_TEXT(settings_help));
    else if(message==BBK_MSG_CLOSE){
        if(!(wparam&65535u) && !native_time_ConfirmClose(window))return 0;
        native_launcher_visibility(1,0);native_gui_SetActiveWindow(window);
        native_gui_DestroyMainWindow(window);native_gui_PostQuitMessage(window);
    }
    return (unsigned)native_gui_DefaultMainWinProc(window,message,wparam,lparam);
}
