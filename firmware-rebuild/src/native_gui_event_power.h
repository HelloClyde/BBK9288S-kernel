/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_EVENT_POWER_H
#define NATIVE_GUI_EVENT_POWER_H
#include "gui_event_internal.h"
#include "native_gui_power_status.h"
#include "native_runtime_integer.h"
#include "native_audio_control.h"
unsigned native_gui_power_ReadCableStatus(void);
unsigned native_gui_power_SampleBatteryAdc(void);
unsigned native_gui_power_ReadBatteryAverage(void);
unsigned native_gui_GetTickCount(void);
void native_launcher_backlight_notify(unsigned);
#endif
