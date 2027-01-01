/* SPDX-License-Identifier: Apache-2.0
 * The desktop sends the same list notification for a tap and for Enter.
 * CALLAP runs the selected entry after the foreground app yields. */
#include "native_launcher_commands.h"
#include "native_shell_resources.h"
#include "native_launcher_flow.h"
#include "native_gui_ime.h"
#include "native_launcher_font_reload.h"
#include "native_boot_warning.h"
#include "native_resource_timers.h"
#include "native_shell_windows.h"
#include "native_gui_control_messages.h"
#include "native_launcher_selection.h"
#include "native_launcher_state.h"
#include "native_launcher_resources.h"
#include "native_launcher_catalog.h"
#include "native_launcher_row_layout.h"
#include "native_launcher_programs.h"
/* A valid press can preview a tab before release commits the selection. */
__attribute__((used,aligned(4),section(".bss.native_launcher_tabs")))
volatile struct {
    unsigned key_held,preview_active,pressed;
} native_launcher_tabs;
__attribute__((used,aligned(4),section(".bss.native_launcher_preview_tab")))
volatile unsigned native_launcher_preview_tab;
_Static_assert(sizeof(native_launcher_tabs)==12,"launcher tab state");

static unsigned downloaded_path(unsigned category,unsigned item,unsigned builtin_count)
{
    return launcher_download_addr(category,item-builtin_count)+offsetof(launcher_download,filename);
}
static void tab_image(unsigned dc,unsigned category)
{
    unsigned x=native_runtime_signed_remainder(category,5)<<5;
    unsigned y=native_runtime_map_divide(category,5)*23u;
    native_gui_PutSubImageArea((int)dc,(int)x,(int)y,32,23,(unsigned char*)BBK_SHELL_IMAGE(tabs_selected),(int)x,(int)y);
}
static void list_activate(unsigned item)
{
    unsigned category=native_launcher_category,parameter=0,path;
    if(category==3){
        unsigned start=native_launcher_course_slots.writing_first,builtins=native_launcher_programs.counts[3];
        unsigned first=start+builtins;
        if((int)item>=(int)first && item<=first+(WRITING_ROWS-1u)){
            if(native_launcher_course_slots.writing)path=launcher_download_addr(3,start+(WRITING_ROWS-1u))+offsetof(launcher_download,filename);
            else path=downloaded_path(native_launcher_category,item,L_W(L_ADDR(native_launcher_programs.counts)+native_launcher_category*4u));
        }else path=downloaded_path(native_launcher_category,item,L_W(L_ADDR(native_launcher_programs.counts)+native_launcher_category*4u));
        native_launcher_request_path=path;
        parameter=item-native_launcher_course_slots.writing_first;
    }else if(category==6){
        unsigned start=native_launcher_course_slots.course_first,builtins=native_launcher_programs.counts[6];
        unsigned first=start+builtins;
        if((int)item>=(int)first && item<=first+(COURSE_ROWS-1u)){
            if(native_launcher_course_slots.course)path=launcher_download_addr(6,start+(COURSE_ROWS-1u))+offsetof(launcher_download,filename);
            else path=downloaded_path(native_launcher_category,item,L_W(L_ADDR(native_launcher_programs.counts)+native_launcher_category*4u));
        }else path=downloaded_path(native_launcher_category,item,L_W(L_ADDR(native_launcher_programs.counts)+native_launcher_category*4u));
        native_launcher_request_path=path;
        parameter=item-native_launcher_course_slots.course_first;
    }else{
        path=downloaded_path(category,item,L_W(L_ADDR(native_launcher_programs.counts)+category*4u));
        native_launcher_request_path=path;
    }
    native_launcher_enqueue(item,native_launcher_request_path,parameter);
}
static int hit(unsigned packed)
{
    return native_launcher_grid_hit((unsigned short)packed,(int)(packed>>16),0,0,32,23,32,23,5,2,10);
}
static void run_selected(unsigned window,unsigned parameter)
{
    native_launcher_program_active=1;
    native_launcher_backend_trace(LAUNCH_TEXT(before));
    native_launcher_app_ready=0;
    do{
        native_launcher_wait_for_app=0;
        if(native_launcher_pending_app.attr){
            native_launcher_image_source=2;
            native_launcher_compat_load_program(L_ADDR(native_launcher_pending_app.filename),parameter);
        }else{
            native_launcher_image_source=1;
            native_launcher_pending_app.entry((int)window);
        }
        native_gui_ThrowAwayMessages(0);
    }while(native_launcher_wait_for_app);
    native_launcher_program_active=0;
    native_launcher_backend_trace(LAUNCH_TEXT(after));
    if(native_launcher_stop_audio_pending)native_launcher_backend_audio(0);
    native_fs_chdir((const char*)LAUNCH_TEXT(root));
    native_launcher_visibility(1,1);
    native_resource_SetStandbyEnabled(1);
    native_launcher_image_source=0;
    if(native_launcher_backend_return_condition() && native_launcher_return_home){
        native_launcher_return_home=0;native_launcher_compat_return_home(window);
    }
}
LAUNCH_FN(native_home_proc)
int native_home_proc(int sdk_window,int sdk_message,unsigned wp,unsigned lp){
    /* SDK signed arguments enter the original unsigned algorithm as raw bits. */
    unsigned window=(unsigned)sdk_window; unsigned message=(unsigned)sdk_message;

    switch(message){
    case BBK_MSG_CREATE:
        native_launcher_scan_downloaded();native_launcher_empty_hook();
        native_launcher_list_handle=native_launcher_create_list(window);
        native_launcher_select_category(window,0,0);
        native_launcher_settings_window=0;native_launcher_category=0;
        (void)native_gui_WaitPainted(sdk_window);
        native_gui_InitIme();
        native_launcher_ReloadFontAndPen(window);
        (void)native_launcher_CheckReviewReminder();
        native_launcher_filter_builtin();
        if((unsigned char)native_boot_GetWarningFlag()){
            native_gui_MessageBox(sdk_window,(const signed char*)LAUNCH_TEXT(time_reset),
                                  (const signed char*)LAUNCH_TEXT(warning),0x100000);
            native_launcher_return_home=1;
            if(!native_launcher_app_ready){
                native_gui_PostMessage(native_gui_desk_FirstVisible(),LAUNCHER_MSG_HOTKEY,0,0);
                native_launcher_wait_for_app=1;
            }
            native_launcher_compat_shell_activate(0);
            native_launcher_select_entry(LAUNCHER_ENTRY_TIME,0);
            if(!native_launcher_wait_for_app)native_gui_PostMessage(window,LAUNCHER_MSG_CALLAP,native_launcher_wait_for_app,native_launcher_wait_for_app);
        }
        if(native_launcher_backend_return_condition() && !native_launcher_return_home)
            native_launcher_compat_return_home(window);
        break;
    case LAUNCHER_MSG_REFRESH_LIST:
        native_launcher_select_category(BBK_HOME_WINDOW,native_launcher_category,native_launcher_category);break;
    case BBK_MSG_HELP:
        native_gui_Help(sdk_window,(unsigned char*)BBK_HOME_HELP_TEXT);
        native_launcher_app_ready=1;
        if(native_launcher_wait_for_app){
            native_launcher_wait_for_app=0;native_gui_PostMessage(BBK_HOME_WINDOW,LAUNCHER_MSG_CALLAP,0,0);
        }
        break;
    case BBK_MSG_PAINT:{
        volatile DC *dc=native_gui_BeginPaint(window);
        native_gui_PutImageArea((int)dc,0,0,160,46,(unsigned char*)BBK_SHELL_IMAGE(tabs_normal));
        tab_image(L_ADDR(dc),native_launcher_category);native_gui_EndPaint(window,dc);break;
    }
    case BBK_MSG_COMMAND:
        if((unsigned short)wp==LAUNCHER_LIST_ID && (wp>>16)==BBK_SIG_LB_CLICKED){
            unsigned item=(unsigned)native_gui_SendMessage(native_launcher_list_handle,BBK_MSG_LB_GETCARETINDEX,0,0);
            if(item==0xffffffffu)return 0;
            list_activate(item);
        }
        break;
    case BBK_MSG_LBUTTONDOWN:{
        native_gui_SetCapture(window);
        if((lp>>16)>45){native_launcher_tabs.pressed=0xffffffffu;break;}
        int index=hit(lp);
        if(index==-1){native_launcher_draw_tabs();return 0;}
        native_launcher_tabs.pressed=(unsigned)index;
        if((unsigned)index==native_launcher_category)break;
        native_launcher_tabs.preview_active=1;native_launcher_preview_tab=(unsigned)index;
        volatile DC *dc=native_gui_GetClientDC(window);
        native_gui_SetInstantPaint(1);
        native_gui_PutImageArea((int)dc,0,0,160,46,(unsigned char*)BBK_SHELL_IMAGE(tabs_normal));
        tab_image(L_ADDR(dc),native_launcher_preview_tab);
        native_gui_SetInstantPaint(0);native_gui_ReleaseDC(dc);break;
    }
    case BBK_MSG_LBUTTONUP:{
        native_gui_ReleaseCapture();
        if(!native_launcher_tabs.preview_active)return 0;
        native_launcher_tabs.preview_active=0;
        if((lp>>16)>45){native_launcher_draw_tabs();return 0;}
        int index=hit(lp);
        if((unsigned)index!=native_launcher_tabs.pressed) {native_launcher_draw_tabs();return 0;}
        if(index==-1)break;
        char unused[100];native_format_sprintf_words(L_ADDR(unused),LAUNCH_TEXT(decimal),(unsigned)index);
        native_launcher_preview_tab=(unsigned)index;
        native_launcher_select_category(window,(unsigned)index,native_launcher_category);
        native_launcher_category=native_launcher_preview_tab;native_launcher_draw_tabs();break;
    }
    case BBK_MSG_KEYDOWN:native_launcher_tabs.key_held=1;return 0;
    case BBK_MSG_KILLFOCUS:native_launcher_tabs.key_held=wp>>16;break;
    case BBK_MSG_KEYUP:{
        if(!native_launcher_tabs.key_held)return 0;
        native_launcher_tabs.key_held=0;
        unsigned key=(unsigned short)wp;
        if(key==BBK_SCANCODE_CURSORBLOCKUP || key==BBK_SCANCODE_CURSORBLOCKDOWN){
            if(native_launcher_image_source)return 0;
            unsigned child=native_gui_GetDlgItem(window,LAUNCHER_LIST_ID);
            unsigned count=(unsigned)native_gui_SendMessage(child,BBK_MSG_LB_GETCOUNT,0,0);
            unsigned caret=(unsigned)native_gui_SendMessage(child,BBK_MSG_LB_GETCARETINDEX,0,0);
            unsigned next=key==BBK_SCANCODE_CURSORBLOCKUP?(caret?caret-1u:count-1u):(caret==count-1u?0:caret+1u);
            native_gui_SendMessage(child,BBK_MSG_LB_SETCARETINDEX,next,0);return 0;
        }
        if(key==BBK_SCANCODE_CURSORBLOCKLEFT || key==BBK_SCANCODE_CURSORBLOCKRIGHT){
            if(native_launcher_image_source)return 0;
            unsigned old=native_launcher_category;
            unsigned next=key==BBK_SCANCODE_CURSORBLOCKLEFT?(old?old-1u:9):(old==9?0:old+1u);
            native_launcher_category=next;
            native_launcher_select_category(window,native_launcher_category,old);
        }else if(key==BBK_SCANCODE_ENTER){native_gui_SendMessage(window,BBK_MSG_COMMAND,LAUNCHER_LIST_CLICK,0);return 0;}
        else if(key==BBK_SCANCODE_ESCAPE)native_gui_InvalidateRect(window,0,1);
        native_gui_InvalidateRect(window,0,1);break;
    }
    case BBK_MSG_CLOSE:
        if(native_launcher_close_window)native_gui_DestroyMainWindow(native_launcher_close_window);
        if(native_launcher_list_handle)native_gui_DestroyMainWindow(native_launcher_list_handle);
        native_gui_DestroyMainWindow(window);native_gui_PostQuitMessage(window);return 0;
    case LAUNCHER_MSG_CALLAP:run_selected(window,lp);break;
    default:break;
    }
    return (unsigned)native_gui_DefaultMainWinProc(window,message,wp,lp);
}

__attribute__((used,aligned(4),section(".bss.native_launcher_category")))
__typeof__(native_launcher_category) native_launcher_category;

__attribute__((used,aligned(4),section(".bss.native_launcher_return_home")))
__typeof__(native_launcher_return_home) native_launcher_return_home;

__attribute__((used,aligned(4),section(".bss.native_launcher_settings_window")))
__typeof__(native_launcher_settings_window) native_launcher_settings_window;

__attribute__((used,aligned(4),section(".bss.native_launcher_close_window")))
__typeof__(native_launcher_close_window) native_launcher_close_window;
