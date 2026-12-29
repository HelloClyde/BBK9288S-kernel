/* SPDX-License-Identifier: Apache-2.0 - original touch controller setup.
 * The NOP windows and indivisible port operations are CPU timing/IO only.
 * Command generation, sampling, bookkeeping and calibration remain in C.
 */
#include "native_retained_ram.h"
#include "native_key_scan_ram.h"
#include "native_touch_state.h"
#include "native_board_registers.h"
#include "native_pointer_state.h"
#include "native_gui_boot.h"
#include "native_calibration_sampler.h"
#include "physical_read_cpu.h"

static __attribute__((always_inline)) inline void touch_settle(void)
{
    __asm__ volatile("nop\n\tnop\n\tnop\n\tnop\n\tnop\n\t"
                     "nop\n\tnop\n\tnop\n\tnop\n\tnop":::"memory");
}

BOOT_FN(native_gui_boot_TouchCommand)
void native_gui_boot_TouchCommand(unsigned command)
{
    command=(unsigned char)command;
    touch_settle();
    for(unsigned i=0;i<8;i++){
        physical_atomic_clear(C33_REG_ADDR(BBK_PEN_BUS.lines),7);
        touch_settle();
        if(command&0x80u)C33_PORTS.pins[5]|=8;
        else C33_PORTS.pins[5]&=0xf7;
        touch_settle();
        command=(unsigned char)(command<<1);
        physical_atomic_set(C33_REG_ADDR(BBK_PEN_BUS.lines),7);
        touch_settle();
    }
    physical_atomic_clear(C33_REG_ADDR(C33_PORTS.pins[5]),3);
    physical_atomic_clear(C33_REG_ADDR(BBK_PEN_BUS.lines),7);
    touch_settle();
    physical_atomic_set(C33_REG_ADDR(BBK_PEN_BUS.lines),7);
    touch_settle();
    physical_atomic_clear(C33_REG_ADDR(BBK_PEN_BUS.lines),7);
}

BOOT_FN(native_gui_boot_TouchRead)
unsigned native_gui_boot_TouchRead(void)
{
    unsigned value=0;
    touch_settle();
    physical_atomic_clear(C33_REG_ADDR(BBK_PEN_BUS.lines),7);
    for(unsigned i=0;i<12;i++){
        touch_settle();
        BBK_PEN_BUS.lines|=0x80u;
        if(BBK_PEN_BUS.lines&0x10u)value|=1;
        value=(unsigned short)(value<<1);
        touch_settle();
        physical_atomic_clear(C33_REG_ADDR(BBK_PEN_BUS.lines),7);
        touch_settle();
    }
    for(unsigned i=0;i<3;i++){
        BBK_PEN_BUS.lines|=0x80u;
        touch_settle();
        physical_atomic_clear(C33_REG_ADDR(BBK_PEN_BUS.lines),7);
    }
    return value;
}

BOOT_FN(native_gui_boot_TouchPins)
void native_gui_boot_TouchPins(void)
{
    BBK_PEN_SELECT&=0x3c;
    BBK_PEN_SELECT|=0x41;
    physical_atomic_set(C33_REG_ADDR(BBK_PEN_BUS.direction),7);
    physical_atomic_clear(C33_REG_ADDR(BBK_PEN_BUS.direction),4);
    BBK_PEN_BUS.lines|=0x90;
    C33_PORTS.pins[4]&=0xf4;
    physical_atomic_clear(C33_REG_ADDR(C33_PORTS.pins[15]),1);
    physical_atomic_clear(C33_REG_ADDR(C33_PORTS.pins[6]),0);
    C33_PORTS.pins[6]|=0x0a;
    C33_PORTS.pins[5]|=0x0b;
    physical_atomic_clear(C33_REG_ADDR(C33_INTERRUPT.enable[7]),4);
    physical_atomic_clear(C33_REG_ADDR(C33_PORTS.pins[0]),6);
    physical_atomic_clear(C33_REG_ADDR(C33_PORTS.pins[15]),6);
    physical_atomic_clear(C33_REG_ADDR(C33_PORTS.pins[2]),6);
    C33_INTERRUPT.priority[13]&=0xf0;
    C33_INTERRUPT.priority[13]|=6;
    physical_atomic_clear(C33_REG_ADDR(C33_INTERRUPT.route[3]),6);
    physical_atomic_clear(C33_REG_ADDR(C33_INTERRUPT.route[7]),6);
    C33_PORTS.select[7]&=0xcfu;
    physical_atomic_set(C33_REG_ADDR(C33_PORTS.select[7]),5);
    physical_atomic_clear(C33_REG_ADDR(C33_PORTS.select[8]),6);
    physical_atomic_set(C33_REG_ADDR(C33_PORTS.select[9]),6);
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[7]),4);
}

/* The entire factory routine at 0200916C is one RET. */
BOOT_FN(native_gui_boot_TouchNoop)
void native_gui_boot_TouchNoop(void)
{
}

BOOT_FN(native_gui_boot_TouchTimer)
void native_gui_boot_TouchTimer(void)
{
    C33_CLOCKS[10]=13;
    C33_TIMERS[3].control=2;
    C33_INTERRUPT.priority[7]&=15;
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.priority[7]),6);
    C33_TIMERS[3].second=0x3a9;
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[3]),6);
}

BOOT_FN(native_gui_boot_ConfigureTouch)
void native_gui_boot_ConfigureTouch(void)
{
    native_gui_boot_TouchPins();
    native_gui_boot_TouchNoop();
    native_gui_boot_TouchTimer();
}

BOOT_FN(native_gui_boot_StartTouch)
void native_gui_boot_StartTouch(void)
{
    native_input_TouchPacket.state=0;
    native_input_TouchPacket.mode=1;
    native_input_activity.contact=0;
    native_input_pointer_state.key_state=0;
    physical_atomic_clear(C33_REG_ADDR(C33_PORTS.pins[5]),1);
    native_gui_boot_TouchCommand(0x90);
    native_gui_boot_TouchRead();
    physical_atomic_set(C33_REG_ADDR(C33_PORTS.pins[5]),1);
    native_gui_event_AcknowledgeTouch();
    if(BBK_RETAINED.boot_marker!=0xaau){
        native_input_ClearCalibrationScreen();
        while(!native_input_SampleCalibrationPoints()){}
    }
    native_input_TouchPacket.mode=2;
    native_input_activity.contact=0;
    native_gui_event_AcknowledgeTouch();
}

BOOT_FN(native_gui_boot_InitTouch)
unsigned native_gui_boot_InitTouch(void)
{
    native_gui_boot_ConfigureTouch();
    native_gui_boot_StartTouch();
    native_input_activity.contact=0;
    return 0;
}
