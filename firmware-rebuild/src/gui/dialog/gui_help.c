/* SPDX-License-Identifier: Apache-2.0 - original SDK Help1 and its window. */
#include "native_modal_layout.h"
#include "native_screen_layout.h"
#include "native_gui_core_resources.h"
#include "native_download_dictionary.h"
#include "native_gui_messagebox.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#include "native_gui_help_state.h"

__attribute__((used,aligned(4),section(".bss.native_gui_help_child")))
volatile unsigned native_gui_help_child;
__attribute__((used,aligned(4),section(".bss.native_gui_help_text")))
unsigned char *volatile native_gui_help_text;
__attribute__((used,aligned(4),section(".bss.native_gui_builtin_aux")))
volatile int native_gui_builtin_aux;

_Static_assert(BBK_DESKTOP_INIT_ADDR+__builtin_offsetof(struct BbkDesktopStartup,builtin_aux)==0x23806dcu,
               "desktop auxiliary word");
_Static_assert(sizeof(native_gui_help_child)==4 && sizeof(native_gui_help_text)==4,
               "shared Help state");
int native_gui_help_Proc(int,int,unsigned,unsigned);
FN(native_gui_help_BuildMain)
void native_gui_help_BuildMain(volatile native_gui_main_create *info)
{
    info->style=HELP_WINDOW_STYLE;info->exstyle=0;info->caption=GUI_STARTUP_TEXT(help_caption);
    info->menu=0;info->icon=0;info->host=0;info->callback=native_gui_help_Proc;
    info->left=0;info->top=0;info->right=(int)((unsigned)native_gui_screen_width-1u);
    info->bottom=(int)((unsigned)native_gui_screen_height-HELP_STATUS_HEIGHT-1u);
    info->background=native_gui_GetSysPixelIndex(15);info->additional_data=0;
}
FN(native_gui_help_Proc)
int native_gui_help_Proc(int window,int message,unsigned wp,unsigned lp)
{
    switch((unsigned)message){
    case BBK_MSG_CREATE:{
        Rect bounds;native_gui_GetClientRect((unsigned)window,(unsigned*)&bounds);
        native_gui_help_child=native_gui_CreateWindowEx(GUI_STARTUP_TEXT(help_class),GUI_STARTUP_TEXT(blank),HELP_EDIT_STYLE,0,HELP_EDIT_ID,0,0,
            (int)((unsigned)bounds.right+1u),(int)((unsigned)bounds.bottom+1u),(unsigned)window,0);
        native_gui_SetFocus(native_gui_help_child);
        native_gui_SendMessage((int)native_gui_help_child,BBK_MSG_SETTEXT,0,GUI_STARTUP_TEXT(blank));break;
    }
    case BBK_MSG_KEYDOWN:
        if(wp==BBK_SCANCODE_CURSORBLOCKLEFT)wp=BBK_SCANCODE_PAGEUP;
        else if(wp==BBK_SCANCODE_CURSORBLOCKRIGHT)wp=BBK_SCANCODE_PAGEDOWN;
        else if(wp==BBK_SCANCODE_ESCAPE)native_gui_SendMessage(window,BBK_MSG_CLOSE,0,0);
        break;
    case BBK_MSG_LBUTTONUP:case BBK_MSG_MOUSEMOVE:case HELP_NCLBUTTONUP:case DESK_MSG_NCMOUSEMOVE:native_gui_builtin_aux=0;break;
    case BBK_MSG_CLOSE:
        native_gui_DestroyControl(native_gui_help_child);native_gui_DestroyMainWindow((unsigned)window);
        native_gui_PostQuitMessage((unsigned)window);return 0;
    }
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}
FN(native_gui_Help)
void native_gui_Help(int parent,unsigned char *help_string)
{
    if(!help_string)return;
    native_gui_ShowWindow((unsigned)parent,BBK_SW_HIDE);
    unsigned filtered=native_gui_messagebox_InputFiltered();
    if(filtered)native_gui_messagebox_CloseIME();
    native_gui_main_create info;native_message message;
    native_gui_help_BuildMain(&info);unsigned window=native_gui_CreateMainWindow(&info);
    /* The factory does not restore the hidden parent on creation failure. */
    if(window==0xffffffffu)return;
    native_gui_help_text=help_string;
    native_gui_SendMessage((int)native_gui_help_child,BBK_MSG_SETTEXT,0,(unsigned)help_string);
    while(native_gui_GetMessage(&message,0)){
        native_gui_TranslateMessage(&message);native_gui_DispatchMessage(&message);
    }
    native_gui_MainWindowCleanup(window);
    if(parent){native_gui_ShowWindow((unsigned)parent,BBK_SW_SHOWNORMAL);native_gui_InvalidateRect((unsigned)parent,0,1);}
    if(filtered)(void)native_launcher_restore_input();
}
