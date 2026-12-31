/* SPDX-License-Identifier: Apache-2.0 - genuine clock modal C closure. */
#ifndef NATIVE_STATUS_CLOCK_H
#define NATIVE_STATUS_CLOCK_H
#include "native_launcher_flow.h"
#include "rtc_driver_abi.h"
#include "runtime_format_abi.h"
#include "native_gui_text_font.h"
#define STATUS_CLOCK_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define STATUS_CLOCK_W(a) (*(volatile unsigned *)(unsigned)(a))
#define STATUS_CLOCK_B(a) (*(volatile unsigned char *)(unsigned)(a))
void native_status_clock_create(volatile native_gui_main_create *,unsigned);
int native_status_clock_proc(int,int,unsigned,unsigned);
int native_status_backend_42C30(unsigned);
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_status_clock_proc),__typeof__(((native_gui_main_create *)0)->callback)),"actual typed clock WindowProc field");
_Static_assert(sizeof(native_gui_main_create)==52&&sizeof(native_message)==28&&offsetof(native_gui_main_create,callback)==24&&offsetof(native_gui_main_create,host)==20,"actual constructor/message object layout");
#endif
