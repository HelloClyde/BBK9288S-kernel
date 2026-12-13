/* SPDX-License-Identifier: Apache-2.0 - original main status construction. */
#ifndef NATIVE_STATUS_CONSTRUCTOR_H
#define NATIVE_STATUS_CONSTRUCTOR_H
#include "native_launcher.h"
#define STATUS_CTOR_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define STATUS_CTOR_W(a) (*(volatile unsigned *)(unsigned)(a))
int native_status_proc(int,int,unsigned,unsigned);
void native_status_main_create(volatile native_gui_main_create *);
unsigned native_status_create(void);
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_status_proc),__typeof__(((native_gui_main_create *)0)->callback)),"actual main status C callback type");
#endif
