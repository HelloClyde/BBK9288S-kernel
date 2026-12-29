/* SPDX-License-Identifier: Apache-2.0
 * Private 9288S cold-boot call contracts. The task consumes no start code.
 * Its legacy entry returns R4=-1 on GUI init error, R4=0 on ordinary exit.
 */
#ifndef NATIVE_GUI_BOOT_H
#define NATIVE_GUI_BOOT_H
#include "native_subsystems.h"
#define BOOT_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define BOOT_B(a) (*(volatile unsigned char *)(unsigned)(a))
#define BOOT_H(a) (*(volatile unsigned short *)(unsigned)(a))
#define BOOT_W(a) (*(volatile unsigned *)(unsigned)(a))
int native_gui_task(int start_code);
unsigned native_gui_boot_ReadMarker(void);
void native_gui_boot_ConfigureTimer(void);
unsigned native_gui_boot_InitFlags(void);
void native_backlight_init(void);
int native_gui_boot_BatteryLimits(void);
unsigned native_gui_boot_Delay(unsigned);
int native_gui_boot_FormatProgress(int);
void native_gui_boot_InitRTC(void);
unsigned native_gui_boot_InitTouch(void);
unsigned native_gui_boot_ClearAlarmRecords(void);
int native_gui_boot_UserLogin(void);
unsigned native_gui_boot_CreateStart(void);
int native_gui_boot_LauncherLoop(void);
unsigned native_gui_boot_RegisterDictView(void);
void native_gui_power_RequestKeyTone(unsigned);
#endif
