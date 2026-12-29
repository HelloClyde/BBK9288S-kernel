/* SPDX-License-Identifier: Apache-2.0
 * Original 9288S start-menu procedure (02041c14) and its mouse hook
 * (02043836). Coordinates, row indices and image offsets are factory ABI.
 */
#include "native_launcher_commands.h"
#include "native_settings_resources.h"
#include "native_shell_resources.h"
#include "native_shell_windows.h"
#include "native_gui_control_messages.h"
#include "native_power_display_ram.h"
#include "native_launcher_state.h"
#include "native_screen_layout.h"
#include "native_launcher_resources.h"
#include "native_launcher_flow.h"
#include "native_gui_connection.h"
#include "native_gui_messagebox.h"
#include "native_gui_font_lifecycle.h"
#include "resource_manager_abi.h"
#include "runtime_format_abi.h"
#undef FN
#include "settings_slider_abi.h"
#include "settings_config_abi.h"

void native_gui_event_backend_67A02(void);
void native_start_RestoreHeapCode(void);

enum {
    LOGIN=0x22a42f0,
    NORMAL=BBK_SHELL_IMAGE(start_normal), SELECTED=BBK_SHELL_IMAGE(start_selected), VOLUME_BACKGROUND=BBK_SHELL_IMAGE(volume_background)
};
_Static_assert(offsetof(SettingsSlider,Destroy)==0x6c &&
               offsetof(SettingsSlider,SetLineSize)==0x74 &&
               offsetof(SettingsSlider,GetPos)==0xa8,"start menu slider methods");
typedef struct {
    unsigned key_held;
    SettingsSlider *slider;
    unsigned pointer_held,music,pressed,volume_shown;
} StartInput;
typedef struct {
    SettingsRectangle bounds,thumb;
} StartGeometry;
__attribute__((used,aligned(4),section(".bss.native_start_input")))
volatile StartInput native_start_input;
__attribute__((used,aligned(4),section(".bss.native_start_geometry")))
volatile StartGeometry native_start_geometry;
/* MSG_CREATE clears one word between the request index and pending
 * application record. No later use is assumed here. */
__attribute__((used,aligned(4),section(".bss.native_start_create_clear_word")))
volatile unsigned native_start_create_clear_word;
_Static_assert(sizeof(native_start_create_clear_word)==4,"menu create word");
_Static_assert(sizeof(StartInput)==24 && offsetof(StartInput,slider)==4 &&
               offsetof(StartInput,pressed)==16 && offsetof(StartInput,volume_shown)==20,
               "start menu input");
_Static_assert(sizeof(StartGeometry)==32 && offsetof(StartGeometry,thumb)==16 &&
               offsetof(SettingsRectangle,left)==0,"volume slider rectangles");

static inline SettingsSlider *slider(void)
{
    return native_start_input.slider;
}

FLOW_FN(native_start_MouseHook)
int native_start_MouseHook(int window,int message,unsigned wp,unsigned packed)
{
    (void)window;(void)message;(void)wp;
    int x=(int)(unsigned short)packed, y=(int)(packed>>16);
    if(x>(int)L_W(BBK_SCREEN_WIDTH_ADDR))goto outside;
    unsigned height=L_W(BBK_SCREEN_HEIGHT_ADDR);
    if(y>(int)height)goto outside;
    if(x<=84){
        height=L_W(BBK_SCREEN_HEIGHT_ADDR);
        if(y>=(int)(height-214u)){
            if(y<(int)(height-20u))return 1;
            goto check_bar;
        }
        height=L_W(BBK_SCREEN_HEIGHT_ADDR);
    }
    if(y<(int)(height-20u))goto dismiss;
check_bar:
    if(y>(int)L_W(BBK_SCREEN_HEIGHT_ADDR))goto dismiss;
    if(x<=29)return 1;
outside:
    native_launcher_usb_panel_gate(0);
    return 1;
dismiss:
    native_launcher_usb_panel_gate(0);
    return 0;
}

static void create_menu(int window)
{
    native_start_create_clear_word=0;
    volatile SettingsRectangle *bounds=&native_start_geometry.bounds;
    volatile SettingsRectangle *thumb=&native_start_geometry.thumb;
    bounds->left=25;bounds->right=81;bounds->top=100;bounds->bottom=121;
    thumb->left=0;thumb->right=20;thumb->top=0;thumb->bottom=20;
    SettingsSlider *s=native_settings_CreateSlider(0,(const SettingsRectangle *)bounds,0,
        (const SettingsRectangle *)thumb,(const unsigned char *)BBK_SHELL_IMAGE(slider_first),
        (const unsigned char *)BBK_SHELL_IMAGE(slider_second),window,1);
    native_start_input.slider=s;
    s->SetRange(s,0,L_B(BBK_SETTINGS_LIMIT(secondary_volume)),1);
    s=slider();
    s->SetLineSize(s,5);
    s=slider();
    unsigned char level=native_settings_SecondaryVolumePercent();
    s->SetPos(slider(),level);
    native_gui_SetFocus((unsigned)slider()->m_hwnd);
    native_user_CopyLoginInfo((resource_login_info *)LOGIN);
}

