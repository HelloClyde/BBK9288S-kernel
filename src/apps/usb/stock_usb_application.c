/* SPDX-License-Identifier: Apache-2.0 - original builtin USB application.
 * Preserve the native create-failure quirk: task3 is suspended but standby
 * and alarm restoration occur only after the normal message-loop exit.
 */
#undef FN
#include "native_shell_windows.h"
#include "native_usb_window_ram.h"
#include "native_launcher_resources.h"
#include "native_stock_usb_application.h"
#include "native_audio_control.h"
#include "native_launcher_flow.h"
#include "native_boot_tasks.h"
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
        native_gui_MessageBox((int)BBK_STATUS_WINDOW,(const signed char *)STATUS_TEXT(denied),(const signed char *)LAUNCH_TEXT(warning),0x100000u);
        return 0;
    }
    (void)native_ros_rsm_tsk(BOOT_USB_TASK);
    if(status_ok&&status.IsRunning)(void)native_audio_CloseAll();
    (void)native_fs_flush_cache();native_resource_SetStandbyEnabled(0);native_rtc_DisableAlarmTime();
    native_gui_main_create create;native_launcher_usb_panel_create(&create);
    unsigned window=(unsigned)native_gui_CreateMainWindow(&create);
    native_usb_DiskWindow=window;
    if(window==0xffffffffu){(void)native_ros_sus_tsk(BOOT_USB_TASK);return -1;}
    native_message message;
    while(native_gui_GetMessage(&message,native_usb_DiskWindow)){
        (void)native_gui_TranslateMessage(&message);(void)native_gui_DispatchMessage(&message);
    }
    (void)native_gui_ThrowAwayMessages(native_usb_DiskWindow);
    native_gui_MainWindowCleanup(native_usb_DiskWindow);
    native_usb_DiskWindow=0;
    native_resource_SetStandbyEnabled(1);native_rtc_EnableAlarmTime();return 0;
}

__attribute__((used,aligned(4),section(".bss.native_usb_DiskWindow")))
__typeof__(native_usb_DiskWindow) native_usb_DiskWindow;
_Static_assert(sizeof(native_usb_DiskWindow)==4,"native_usb_DiskWindow extent");
