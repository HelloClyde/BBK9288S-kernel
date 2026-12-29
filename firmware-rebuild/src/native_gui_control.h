/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_CONTROL_H
#define NATIVE_GUI_CONTROL_H
#include "native_gui_lifecycle.h"
#include "native_gui_class_records.h"
typedef struct {
    native_gui_window_fields common;
    native_addr32 previous_sibling;
    native_addr32 window_class;
} native_gui_control_fields;
_Static_assert(offsetof(native_gui_control_fields,window_class)==216,"control class");
_Static_assert(offsetof(native_gui_control_fields,previous_sibling)==212,"control previous sibling");
_Static_assert(sizeof(native_gui_control_fields)==220,"control allocator size");
#include "native_gui_window_calls.h"
#include "native_gui_message_calls.h"
#endif
