/* SPDX-License-Identifier: Apache-2.0
 * Register views for the stock C33 board. Array subscripts reflect only
 * the physical byte offsets and channel strides seen in the firmware.
 * Read and write widths and every atomic bit operation remain explicit.
 */
#ifndef NATIVE_BOARD_REGISTERS_H
#define NATIVE_BOARD_REGISTERS_H

struct native_timer_registers {
    unsigned short first, second, reserved;
    unsigned char control, pad;
};
struct native_uart_registers {
    unsigned char tx, rx, status, control, mode;
};
struct native_interrupt_registers {
    unsigned char priority[16], enable[16], flags[16], route[16];
};
struct native_board_ports {
    unsigned char select[16], pins[16];
};
struct native_adc_registers {
    unsigned char input, setup, control;
};
struct native_lcd_config {
    unsigned char unlock, reserved[4], settings;
};
struct native_lcd_gate {
    unsigned char brightness, setup, reserved[30], levels[3];
};
struct native_lcd_axis {
    unsigned short first, second, reserved[3], third, fourth;
};
struct native_lcd_mode {
    unsigned short enable, format, reserved[6], control;
};
struct native_pen_bus {
    unsigned char lines, direction;
};
#define C33_REG_ADDR(item) ((unsigned)&(item))
#define C33_CLOCKS ((volatile unsigned char *)0x40140u)
/* The firmware accesses the RTC one byte at a time. In particular, the
 * two day registers are not an aligned halfword. Bytes 00 and 03 have no
 * proven driver access here. Keep the holes and the separate IRQ banks. */
struct native_rtc_registers {
    unsigned char reserved_00, counter_control, alarm_control, reserved_03;
    unsigned char second, minute, hour, day_lo, day_hi;
    unsigned char alarm_minute, alarm_hour, control;
};
#define C33_RTC (*(volatile struct native_rtc_registers *)0x40150u)
_Static_assert(sizeof(struct native_rtc_registers)==12 &&
               __builtin_offsetof(struct native_rtc_registers,counter_control)==1 &&
               __builtin_offsetof(struct native_rtc_registers,alarm_control)==2 &&
               __builtin_offsetof(struct native_rtc_registers,second)==4 &&
               __builtin_offsetof(struct native_rtc_registers,minute)==5 &&
               __builtin_offsetof(struct native_rtc_registers,hour)==6 &&
               __builtin_offsetof(struct native_rtc_registers,day_lo)==7 &&
               __builtin_offsetof(struct native_rtc_registers,day_hi)==8 &&
               __builtin_offsetof(struct native_rtc_registers,alarm_minute)==9 &&
               __builtin_offsetof(struct native_rtc_registers,alarm_hour)==10 &&
               __builtin_offsetof(struct native_rtc_registers,control)==11,
               "RTC byte register layout");
#define C33_UART_BAUD ((volatile unsigned char *)0x40168u)
#define C33_LAUNCHER_TIMER ((volatile unsigned char *)0x40178u)
#define C33_TONE_GATE ((volatile unsigned char *)0x40180u)
#define C33_TONE_SETUP (*(volatile unsigned char *)0x4019eu)
#define C33_UART (*(volatile struct native_uart_registers *)0x401e0u)
#define C33_ADC (*(volatile struct native_adc_registers *)0x40242u)
#define C33_ADC_ROUTE (*(volatile unsigned char *)0x4025fu)
#define C33_INTERRUPT (*(volatile struct native_interrupt_registers *)0x40260u)
#define C33_PORTS (*(volatile struct native_board_ports *)0x402c0u)
#define C33_TIMERS ((volatile struct native_timer_registers *)0x48180u)
#define BBK_PEN_BUS (*(volatile struct native_pen_bus *)0x300020u)
#define BBK_PEN_SELECT (*(volatile unsigned char *)0x300049u)
#define BBK_ADC_GATE (*(volatile unsigned char *)0x300f02u)
#define BBK_LCD_CONFIG (*(volatile struct native_lcd_config *)0x300f2fu)
#define BBK_LCD_GATE (*(volatile struct native_lcd_gate *)0x300f42u)
#define BBK_LCD_SETUP (*(volatile unsigned short *)0x380014u)
#define BBK_LCD_AXIS (*(volatile struct native_lcd_axis *)0x380040u)
#define BBK_LCD_MODE (*(volatile struct native_lcd_mode *)0x380200u)
#define BBK_LCD_LEVELS ((volatile unsigned *)0x380400u)

_Static_assert(sizeof(unsigned)==4 && sizeof(void *)==4 && sizeof(unsigned short)==2,"C33 width");
_Static_assert(sizeof(struct native_timer_registers)==8 &&
               __builtin_offsetof(struct native_timer_registers,control)==6,"timer stride");
_Static_assert(sizeof(struct native_uart_registers)==5 &&
               __builtin_offsetof(struct native_uart_registers,mode)==4,"UART byte registers");
_Static_assert(sizeof(struct native_interrupt_registers)==64 &&
               __builtin_offsetof(struct native_interrupt_registers,enable)==16 &&
               __builtin_offsetof(struct native_interrupt_registers,flags)==32 &&
               __builtin_offsetof(struct native_interrupt_registers,route)==48,"IRQ banks");
_Static_assert(__builtin_offsetof(struct native_board_ports,pins)==16,"port banks");
_Static_assert(__builtin_offsetof(struct native_lcd_config,settings)==5,"LCD setup offset");
_Static_assert(__builtin_offsetof(struct native_lcd_gate,levels)==32,"LCD gate offset");
_Static_assert(__builtin_offsetof(struct native_lcd_axis,third)==10,"LCD axis offset");
_Static_assert(__builtin_offsetof(struct native_lcd_mode,control)==16,"LCD mode offset");
#endif
