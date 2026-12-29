/* SPDX-License-Identifier: Apache-2.0
 * Stock full-screen help. Help2 shares the Help window procedure, while
 * retaining its own shell/home restoration policy and full-screen bounds. */
#include "native_launcher_state.h"
#include "native_gui_core_resources.h"
#include "native_download_dictionary.h"
#include "native_gui_messagebox.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#include "native_gui_help_state.h"
extern volatile int native_gui_screen_width,native_gui_screen_height;
unsigned native_launcher_shell_visible(void);
void native_launcher_visibility(unsigned,unsigned);
int native_gui_help_Proc(int,int,unsigned,unsigned);

_Static_assert(offsetof(native_gui_main_create,callback)==24 &&
               offsetof(native_gui_window_fields,callback)==116,"callback propagation");
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_gui_help_Proc),native_proc4),
               "help procedure ABI");

FN(native_launcher_home_visible)
unsigned native_launcher_home_visible(void)
{
    return native_launcher_home_flag;
}

FN(native_gui_help_BuildFullScreen)
void native_gui_help_BuildFullScreen(volatile native_gui_main_create *info)
{
    info->style=0x28000000u;
    info->exstyle=0;
    info->caption=GUI_STARTUP_TEXT(help_caption);
    info->menu=0;
    info->icon=0;
    info->callback=native_gui_help_Proc;
    info->left=0;
    info->top=0;
    info->right=(int)((unsigned)native_gui_screen_width-1u);
    info->bottom=(int)((unsigned)native_gui_screen_height-1u);
    info->background=native_gui_GetSysPixelIndex(15);
    info->additional_data=0;
    info->host=0;
}

FN(native_gui_Help2)
void native_gui_Help2(int parent,unsigned char *text)
{
    if(!text)return;
    unsigned shell=native_launcher_shell_visible();
    unsigned home=native_launcher_home_visible();
    if(shell)native_launcher_visibility(0,0);
    native_gui_ShowWindow((unsigned)parent,0);
    unsigned filtered=native_gui_messagebox_InputFiltered();
    if(filtered)native_gui_messagebox_CloseIME();

    native_gui_main_create info;
    native_message message;
    native_gui_help_BuildFullScreen(&info);
    unsigned window=native_gui_CreateMainWindow(&info);
    /* The original early return does not undo the initial hide or IME close. */
    if(window==~0u)return;
    native_gui_help_text=text;
    native_gui_SendMessage((int)native_gui_help_child,0x134,0,(unsigned)text);
    while(native_gui_GetMessage(&message,0)){
        native_gui_TranslateMessage(&message);
        native_gui_DispatchMessage(&message);
    }
    native_gui_MainWindowCleanup(window);
    if(parent){
        native_gui_ShowWindow((unsigned)parent,0x100);
        native_gui_InvalidateRect((unsigned)parent,0,1);
    }
    if(filtered)(void)native_launcher_restore_input();
    if(shell || home)native_launcher_visibility(shell,home);
}
