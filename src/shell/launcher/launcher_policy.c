/* SPDX-License-Identifier: Apache-2.0
 * Factory launcher/category/list policy. Native quirks are kept where defined.
 * RAM addresses are fixed firmware objects, and every potentially aliased
 * machine load remains explicit. No window/message/FS provider is stubbed here.
 */
#include "native_launcher_commands.h"
#include "native_shell_resources.h"
#include "native_shell_windows.h"
#include "native_launcher_selection.h"
#include "native_launcher_state.h"
#include "native_screen_layout.h"
#include "native_launcher_resources.h"
#include "native_launcher_catalog.h"
#include "native_launcher_programs.h"
#include "native_launcher_resource_access.h"

#include "native_launcher_row_layout.h"
LAUNCH_FN(native_launcher_visibility)
void native_launcher_visibility(unsigned shell,unsigned home)
{
    native_launcher_shell_flag=shell?1:0;
    native_gui_ShowWindow(BBK_STATUS_WINDOW,shell?0x100:0);
    native_launcher_app_ready=home?1:0;
    native_launcher_home_flag=home?1:0;
    native_gui_ShowWindow(BBK_HOME_WINDOW,home?0x100:0);
}
LAUNCH_FN(native_launcher_empty_hook)
void native_launcher_empty_hook(void) {}
LAUNCH_FN(native_launcher_create_list)
unsigned native_launcher_create_list(unsigned window)
{
    return native_gui_CreateWindowEx(LIST_CLASS(listbox),LIST_CLASS(listbox3),LAUNCHER_LIST_STYLE,0,LAUNCHER_LIST_ID,
        0,46,160,(int)(L_W(BBK_SCREEN_HEIGHT_ADDR)-66u),window,0);
}
LAUNCH_FN(native_launcher_select_category)
void native_launcher_select_category(unsigned window,unsigned category,unsigned previous)
{
    unsigned child=native_gui_GetDlgItem(window,LAUNCHER_LIST_ID);
    L_B(L_ADDR(native_launcher_saved_rows)+previous)=(unsigned char)(unsigned)native_gui_SendMessage(child,BBK_MSG_LB_GETCARETINDEX,0,0);
    if(L_B(L_ADDR(native_launcher_saved_rows)+previous)==255)L_B(L_ADDR(native_launcher_saved_rows)+previous)=0;
    native_gui_SendMessage(child,BBK_MSG_LB_RESETCONTENT,0,0);
    native_gui_InvalidateRect(child,0,1);
    native_launcher_populate_builtin(child,category);
    native_launcher_populate_downloaded(child,category);
    native_gui_SendMessage(child,BBK_MSG_LB_SETCARETINDEX,L_B(L_ADDR(native_launcher_saved_rows)+category),0);
    native_gui_SendMessage(child,BBK_MSG_LB_SETBACKGROUND,category==4?BBK_SHELL_IMAGE(category_4):0,0);
}
LAUNCH_FN(native_launcher_populate_builtin)
void native_launcher_populate_builtin(unsigned child,unsigned category)
{
    unsigned base;
    switch(category){
    case 0:case 1:case 2:case 3:case 4:base=LAUNCH_BUILTIN(0);break;
    case 5:base=L_ADDR(native_launcher_filtered_apps);break;
    case 6:case 7:case 8:base=LAUNCH_BUILTIN(LAUNCH_MEDIA_FIRST);break;
    case 9:base=LAUNCH_BUILTIN(LAUNCH_TOOLS_FIRST);break;
    default:return;
    }
    int count=(int)L_W(L_ADDR(native_launcher_programs.counts)+category*4u);
    lb_item_info item={.check_mark=BBK_FLAG_CM_CHECKED};
    for(int index=0;index<count;++index){
        unsigned record=base+(unsigned)index*LAUNCH_ROW_BYTES;
        /* The factory copies each title to a temporary buffer and then passes
         * the ORIGINAL title pointer. Keep the copy's valid-string domain. */
        char title[sizeof(native_launcher_pending_app.title)];native_runtime_strcpy(L_ADDR(title),record+LAUNCH_ROW_TITLE);
        item.string=(unsigned char*)(record+LAUNCH_ROW_TITLE);item.icon=(int)L_W(record+LAUNCH_ROW_ICON);
        if(!item.icon)item.icon=(int)BBK_FALLBACK_ICON;
        native_gui_SendMessage(child,BBK_MSG_LB_ADDSTRING,0,L_ADDR(&item));
    }
}
LAUNCH_FN(native_launcher_filter_builtin)
void native_launcher_filter_builtin(void)
{
    unsigned mask=native_launcher_RefreshBuiltinAccess();
    native_launcher_programs.counts[5]=0;
    for(unsigned index=0;index<30;++index,mask>>=1){
        if(mask&1u){
            native_runtime_memcpy(L_ADDR(native_launcher_filtered_apps)+native_launcher_programs.counts[5]*LAUNCH_ROW_BYTES,LAUNCH_BUILTIN(index),LAUNCH_ROW_BYTES);
            native_launcher_programs.counts[5]=native_launcher_programs.counts[5]+1u;
        }
    }
    native_launcher_programs.addresses[5]=L_ADDR(native_launcher_filtered_apps);
}
LAUNCH_FN(native_launcher_populate_downloaded)
void native_launcher_populate_downloaded(unsigned child,unsigned category)
{
    lb_item_info item={.check_mark=BBK_FLAG_CM_CHECKED};
    for(int index=0;index<(int)L_W(launcher_count_addr(category));++index){
        unsigned builtin=0,count=0;
        if(category==3 && native_launcher_course_slots.writing && (unsigned)index==native_launcher_course_slots.writing_first){
            builtin=LAUNCH_COURSE(0);count=WRITING_ROWS;
        }else if(category==6 && native_launcher_course_slots.course && (unsigned)index==native_launcher_course_slots.course_first){
            builtin=LAUNCH_COURSE(WRITING_ROWS);count=COURSE_ROWS;
        }
        if(count){
            for(unsigned n=0;n<count;++n){
                item.string=(unsigned char*)(builtin+n*LAUNCH_ROW_BYTES+LAUNCH_ROW_TITLE);item.icon=(int)L_W(builtin+n*LAUNCH_ROW_BYTES+LAUNCH_ROW_ICON);
                native_gui_SendMessage(child,BBK_MSG_LB_ADDSTRING,0,L_ADDR(&item));
            }
            index=(int)((unsigned)index+count-1u);
        }else{
            item.string=(unsigned char*)launcher_download_addr(category,(unsigned)index);
            item.icon=(int)(L_ADDR(item.string)+offsetof(launcher_download,icon));
            native_gui_SendMessage(child,BBK_MSG_LB_ADDSTRING,0,L_ADDR(&item));
        }
    }
}
LAUNCH_FN(native_launcher_select_entry)
void native_launcher_select_entry(unsigned packed_or_path,unsigned downloaded)
{
    if(downloaded)native_runtime_strcpy(L_ADDR(native_launcher_pending_app.filename),downloaded);
    else{
        unsigned category=(unsigned)((int)packed_or_path>>16);
        unsigned index=(unsigned)(int)(short)packed_or_path;
        native_runtime_memcpy(L_ADDR(&native_launcher_pending_app),L_W(L_ADDR(native_launcher_programs.addresses)+category*4u)+index*LAUNCH_ROW_BYTES,LAUNCH_ROW_BYTES);
    }
}
LAUNCH_FN(native_launcher_enqueue)
unsigned native_launcher_enqueue(unsigned index,unsigned path,unsigned parameter)
{
    native_runtime_memset(L_ADDR(&native_launcher_pending_app),0,LAUNCH_ROW_BYTES);
    if(!native_launcher_app_ready){
        native_gui_PostMessage(native_gui_desk_FirstVisible(),LAUNCHER_MSG_HOTKEY,0,0);
        native_launcher_wait_for_app=1;
    }
    native_launcher_visibility(1,0);
    native_launcher_request_category=native_launcher_category;
    native_launcher_request_index=(unsigned char)index;
    if((int)index<(int)L_W(L_ADDR(native_launcher_programs.counts)+native_launcher_category*4u))
        native_launcher_select_entry(((unsigned)(unsigned short)native_launcher_request_category<<16)|(unsigned short)index,0);
    else{
        native_launcher_pending_app.attr=1;
        native_launcher_select_entry(0,path);
    }
    if(!native_launcher_wait_for_app)native_gui_PostMessage(BBK_HOME_WINDOW,LAUNCHER_MSG_CALLAP,native_launcher_wait_for_app,parameter);
    return 1;
}
LAUNCH_FN(native_launcher_grid_hit)
int native_launcher_grid_hit(int x,int y,int left,int top,int step_x,int step_y,
                            int width,int height,int columns,int rows,int total)
{
    unsigned dx=(unsigned)x-(unsigned)left,dy=(unsigned)y-(unsigned)top;
    int row=(int)native_runtime_map_divide(dy,(unsigned)step_y);
    int base=(int)((unsigned)row*(unsigned)step_y+(unsigned)top);
    if(y<=base)row=-1;
    else{
        row=(int)native_runtime_map_divide(dy,(unsigned)step_y);
        base=(int)((unsigned)row*(unsigned)step_y+(unsigned)top+(unsigned)height);
        if(y>=base)row=-1;
        else row=(int)native_runtime_map_divide(dy,(unsigned)step_y);
    }
    int column=(int)native_runtime_map_divide(dx,(unsigned)step_x);
    base=(int)((unsigned)column*(unsigned)step_x+(unsigned)left);
    if(x<=base)column=-1;
    else{
        column=(int)native_runtime_map_divide(dx,(unsigned)step_x);
        base=(int)((unsigned)column*(unsigned)step_x+(unsigned)left+(unsigned)width);
        if(x>=base)column=-1;
        else column=(int)native_runtime_map_divide(dx,(unsigned)step_x);
    }
    if(row>rows)row=-1;if(column>columns)column=-1;
    int result=(int)((unsigned)row*(unsigned)columns+(unsigned)column);
    if(row<0 || column<0 || result<0 || result>total)return -1;
    return result;
}
static void draw_selected(unsigned dc,unsigned category)
{
    unsigned x=native_runtime_signed_remainder(category,5)<<5;
    unsigned y=native_runtime_map_divide(category,5)*23u;
    native_gui_PutSubImageArea((int)dc,(int)x,(int)y,32,23,(unsigned char*)BBK_SHELL_IMAGE(tabs_selected),(int)x,(int)y);
}
LAUNCH_FN(native_launcher_draw_tabs)
void native_launcher_draw_tabs(void)
{
    volatile DC *dc=native_gui_GetClientDC(BBK_HOME_WINDOW);
    native_gui_SetInstantPaint(1);
    native_gui_PutImageArea((int)dc,0,0,160,46,(unsigned char*)BBK_SHELL_IMAGE(tabs_normal));
    draw_selected(L_ADDR(dc),native_launcher_category);
    native_gui_SetInstantPaint(0);native_gui_ReleaseDC(dc);
}
LAUNCH_FN(native_launcher_main_create)
void native_launcher_main_create(volatile native_gui_main_create *out)
{
    out->style=0x08000000;out->exstyle=0;out->caption=LAUNCH_TEXT(desktop);
    out->menu=0;out->icon=0;out->left=0;out->top=0;
    out->right=(int)L_W(BBK_SCREEN_WIDTH_ADDR);out->bottom=(int)(L_W(BBK_SCREEN_HEIGHT_ADDR)-21u);
    out->callback=native_home_proc;out->background=native_gui_GetSysPixelIndex(15);
    out->additional_data=0;out->host=0;
}

