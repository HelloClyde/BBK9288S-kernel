/* SPDX-License-Identifier: Apache-2.0
 * Battery guard called before starting power-intensive activity. */
#include "native_service_ram.h"
#include "native_battery_state.h"
#include "native_gui_event_power.h"
#include "native_gui_power_guard.h"

#define POWER_GUARD_LIMIT (native_gui_BatteryLimits[1])

__attribute__((used,noinline,section(".c_native_gui_power_CheckBattery")))
int native_gui_power_CheckBattery(void)
{
    if((unsigned char)native_gui_power_ReadCableStatus()){
        native_gui_BatteryState=0;
        return 1;
    }
    /* On battery an accepted sample leaves the prior state alone. */
    volatile unsigned sample=native_gui_power_ReadBatteryAverage();
    (void)sample;
    unsigned value=sample;
    if(value>POWER_GUARD_LIMIT)return 1;
    native_gui_power_SelectStatusGraphic(2);
    native_gui_BatteryState=2;
    (void)native_audio_CloseAll();
    native_gui_event_backend_680B8(3);
    return 0;
}
