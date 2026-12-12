/* SPDX-License-Identifier: Apache-2.0 - original builtin USB application.
 * Preserve the native create-failure quirk: task3 is suspended but standby
 * and alarm restoration occur only after the normal message-loop exit.
 */
#undef FN
#include "native_stock_usb_application.h"
#include "native_audio_control.h"
#include "native_launcher_flow.h"
#include "resource_manager_abi.h"
#include "rtc_driver_abi.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
FN(native_usb_disk)
int native_usb_disk(int parent)
{
    (void)parent;
    native_audio_status status;
    short status_ok=native_audio_GetStatus(0,&status);
    unsigned char permitted=native_resource_HasPermission();
    if(!permitted){
        native_gui_MessageBox((int)L_W(0x2380668u),(const signed char *)0x21e59f0u,(const signed char *)0x21e5944u,0x100000u);
        return 0;
    }
    (void)native_ros_rsm_tsk(3);
    if(status_ok&&status.IsRunning)(void)native_audio_CloseAll();
    (void)native_fs_flush_cache();native_resource_SetStandbyEnabled(0);native_rtc_DisableAlarmTime();
    native_gui_main_create create;native_launcher_usb_panel_create(&create);
    unsigned window=(unsigned)native_gui_CreateMainWindow(&create);
    L_W(0x23807a4u)=window;
    if(window==0xffffffffu){(void)native_ros_sus_tsk(3);return -1;}
    native_message message;
    while(native_gui_GetMessage(&message,L_W(0x23807a4u))){
        (void)native_gui_TranslateMessage(&message);(void)native_gui_DispatchMessage(&message);
    }
    (void)native_gui_ThrowAwayMessages(L_W(0x23807a4u));
    native_gui_MainWindowCleanup(L_W(0x23807a4u));L_W(0x23807a4u)=0;
    native_resource_SetStandbyEnabled(1);native_rtc_EnableAlarmTime();return 0;
}
