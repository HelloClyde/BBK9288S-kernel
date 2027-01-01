#undef FN
#include "native_launcher_font_reload.h"
#include "native_gui_control.h"
#include "native_gui_dialog.h"
#include "native_gui_menu_lifecycle.h"
#include "fs_mutation_abi.h"
#include "gui/guiMsg.h"
typedef unsigned U;
static volatile U *const state=(volatile U*)0x270b000;
int native_gui_DefaultMainWinProc(int,int,U,U);
int native_gui_PostMessage(int,int,U,U);
U native_gui_GetActiveWindow(void);
int native_gui_messagebox_Proc(int,int,U,U);
static int font_reload_parent(int h,int message,U wp,U lp)
{
    if(message==0x7fc)return 0;
    return native_gui_DefaultMainWinProc(h,message,wp,lp);
}
_Static_assert(__builtin_types_compatible_p(__typeof__(&font_reload_parent),T_GUI_WndProc),"actual SDK WndProc");
static void font_reload_idle(T_MSG_pMsgQueue queue,T_BOOL is_return)
{
    U h=native_gui_GetActiveWindow();++state[3];state[4]=(U)queue;state[5]=(U)is_return;
    if(h&&*(volatile U*)(h+116)==(U)native_gui_messagebox_Proc){
        ++state[6];native_gui_PostMessage((int)h,0x11,27,0);
    }else if(state[0])native_gui_PostMessage((int)state[0],0x7fc,0,0);
}
_Static_assert(__builtin_types_compatible_p(__typeof__(&font_reload_idle),T_MSG_IdleHandler),"actual SDK OnIdle");
__attribute__((used,noinline)) U font_reload_test_setup(void)
{
    native_gui_main_create p={0};p.style=0x10000000;p.caption=(U)"Font reload consumer";p.callback=font_reload_parent;
    p.left=0;p.top=0;p.right=159;p.bottom=219;p.background=native_gui_GetWindowElementColor(33);
    U h=native_gui_CreateMainWindow(&p);state[0]=h;
    if(h&&h!=~0u){T_MSG_pMsgQueue q=(T_MSG_pMsgQueue)0x2293138;state[1]=(U)q->OnIdle;q->OnIdle=font_reload_idle;}
    return h;
}
__attribute__((used,noinline)) U font_reload_test_open_old(void)
{
    U file=(U)native_fs_fopen((const char*)0x222f954,(const char*)0x222f980);
    *(volatile U*)0x2380488=file;return file;
}
__attribute__((used,noinline)) void font_reload_test_call(U window)
{
    native_launcher_ReloadFontAndPen(window);++state[7];
}
__attribute__((used,noinline)) void font_reload_test_cleanup(void)
{
    U file=*(volatile U*)0x2380488;
    if(file)(void)native_fs_fclose((struct u_FAT_FILE*)file);
    *(volatile U*)0x2380488=0;
    T_MSG_pMsgQueue q=(T_MSG_pMsgQueue)0x2293138;q->OnIdle=(T_MSG_IdleHandler)state[1];
    U h=state[0];native_gui_DestroyAllControls(h);native_gui_DestroyMainWindow(h);native_gui_ThrowAwayMessages(h);native_gui_MainWindowCleanup(h);
}
