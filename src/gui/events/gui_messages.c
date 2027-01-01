/* SPDX-License-Identifier: Apache-2.0
 * Native message IDs verified from EXT+immediate pairs, not SDK guesses. */
#include "native_gui_control_messages.h"
#include "native_gui_hook_calls.h"
#include "native_desktop_requests.h"
#include "native_subsystems.h"
#define FN(name) __attribute__((section(".c_native_gui_" #name)))
FN(GetActiveWindow) native_addr32 native_gui_GetActiveWindow(void){return (unsigned)native_gui_SendMessage(0,BBK_MSG_GETACTIVEMAIN,0,0);}
FN(SetCapture) unsigned native_gui_SetCapture(native_addr32 a){return (unsigned)native_gui_SendMessage(0,BBK_MSG_SETCAPTURE,a,0);}
FN(GetCapture) unsigned native_gui_GetCapture(void){return (unsigned)native_gui_SendMessage(0,BBK_MSG_GETCAPTURE,0,0);}
FN(ReleaseCapture) void native_gui_ReleaseCapture(void){native_gui_SendMessage(0,BBK_MSG_SETCAPTURE,0,0);}
FN(GetWindowText) unsigned native_gui_GetWindowText(native_addr32 a,native_addr32 text,unsigned n){return (unsigned)native_gui_SendMessage(a,BBK_MSG_GETTEXT,n,text);}
FN(SetWindowText) unsigned native_gui_SetWindowText(native_addr32 a,native_addr32 text){return (unsigned)native_gui_SendMessage(a,BBK_MSG_SETTEXT,0,text)==0;}
FN(GetWindowClassInfo)
unsigned native_gui_GetWindowClassInfo(struct T_GUI_WndClass *info)
{
    return native_gui_SendMessage(0,BBK_MSG_CTRLCLASSDATAOP,NATIVE_CLASS_GET_INFO,(native_addr32)info)==0;
}
FN(SetWindowClassInfo)
unsigned native_gui_SetWindowClassInfo(const struct T_GUI_WndClass *info)
{
    return native_gui_SendMessage(0,BBK_MSG_CTRLCLASSDATAOP,NATIVE_CLASS_SET_INFO,(native_addr32)info)==0;
}
FN(SetTimer) unsigned native_gui_SetTimer(native_addr32 a,unsigned id,unsigned ticks){
    struct NativeTimerRequest request;
    request.window=a;
    request.id=id;
    request.ticks=ticks;
    return (unsigned)native_gui_SendMessage(0,DESK_SET_TIMER,0,(unsigned)&request);
}
FN(KillTimer) unsigned native_gui_KillTimer(native_addr32 a,unsigned id){
    struct NativeTimerRequest request;
    request.window=a;
    request.id=id;
    return (unsigned)native_gui_SendMessage(0,DESK_KILL_TIMER,0,(unsigned)&request);
}
