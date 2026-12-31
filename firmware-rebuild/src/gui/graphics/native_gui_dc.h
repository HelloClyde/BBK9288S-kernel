/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_DC_H
#define NATIVE_GUI_DC_H
#include "native_subsystems.h"
typedef struct native_gui_device_context native_gui_device_context;
volatile native_gui_device_context *native_gui_CreatePrivateClientDC(native_addr32 window);
void native_gui_DeletePrivateDC(volatile native_gui_device_context *dc);
#endif
