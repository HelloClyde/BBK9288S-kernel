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
int native_gui_SendMessage(int,int,unsigned,unsigned);
int native_gui_PostMessage(int,int,unsigned,unsigned);
int native_gui_PostQuitMessage(unsigned);
int native_gui_SendNotifyMessage(int,int,unsigned,unsigned);
unsigned native_gui_PeekPostMessage(native_message*,unsigned,unsigned,unsigned,unsigned);
unsigned native_runtime_isalpha(unsigned);
unsigned native_gui_ShowWindow(unsigned,int);
int native_runtime_strcmp(unsigned,unsigned);
int native_gui_class_info(unsigned,volatile struct native_gui_class_info*);
int native_gui_class_register(volatile struct native_gui_class_info*);
int native_gui_class_unregister(unsigned);
void native_gui_EmptyClipRgn(volatile struct native_gui_clip_region*);
unsigned native_gui_caption_alloc(int);
volatile struct native_gui_device_context *native_gui_GetClientDC(unsigned);
volatile struct native_gui_device_context *native_gui_GetDC(unsigned);
void native_gui_ReleaseDC(volatile struct native_gui_device_context*);
int native_gui_InvalidateRect(unsigned,const volatile struct native_gui_rectangle*,unsigned);
void native_gui_SetInstantPaint(unsigned);
unsigned native_runtime_signed_remainder(unsigned,unsigned);
void native_gui_MemToScreen(int,int,int,int);
#endif
