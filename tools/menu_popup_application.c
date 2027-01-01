/* Application-side test consumer: normal SDK window/menu callback ownership. */
#include "native_gui_control.h"
#include "native_gui_dialog.h"
#include "native_recovered_calls.h"
#include "native_gui_menu_lifecycle.h"
#include "gui/guiMsg.h"
typedef unsigned U;
static volatile U *const state=(volatile U*)0x270b000;
int native_gui_DefaultMainWinProc(int,int,unsigned,unsigned);
int native_gui_SendMessage(int,int,unsigned,unsigned);
int native_gui_PostMessage(int,int,unsigned,unsigned);
unsigned native_gui_backend_TrackMenuBar(unsigned,int);
unsigned native_gui_backend_TrackPopupMenu(unsigned,unsigned,int,int,unsigned);
static int receiver(int window,int message,unsigned wp,unsigned lp)
{
    if(message==0x7fd){++state[11];return 0;}
    if(message==0x120||message==0x121){++state[5];state[6]=wp;state[7]=(U)message;return 0;}
    if(message==0x40)++state[8];
    if(message==0x41)++state[9];
    if(message==0xfa){++state[10];return 0;}
    return native_gui_DefaultMainWinProc(window,message,wp,lp);
}
_Static_assert(__builtin_types_compatible_p(__typeof__(&receiver),T_GUI_WndProc),"actual SDK menu receiver callback");
static void menu_test_idle(T_MSG_pMsgQueue queue,T_BOOL is_return)
{(void)queue;(void)is_return;native_gui_PostMessage((int)state[0],0x7fd,0,0);}
_Static_assert(__builtin_types_compatible_p(__typeof__(&menu_test_idle),T_MSG_IdleHandler),"actual SDK idle input callback");
static int new_popup(const signed char *text)
{
    T_GUI_MenuItemInfo info={0};info.mask=0xff;info.TypeData=(int)(U)text;
    return native_gui_CreatePopupMenu(&info);
}
static void append(int menu,const signed char *text,int id,unsigned flags,unsigned status,int submenu)
{
    T_GUI_MenuItemInfo info={0};info.mask=0xff;info.type=flags;info.state=status;
    info.id=id;info.TypeData=(int)(U)text;info.hSubMenu=submenu;
    native_gui_InsertMenuItem(menu,-1,1,&info);
}
__attribute__((used,noinline)) unsigned menu_test_setup(void)
{
    int bar=native_gui_CreateMenu(),a=new_popup((const signed char*)"File"),b=new_popup((const signed char*)"Tools"),sub=new_popup((const signed char*)"More");
    int sub2=new_popup((const signed char*)"Further"),sub3=new_popup((const signed char*)"Again");
    append(sub3,(const signed char*)"Leaf",204,0,0,0);
    append(sub2,(const signed char*)"Again",203,0,0,sub3);
    append(sub,(const signed char*)"Deep",201,0,0,0);
    append(sub,(const signed char*)"Further",202,0,0,sub2);
    append(a,(const signed char*)"Open\tF1",101,0,8,0);
    append(a,(const signed char*)"Disabled",102,0,0xb,0);
    append(a,(const signed char*)"",0,0x800,0,0);
    append(a,(const signed char*)"More",103,0,0,sub);
    append(a,(const signed char*)"Exit",104,0,0,0);
    append(b,(const signed char*)"Tool",301,0,0,0);
    append(bar,(const signed char*)"File",401,0,0,a);
    append(bar,(const signed char*)"Tools",402,0,0,b);
    native_gui_main_create p;
    p.style=0x10400000;p.exstyle=0;p.caption=(unsigned)"Menu consumer";p.menu=(unsigned)bar;p.icon=0;p.callback=receiver;
    p.left=1;p.top=1;p.right=157;p.bottom=220;p.background=native_gui_GetWindowElementColor(33);p.additional_data=0;p.host=0;
    unsigned h=native_gui_CreateMainWindow(&p);state[0]=h;state[1]=(U)bar;state[2]=(U)a;state[3]=(U)b;state[4]=(U)sub;
    if(h){native_gui_ShowWindow(h,1);native_gui_UpdateWindow(h,1);T_MSG_pMsgQueue q=(T_MSG_pMsgQueue)0x2293138;state[13]=(U)q->OnIdle;q->OnIdle=menu_test_idle;}return h;
}
__attribute__((used,noinline)) void menu_test_cleanup(void)
{
    T_MSG_pMsgQueue q=(T_MSG_pMsgQueue)0x2293138;q->OnIdle=(T_MSG_IdleHandler)state[13];
    unsigned h=state[0];native_gui_SendMessage(0,0xfc,0,0);
    native_gui_SetMenu((int)h,0);
    native_gui_DestroyAllControls(h);native_gui_DestroyMainWindow(h);native_gui_ThrowAwayMessages(h);native_gui_MainWindowCleanup(h);
    native_gui_DestroyMenu((int)state[1]);
}
__attribute__((used,noinline)) unsigned menu_test_open(unsigned mode,unsigned flags,int x,int y)
{
    if(mode<2)return native_gui_backend_TrackMenuBar(state[0],(int)mode);
    return native_gui_backend_TrackPopupMenu(state[2],flags,x,y,state[0]);
}