__attribute__((used,aligned(4),section(".bss.native_launcher_stop_audio_pending")))
volatile unsigned native_launcher_stop_audio_pending;

__attribute__((used,aligned(4),section(".bss.native_launcher_shell_flag")))
volatile unsigned native_launcher_shell_flag;

__attribute__((used,aligned(4),section(".bss.native_launcher_home_flag")))
volatile unsigned native_launcher_home_flag;

__attribute__((used,aligned(4),section(".bss.native_launcher_program_active")))
volatile unsigned native_launcher_program_active;

__attribute__((used,aligned(4),section(".bss.native_launcher_app_ready")))
volatile unsigned native_launcher_app_ready;

__attribute__((used,aligned(4),section(".bss.native_launcher_wait_for_app")))
volatile unsigned native_launcher_wait_for_app;

__attribute__((used,aligned(4),section(".bss.native_launcher_image_source")))
volatile unsigned native_launcher_image_source;

__attribute__((used,aligned(4),section(".bss.native_launcher_skin_descriptor")))
volatile unsigned native_launcher_skin_descriptor;

__attribute__((used,aligned(4),section(".bss.native_launcher_download_rows")))
__typeof__(native_launcher_download_rows) native_launcher_download_rows;

__attribute__((used,aligned(4),section(".bss.native_launcher_download_counts")))
__typeof__(native_launcher_download_counts) native_launcher_download_counts;

