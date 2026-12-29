/* SPDX-License-Identifier: Apache-2.0 - SDK guiIal.h function fields. */
#ifndef GUI_LIFECYCLE_INPUT_H
#define GUI_LIFECYCLE_INPUT_H
#include "gui_lifecycle_internal.h"
#include "native_ial_record.h"
void native_gui_lifecycle_InputPointerInitNoop(void);
void native_gui_lifecycle_InputKeyboardInitialize(void);
void native_gui_lifecycle_InputTouchReset(void);
void native_gui_lifecycle_InputHardwareReset(void);
const signed char *native_gui_lifecycle_GetKeyboardState(void);
#endif
