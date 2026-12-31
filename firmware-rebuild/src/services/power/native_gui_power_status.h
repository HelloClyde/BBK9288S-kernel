/* SPDX-License-Identifier: Apache-2.0 - original private power suppliers. */
#ifndef NATIVE_GUI_POWER_STATUS_H
#define NATIVE_GUI_POWER_STATUS_H
#include "native_subsystems.h"
void native_gui_power_SelectStatusGraphic(unsigned raw_kind);
unsigned native_gui_power_AlarmPending(void);
#endif
