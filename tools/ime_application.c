/* Test-side normal SDK window/idle callbacks and a real edit control. */
#include "native_gui_lifecycle.h"
#include "native_gui_control.h"
#include "native_gui_dialog.h"
#include "native_gui_focus.h"
#include "native_recovered_calls.h"
#include "native_subsystems.h"
#include "native_gui_ime.h"
#include "gui/guiMsg.h"
typedef unsigned U;
static volatile U *const state=(volatile U*)0x270b000u;
unsigned native_gui_CreateWindowEx(unsigned,unsigned,unsigned,unsigned,unsigned,int,int,int,int,unsigned,unsigned);
unsigned native_gui_GetWindowText(unsigned,unsigned,unsigned);
unsigned native_gui_GetWindowRect(unsigned,unsigned*);
int native_gui_DefaultMainWinProc(int,int,U,U);
static int receiver(int window,int message,U wp,U lp)
{
    if(message==0x7fd){++state[8];return 0;}
    if(message==0x11){state[3]=wp;++state[4];}
    if(message==0x7f7){state[5]=wp;state[6]=lp;++state[7];return 0;}
    if(message==0xb1)++state[9];
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}
_Static_assert(__builtin_types_compatible_p(__typeof__(&receiver),T_GUI_WndProc),"actual SDK application callback");
static void idle(T_MSG_pMsgQueue queue,T_BOOL is_return)
{(void)queue;(void)is_return;native_gui_PostMessage((int)state[0],0x7fd,0,0);}
_Static_assert(__builtin_types_compatible_p(__typeof__(&idle),T_MSG_IdleHandler),"actual SDK idle callback");

__attribute__((used,noinline)) U ime_test_setup(void)
{
    native_gui_main_create p;
    p.style=0x10400000u;p.exstyle=0;p.caption=(U)"IME consumer";p.menu=0;p.icon=0;p.host=0;
    p.callback=receiver;p.left=1;p.top=1;p.right=157;p.bottom=220;
    p.background=native_gui_GetWindowElementColor(33);p.additional_data=0;
    U h=native_gui_CreateMainWindow(&p);state[0]=h;
    if(!h||h==~0u)return 0;
    native_gui_ShowWindow(h,1);native_gui_UpdateWindow(h,1);
    U edit=native_gui_CreateWindowEx((U)"edit",(U)"",0x08010000u,0,100,4,8,144,22,h,0);
    state[1]=edit;if(!edit||edit==~0u)return 0;
    native_gui_SetFocus(edit);
    T_MSG_pMsgQueue q=(T_MSG_pMsgQueue)0x2293138u;state[2]=(U)q->OnIdle;q->OnIdle=idle;
    native_gui_InitIme();native_gui_SetImeFilter(63);return h;
}
__attribute__((used,noinline)) U ime_test_open(int mode)
{native_gui_SetCurIme(mode);return native_gui_OpenImeWindow((int)state[0]);}
__attribute__((used,noinline)) U ime_test_text(void)
{return native_gui_GetWindowText(state[1],0x270b100u,128);}
__attribute__((used,noinline)) void ime_test_click(int x,int y)
{
    /* Native down messages carry client coordinates; captured up messages
     * carry screen coordinates and are converted by the actual IME callback. */
    U h=*(volatile U*)0x238073cu,rect[4];native_gui_GetWindowRect(h,rect);
    native_gui_PostMessage((int)h,1,0,(U)(unsigned short)x|((U)(unsigned short)y<<16));
    native_gui_PostMessage((int)h,2,0,(U)(unsigned short)(x+(int)rect[0])|((U)(unsigned short)(y+(int)rect[1])<<16));
}
__attribute__((used,noinline)) void ime_test_message(int message,U wp,U lp)
{native_gui_PostMessage((int)*(volatile U*)0x238073cu,message,wp,lp);}
__attribute__((used,noinline)) void ime_test_cleanup(void)
{
    T_MSG_pMsgQueue q=(T_MSG_pMsgQueue)0x2293138u;q->OnIdle=(T_MSG_IdleHandler)state[2];
    U h=state[0];native_gui_DestroyAllControls(h);native_gui_DestroyMainWindow(h);
    native_gui_ThrowAwayMessages(h);native_gui_MainWindowCleanup(h);
}
