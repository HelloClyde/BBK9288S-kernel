/* SPDX-License-Identifier: Apache-2.0 - original status window contracts. */
#ifndef NATIVE_STATUS_WINDOW_H
#define NATIVE_STATUS_WINDOW_H
#include "native_launcher_flow.h"
#include "native_gui_font_lifecycle.h"
#include "rtc_driver_abi.h"
#include "runtime_format_abi.h"
#include "native_gui_power_status.h"
#define STATUS_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define STATUS_W(a) (*(volatile unsigned *)(unsigned)(a))
#define STATUS_B(a) (*(volatile unsigned char *)(unsigned)(a))
#define STATUS_S(a) (*(volatile short *)(unsigned)(a))
#define STATUS_H(a) (*(volatile unsigned short *)(unsigned)(a))
int native_status_proc(int,int,unsigned,unsigned);
unsigned native_launcher_shell_visible(void);
/* Real closed modal provider, separately recovered in status_clock.c. */
#include "native_status_clock.h"
#endif