__attribute__((used,aligned(4),section(".bss.native_launcher_filtered_apps")))
__typeof__(native_launcher_filtered_apps) native_launcher_filtered_apps;

__attribute__((used,aligned(4),section(".bss.native_launcher_pending_app")))
__typeof__(native_launcher_pending_app) native_launcher_pending_app;

__attribute__((used,aligned(1),section(".bss.native_launcher_request_index")))
__typeof__(native_launcher_request_index) native_launcher_request_index;

__attribute__((used,aligned(4),section(".bss.native_launcher_request_category")))
__typeof__(native_launcher_request_category) native_launcher_request_category;

__attribute__((used,aligned(4),section(".bss.native_launcher_request_path")))
__typeof__(native_launcher_request_path) native_launcher_request_path;

__attribute__((used,aligned(4),section(".bss.native_launcher_course_slots")))
__typeof__(native_launcher_course_slots) native_launcher_course_slots;

__attribute__((used,aligned(4),section(".bss.native_launcher_programs")))
__typeof__(native_launcher_programs) native_launcher_programs;

__attribute__((used,aligned(4),section(".bss.native_launcher_saved_rows")))
__typeof__(native_launcher_saved_rows) native_launcher_saved_rows;

__attribute__((used,aligned(4),section(".bss.native_launcher_list_handle")))
__typeof__(native_launcher_list_handle) native_launcher_list_handle;

__attribute__((used,aligned(4),section(".bss.native_launcher_initial_scan")))
__typeof__(native_launcher_initial_scan) native_launcher_initial_scan;