static void paint_channel(volatile DC *dc)
{
    unsigned music=native_start_input.music;
    SettingsSlider *s=slider();
    unsigned char level=music ? native_settings_SecondaryVolumePercent()
                              : native_settings_GetPrimaryVolume();
    s->SetPos(slider(),level);
    native_gui_PutSubImageArea((int)dc,4,100,21,21,
                               (unsigned char *)(music ? NORMAL : SELECTED),4,100);
}

static void toggle_channel(unsigned window)
{
    volatile DC *dc=native_gui_GetClientDC(window);
    native_start_input.music=!native_start_input.music;
    native_gui_SetInstantPaint(1);
    paint_channel(dc);
    native_gui_SetInstantPaint(0);
    native_gui_ReleaseDC(dc);
}

static void paint_menu(unsigned window)
{
    volatile DC *dc=native_gui_BeginPaint(window);
    native_gui_PutImageArea((int)dc,0,0,85,194,(unsigned char *)NORMAL);
    if(!L_B(LOGIN+12)){
        native_gui_PutSubImageArea((int)dc,0,4,85,23,(unsigned char *)NORMAL,0,4);
    }else{
        TextLogFont *font=native_gui_SetHdcFont((int)dc,0);
        native_gui_PutSubImageArea((int)dc,0,4,85,23,(unsigned char *)SELECTED,0,4);
        int x=(int)(56u-3u*native_runtime_strlen(LOGIN+12));
        native_gui_TextOutLen((int)dc,x,10,(const signed char *)(LOGIN+12),-1);
        native_gui_DestroyLogFont(font);
    }
    paint_channel(dc);
    native_gui_EndPaint(window,dc);
}

static inline int hit(unsigned packed)
{
    return native_launcher_spaced_grid_hit((unsigned short)packed,(int)(packed>>16),
                                            2,26,85,49,85,50,1,7,6);
}

static inline void origin(launcher_point16 *point,unsigned index)
{
    native_launcher_cell_origin(point,(unsigned char)index,2,26,85,49,85,50,1);
}

static void volume_changed(unsigned window,unsigned notification)
{
    SettingsSlider *s=slider();
    unsigned char level=(unsigned char)s->GetPos(s);
    if(native_start_input.music)native_settings_SetSecondaryVolume(level,0);
    else native_settings_SetPrimaryVolume(level,0);

    launcher_point16 point;
    origin(&point,2);
    int y=(unsigned short)point.y;
    if((unsigned short)notification==10){
        unsigned music=native_start_input.music;
        int value=music ? native_settings_SecondaryVolumePercent() : native_settings_GetPrimaryVolume();
        char caption[32];
        native_runtime_sprintf(caption,(const char *)(music ? STATUS_TEXT(music_volume) : STATUS_TEXT(word_volume)),value);
        native_runtime_strcat((unsigned)caption,STATUS_TEXT(percent));
        volatile DC *dc=native_gui_GetClientDC(window);
        native_gui_SetInstantPaint(1);
        TextLogFont *font=native_gui_SetHdcFont((int)dc,0);
        native_gui_PutSubImageArea((int)dc,0,y,85,23,(unsigned char *)VOLUME_BACKGROUND,0,0);
        native_gui_TextOutLen((int)dc,(unsigned short)point.x+4,y+2,(const signed char *)caption,-1);
        native_start_input.volume_shown=1;
        native_gui_DestroyLogFont(font);
        native_gui_SetInstantPaint(0);
        native_gui_ReleaseDC(dc);
    }else if(native_start_input.volume_shown){
        volatile DC *dc=native_gui_GetClientDC(window);
        native_gui_SetInstantPaint(1);
        native_gui_PutSubImageArea((int)dc,0,y,85,23,(unsigned char *)NORMAL,0,y);
        native_start_input.volume_shown=0;
        native_gui_SetInstantPaint(0);
        native_gui_ReleaseDC(dc);
    }
}

static void post_to_visible(unsigned wait)
{
    if(!native_launcher_app_ready){
        native_gui_PostMessage((int)native_gui_desk_FirstVisible(),LAUNCHER_MSG_HOTKEY,0,0);
        native_launcher_wait_for_app=wait;
    }
}

static void choose_entry(unsigned packed)
{
    post_to_visible(1);
    native_launcher_usb_panel_gate(0);
    native_launcher_select_entry(packed,0);
    if(!native_launcher_wait_for_app)native_gui_PostMessage((int)BBK_HOME_WINDOW,LAUNCHER_MSG_CALLAP,0,0);
}

