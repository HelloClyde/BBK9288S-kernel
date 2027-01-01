/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_CONTROL_H
#define NATIVE_GUI_CONTROL_H
#include "native_gui_lifecycle.h"
#include "native_gui_class_records.h"
typedef struct {
    native_gui_window_fields common;
    native_addr32 previous_sibling;
    native_gui_class_record *window_class;
} native_gui_control_fields;
_Static_assert(offsetof(native_gui_control_fields,window_class)==216,"control class");
_Static_assert(offsetof(native_gui_control_fields,previous_sibling)==212,"control previous sibling");
_Static_assert(sizeof(native_gui_control_fields)==220,"control allocator size");
_Static_assert(offsetof(native_gui_control_fields,window_class)==
               offsetof(struct NativeWindowFields,link.control.class_record),
               "control class pointer versus address model");
_Static_assert(__builtin_types_compatible_p(__typeof__(((native_gui_class_record*)0)->callback),
               __typeof__(((native_gui_control_fields*)0)->common.callback)),
               "registered class and instance procedure");
#include "native_gui_window_calls.h"
#include "native_gui_message_calls.h"
#endif
