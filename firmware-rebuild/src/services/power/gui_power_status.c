/* SPDX-License-Identifier: Apache-2.0
 * Complete originals020434FC..0204357E and02067324..0206732C.
 * No power/CPU transition is performed here. */
#include "native_status_messages.h"
#include "native_shell_resources.h"
#include "native_power_display_ram.h"
#include "native_service_ram.h"
#include "native_gui_power_status.h"
#define STATUS_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define STATUS_WORD(a) (*(volatile unsigned *)(a))
STATUS_FN(native_gui_power_SelectStatusGraphic)
void native_gui_power_SelectStatusGraphic(unsigned raw_kind)
{
    unsigned kind=(unsigned char)raw_kind;
    switch(kind){
    case 0:
        PWR_DISPLAY.blink_enabled=1;
        PWR_DISPLAY.battery_image=BBK_SHELL_IMAGE(battery_0);
        break;
    case 1:
        PWR_DISPLAY.blink_enabled=1;
        PWR_DISPLAY.battery_image=BBK_SHELL_IMAGE(battery_1);
        break;
    case 2:
        PWR_DISPLAY.blink_enabled=0;
        PWR_DISPLAY.battery_image=BBK_SHELL_IMAGE(battery_1);
        break;
    case 3:
        PWR_DISPLAY.blink_enabled=0;
        PWR_DISPLAY.battery_image=BBK_SHELL_IMAGE(battery_3);
        break;
    case 4:
        PWR_DISPLAY.blink_enabled=0;
        PWR_DISPLAY.battery_image=BBK_SHELL_IMAGE(battery_4);
        break;
    }
    unsigned window=PWR_WINDOW;
    if(window)(void)native_gui_PostMessage((int)window,STATUS_REDRAW_POWER_OR_CLOCK,0,0);
}
STATUS_FN(native_gui_power_AlarmPending)
unsigned native_gui_power_AlarmPending(void)
{
    return native_alarm_Dispatch.pending;
}
