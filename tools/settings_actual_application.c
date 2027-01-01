/* Normal application inputs for Settings. No target CPU/frame manipulation. */
#include "native_gui_control.h"
#include "native_gui_dialog.h"
#include "native_gui_menu_lifecycle.h"
#include "gui/guiMsg.h"
typedef unsigned U;
static volatile U *const state=(volatile U*)0x270b000;
int native_gui_DefaultMainWinProc(int,int,U,U);
int native_gui_SendMessage(int,int,U,U);
int native_gui_PostMessage(int,int,U,U);
U native_gui_GetActiveWindow(void);
int native_gui_messagebox_Proc(int,int,U,U);
static int settings_test_receiver(int window,int message,U wp,U lp)
{
    if(message==0x7fc){++state[7];return 0;}
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}
_Static_assert(__builtin_types_compatible_p(__typeof__(&settings_test_receiver),T_GUI_WndProc),"actual SDK parent WndProc");
static void settings_test_idle(T_MSG_pMsgQueue queue,T_BOOL is_return)
{
    U h=native_gui_GetActiveWindow();++state[3];state[4]=h;
    state[5]=(U)queue;state[6]=(U)is_return;
    if(state[3]>16){state[8]=0xbad;return;}
    /* The actual CreateMainWindow callback field is the producer witness.
     * Only the MessageBox created by the product receives this normal key. */
    if(h&&*(volatile U*)(h+116)==(U)native_gui_messagebox_Proc){
        ++state[9];native_gui_PostMessage((int)h,0x11,state[2]==6?'y':'n',0);
    }else if(state[0])native_gui_PostMessage((int)state[0],0x7fc,0,0);
}
_Static_assert(__builtin_types_compatible_p(__typeof__(&settings_test_idle),T_MSG_IdleHandler),"actual SDK OnIdle callback");
__attribute__((used,noinline)) U settings_test_setup(void)
{
    native_gui_main_create p={0};
    p.style=0x10000000;p.caption=(U)"Settings consumer";p.callback=settings_test_receiver;
    p.left=0;p.top=0;p.right=159;p.bottom=219;
    p.background=native_gui_GetWindowElementColor(33);
    U h=native_gui_CreateMainWindow(&p);state[0]=h;
    if(h&&h!=~0u){
        native_gui_ShowWindow(h,1);native_gui_UpdateWindow(h,1);
        T_MSG_pMsgQueue q=(T_MSG_pMsgQueue)0x2293138;
        state[1]=(U)q->OnIdle;q->OnIdle=settings_test_idle;
    }
    return h;
}
__attribute__((used,noinline)) void settings_test_cleanup(void)
{
    T_MSG_pMsgQueue q=(T_MSG_pMsgQueue)0x2293138;
    q->OnIdle=(T_MSG_IdleHandler)state[1];
    U h=state[0];native_gui_DestroyAllControls(h);native_gui_DestroyMainWindow(h);
    native_gui_ThrowAwayMessages(h);native_gui_MainWindowCleanup(h);
}