/* Entry table 021e5a0c uses signed index + 1. Row -1 reaches the default
 * window procedure directly. A mismatching down/up pair dismisses the menu.
 * Return zero only on the two exits that bypass DefaultMainWinProc. */
static int pointer_up(int window,unsigned packed)
{
    if(!native_start_input.pointer_held){
        native_launcher_usb_panel_gate(0);
        return 0;
    }
    native_start_input.pointer_held=0;
    int row=hit(packed);
    launcher_point16 point;
    origin(&point,(unsigned)row);
    if((int)native_start_input.pressed!=row){
        native_launcher_usb_panel_gate(0);
        return 1;
    }
    switch(row){
    case -1:break;
    case 0:
        post_to_visible(0);
        native_launcher_usb_panel_gate(0);
        break;
    case 1:{
        unsigned target=native_gui_desk_FirstVisible();
        native_launcher_app_ready=0;
        native_gui_PostMessage((int)target,BBK_MSG_HELP,0,0);
        native_launcher_usb_panel_gate(0);
        break;
    }
    case 2:choose_entry(LAUNCHER_ENTRY_MEDIA);break;
    case 3:
        if((int)(unsigned short)packed<native_start_geometry.bounds.left)
            toggle_channel((unsigned)window);
        break;
    case 4:
        if(!native_resource_HasPermission()){
            native_gui_MessageBox(window,(const signed char*)STATUS_TEXT(denied),
                                  (const signed char*)LAUNCH_TEXT(warning),0x100000);
            native_launcher_usb_panel_gate(0);
            return 0;
        }
        choose_entry(LAUNCHER_ENTRY_USB);
        break;
    case 5:
        native_gui_connection_MaskTouchTransition();
        native_launcher_usb_panel_gate(0);
        native_gui_event_backend_67A02();
        break;
    case 6:
        native_launcher_usb_panel_gate(0);
        if(native_gui_MessageBox(0,(const signed char*)STATUS_TEXT(shutdown),
                                 (const signed char*)LAUNCH_TEXT(warning),2)==6){
            post_to_visible(0);
            native_launcher_stop_audio_pending=1;
            if(!native_launcher_program_active)native_launcher_backend_audio(0);
        }
        break;
    default:native_launcher_usb_panel_gate(0);break;
    }
    return 1;
}

FLOW_FN(native_start_proc)
int native_start_proc(int window,int message,unsigned wp,unsigned lp)
{
    unsigned hwnd=(unsigned)window;
    switch(message){
    case BBK_MSG_CREATE:create_menu(window);break;
    case BBK_MSG_HSCROLL:volume_changed(hwnd,wp);break;
    case BBK_MSG_KILLFOCUS:native_gui_ReleaseCapture();break;
    case BBK_MSG_PAINT:paint_menu(hwnd);break;
    case BBK_MSG_SETFOCUS:
        PWR_LIGHT.mouse_hook=(unsigned)native_gui_messagebox_RegisterMouseHook(window,native_start_MouseHook);
        PWR_DISPLAY.start_hook_registered=1;
        break;
    case BBK_MSG_KEYDOWN:
        if(native_start_input.pressed!=2){
            launcher_point16 point;
            origin(&point,*(volatile unsigned char *)&native_start_input.pressed);
            native_gui_InvalidateRect(hwnd,0,1);
        }
        native_start_input.key_held=1;
        break;
    case BBK_MSG_KEYUP:
        if(!native_start_input.key_held)return 0;
        native_start_input.key_held=0;
        if((unsigned short)wp==BBK_SCANCODE_ESCAPE){
            native_launcher_usb_panel_gate(0);
            native_gui_InvalidateRect(BBK_HOME_WINDOW,0,1);
        }else if((unsigned short)wp==BBK_SCANCODE_CURSORBLOCKUP || (unsigned short)wp==BBK_SCANCODE_CURSORBLOCKDOWN){
            toggle_channel(hwnd);
        }
        break;
    case BBK_MSG_LBUTTONDOWN:{
        native_start_input.pointer_held=1;
        int row=hit(lp);
        native_start_input.pressed=(unsigned)row;
        if(row==-1)return 0;
        if(row==3)break;
        volatile DC *dc=native_gui_GetClientDC(hwnd);
        launcher_point16 point;
        origin(&point,(unsigned)row);
        int y=(unsigned short)point.y;
        native_gui_SetInstantPaint(1);
        native_gui_PutSubImageArea((int)dc,0,y,85,23,(unsigned char *)SELECTED,0,y);
        native_gui_SetInstantPaint(0);
        native_gui_ReleaseDC(dc);
        break;
    }
    case BBK_MSG_LBUTTONUP:if(!pointer_up(window,lp))return 0;break;
    case BBK_MSG_CLOSE:{
        native_start_RestoreHeapCode();
        SettingsSlider *s=slider();
        if(s)s->Destroy(s);
        native_gui_DestroyMainWindow(hwnd);
        native_gui_PostQuitMessage(hwnd);
        break;
    }
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}
