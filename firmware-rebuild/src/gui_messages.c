/* SPDX-License-Identifier: Apache-2.0
 * Native message IDs verified from EXT+immediate pairs, not SDK guesses. */
#include "native_subsystems.h"
#define FN(name) __attribute__((section(".c_native_gui_" #name)))
FN(GetActiveWindow) native_addr32 native_gui_GetActiveWindow(void){return (unsigned)native_gui_SendMessage(0,0xf4,0,0);}
FN(SetCapture) unsigned native_gui_SetCapture(native_addr32 a){return (unsigned)native_gui_SendMessage(0,0xf8,a,0);}
FN(GetCapture) unsigned native_gui_GetCapture(void){return (unsigned)native_gui_SendMessage(0,0xf9,0,0);}
FN(ReleaseCapture) void native_gui_ReleaseCapture(void){native_gui_SendMessage(0,0xf8,0,0);}
FN(GetWindowText) unsigned native_gui_GetWindowText(native_addr32 a,native_addr32 text,unsigned n){return (unsigned)native_gui_SendMessage(a,0x133,n,text);}
FN(SetWindowText) unsigned native_gui_SetWindowText(native_addr32 a,native_addr32 text){return (unsigned)native_gui_SendMessage(a,0x134,0,text)==0;}
FN(GetWindowClassInfo) int native_gui_GetWindowClassInfo(void *info){return (unsigned)native_gui_SendMessage(0,0x16c,1,(unsigned)info)==0;}
FN(SetWindowClassInfo) int native_gui_SetWindowClassInfo(void *info){return (unsigned)native_gui_SendMessage(0,0x16c,2,(unsigned)info)==0;}
FN(SetTimer) unsigned native_gui_SetTimer(native_addr32 a,unsigned id,unsigned ticks){
    unsigned request[4];request[0]=a;request[1]=id;request[2]=ticks;
    return (unsigned)native_gui_SendMessage(0,0x162,0,(unsigned)request);
}
FN(KillTimer) unsigned native_gui_KillTimer(native_addr32 a,unsigned id){
    unsigned request[4];request[0]=a;request[1]=id;
    return (unsigned)native_gui_SendMessage(0,0x163,0,(unsigned)request);
}
