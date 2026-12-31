/* SPDX-License-Identifier: Apache-2.0
 * Original application event loops. MP3 still imports the stock window procedure. */
#include "native_format_screen_rom.h"
#include "native_screen_layout.h"
#include "native_launcher_resources.h"
#include "resource_manager_abi.h"

unsigned native_gui_desk_FirstVisible(void);
unsigned native_gui_SetWindowAdditionalData2(int,unsigned);
int native_mp3_WindowProc(int,int,unsigned,unsigned);
int native_format_WindowProc(int,int,unsigned,unsigned);
int native_options_WindowProc(int,int,unsigned,unsigned);

static inline void dispatch(unsigned filter)
{
    native_message message;
    while (native_gui_GetMessage(&message,filter)) {
        native_gui_TranslateMessage(&message);
        native_gui_DispatchMessage(&message);
    }
}

/* The player uses fixed 160x240 bounds. A failed window creation does
 * not run the success path which restores launcher visibility. */
RM_FN(native_mp3)
int native_mp3(int parent)
{
    (void)parent;
    native_gui_main_create create={
        .style=0x08000000u, .caption=0x2233ea4u, .callback=native_mp3_WindowProc,
        .right=159, .bottom=239, .background=native_gui_GetSysPixelIndex(15)
    };
    native_launcher_visibility(0,0);
    unsigned window=native_gui_CreateMainWindow(&create);
    if (window==~0u) return -1;
    dispatch(window);
    native_gui_MainWindowCleanup(window);
    native_launcher_visibility(1,0);
    return 1;
}

RM_FN(native_format_RunWindow)
int native_format_RunWindow(void)
{
    native_gui_main_create create={
        .style=0x28000000u, .caption=BBK_FORMAT_TEXT(title), .callback=native_format_WindowProc,
        .right=(int)(RM_W(BBK_SCREEN_WIDTH_ADDR)-1u), .bottom=(int)(RM_W(BBK_SCREEN_HEIGHT_ADDR)-1u),
        .background=native_gui_GetSysPixelIndex(8)
    };
    unsigned window=native_gui_CreateMainWindow(&create);
    native_gui_ShowWindow(window,16);
    dispatch(0);
    native_gui_MainWindowCleanup(window);
    return 0;
}

RM_FN(native_format)
int native_format(int parent)
{
    resource_login_info login;
    (void)parent;
    native_user_CopyLoginInfo(&login);
    if (login.user && !login.resource_access)
        return RM_MESSAGE_BOX(native_gui_desk_FirstVisible(),STATUS_TEXT(denied),LAUNCH_TEXT(warning),0x100000u);
    return native_format_RunWindow();
}

typedef struct {
    unsigned fields[2];
    char caption[20];
    int left,top,right,bottom;
    unsigned field44,style;
    int initial;
} option_spec;
_Static_assert(offsetof(option_spec,left)==28 && offsetof(option_spec,initial)==52,"options layout");

RM_FN(native_options_Choose)
int native_options_Choose(unsigned address)
{
    const volatile option_spec *options=(const volatile option_spec *)address;
    volatile int result=options->initial;
    native_gui_main_create create={
        .style=options->style, .caption=(unsigned)options->caption, .callback=native_options_WindowProc,
        .left=options->left, .top=options->top, .right=options->right, .bottom=options->bottom,
        .background=native_gui_GetSysPixelIndex(15), .additional_data=(unsigned)options
    };
    unsigned window=native_gui_CreateMainWindow(&create);
    if (window==~0u) return -1;
    native_gui_SetWindowAdditionalData2((int)window,(unsigned)&result);
    dispatch(window);
    native_gui_MainWindowCleanup(window);
    return result;
}
