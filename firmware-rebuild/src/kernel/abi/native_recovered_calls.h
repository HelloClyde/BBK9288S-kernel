/* SPDX-License-Identifier: Apache-2.0
 * Shared recovered-provider C contracts. Integer address storage remains
 * explicit at call sites; pointer ABI is not re-declared as an integer.
 */
#ifndef NATIVE_RECOVERED_CALLS_H
#define NATIVE_RECOVERED_CALLS_H
#include "native_subsystems.h"
struct native_gui_class_info;
struct native_gui_clip_region;
struct native_gui_device_context;
struct native_gui_rectangle;
#include "native_gui_message_calls.h"
unsigned native_gui_PeekPostMessage(native_message*,unsigned,unsigned,unsigned,unsigned);
unsigned native_runtime_isalpha(unsigned);
#include "native_runtime_bytes.h"
int native_gui_class_info(unsigned,volatile struct native_gui_class_info*);
int native_gui_class_register(volatile struct native_gui_class_info*);
int native_gui_class_unregister(unsigned);
void native_gui_EmptyClipRgn(volatile struct native_gui_clip_region*);
#include "native_gui_window_calls.h"
volatile struct native_gui_device_context *native_gui_GetClientDC(unsigned);
volatile struct native_gui_device_context *native_gui_GetDC(unsigned);
void native_gui_ReleaseDC(volatile struct native_gui_device_context*);
int native_gui_InvalidateRect(unsigned,const volatile struct native_gui_rectangle*,unsigned);
void native_gui_SetInstantPaint(unsigned);
#include "native_runtime_integer.h"
void native_gui_MemToScreen(int,int,int,int);
#endif
