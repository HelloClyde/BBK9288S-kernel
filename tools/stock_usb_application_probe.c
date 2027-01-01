#include "native_stock_usb_application.h"
#include "gui/guiMsg.h"
typedef unsigned U;
static volatile U *const state=(volatile U*)0x270b000;
int native_gui_PostMessage(int,int,U,U);
static void stock_usb_test_idle(T_MSG_pMsgQueue queue,T_BOOL is_return)
{
    U h=*(volatile U*)0x23807a4;
    ++state[0];state[3]=(U)queue;state[4]=(U)is_return;
    if(h&&h!=~0u&&state[1]!=h){
        state[1]=h;state[2]=*(volatile U*)(h+116);
        native_gui_PostMessage((int)h,102,0,0);
    }
}
_Static_assert(__builtin_types_compatible_p(__typeof__(&stock_usb_test_idle),T_MSG_IdleHandler),"actual SDK OnIdle");
__attribute__((used,noinline)) U stock_usb_test_install(void)
{
    T_MSG_pMsgQueue q=(T_MSG_pMsgQueue)0x2293138;
    U previous=(U)q->OnIdle;q->OnIdle=stock_usb_test_idle;return previous;
}
__attribute__((used,noinline)) int stock_usb_test_run(void)
{
    return native_usb_disk(0);
}
