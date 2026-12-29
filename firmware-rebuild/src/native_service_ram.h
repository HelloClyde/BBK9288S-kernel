/* SPDX-License-Identifier: Apache-2.0
 * All original words are volatile and uninitialized until the corresponding
 * subsystem owns them. Reads of UART tx.count use both word and byte widths. */
#ifndef NATIVE_SERVICE_RAM_H
#define NATIVE_SERVICE_RAM_H
#include <stddef.h>
typedef struct { unsigned free, used; } native_heap_record_counts;
typedef struct { int handle; unsigned position, pending; } native_alarm_dispatch;
typedef struct { unsigned char x, y, width, height; } native_power_placement;
typedef struct { unsigned mode, error, open, threshold; } native_uart_configuration;
typedef struct { unsigned count; unsigned char bytes[256]; } native_uart_queue;
typedef struct { unsigned char in, out; } native_uart_positions;
_Static_assert(offsetof(native_heap_record_counts,used)==4,"heap counters");
_Static_assert(offsetof(native_alarm_dispatch,position)==4 && offsetof(native_alarm_dispatch,pending)==8,"alarm offsets");
_Static_assert(offsetof(native_power_placement,y)==1 && offsetof(native_power_placement,width)==2 &&
               offsetof(native_power_placement,height)==3,"power graphic rectangle");
_Static_assert(offsetof(native_uart_configuration,error)==4 && offsetof(native_uart_configuration,open)==8 &&
               offsetof(native_uart_configuration,threshold)==12,"UART settings");
_Static_assert(offsetof(native_uart_queue,bytes)==4 && sizeof(((native_uart_queue*)0)->bytes)==256,"UART queue span");
_Static_assert(offsetof(native_uart_positions,out)==1,"UART byte indices");
extern volatile unsigned native_gui_TickCount;
extern volatile native_heap_record_counts native_heap_RecordCounts;
extern volatile unsigned native_system_HaltPollCount;
extern volatile native_alarm_dispatch native_alarm_Dispatch;
extern volatile unsigned native_gui_BatteryLimits[4];
extern volatile unsigned native_gui_BootResetWord;
extern volatile native_power_placement native_gui_PowerGraphic;
extern volatile unsigned native_gui_BatteryReading;
extern volatile native_uart_configuration native_uart_Config;
extern volatile native_uart_queue native_uart_Transmit;
extern volatile native_uart_positions native_uart_TransmitIndices;
extern volatile native_uart_queue native_uart_Receive;
extern volatile native_uart_positions native_uart_ReceiveIndices;
extern volatile unsigned native_uart_Owner;

#endif
