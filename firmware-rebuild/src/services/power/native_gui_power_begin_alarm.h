/* SPDX-License-Identifier: Apache-2.0 - private original BeginAlarm boundary. */
#ifndef NATIVE_GUI_POWER_BEGIN_ALARM_H
#define NATIVE_GUI_POWER_BEGIN_ALARM_H
#include "alarm_service_abi.h"
#include "runtime_format_abi.h"
#include "native_input_draw.h"
#define BEGIN_ALARM_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define BEGIN_ALARM_ADDR(p) ((unsigned)(p))
#define BEGIN_ALARM_B(a) (*(volatile unsigned char *)(unsigned)(a))
#define BEGIN_ALARM_H(a) (*(volatile unsigned short *)(unsigned)(a))
#define BEGIN_ALARM_W(a) (*(volatile unsigned *)(unsigned)(a))

void native_gui_power_StopAlarmAudio(void);
int native_gui_power_AlarmFinished(int handle,int error);
int native_gui_power_LoadAlarmRecord(alarm_settings_record *,unsigned);
void native_gui_power_PlayDefaultAlarm(void);
void native_gui_power_PlayAlarmPath(const char *);
int native_gui_power_BeginAlarm(int);
#endif
