/* SPDX-License-Identifier: Apache-2.0
 * Independent hardware-control leaves recovered from the stock image. */
#include "native_power_registers.h"
#include "native_gui_boot.h"
#include "physical_read_cpu.h"

BOOT_FN(native_input_EnableKeyWake)
void native_input_EnableKeyWake(void)
{
    C33_INTERRUPT.flags[7]|=12;
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[0]),4);
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.enable[0]),4);
    C33_INTERRUPT.enable[7]|=12;
}

BOOT_FN(native_timer_Start40178)
void native_timer_Start40178(void)
{
    C33_INTERRUPT.flags[8]=2;
    physical_atomic_set(C33_REG_ADDR(C33_LAUNCHER_TIMER[0]),1);
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.enable[8]),1);
    physical_atomic_set(C33_REG_ADDR(C33_LAUNCHER_TIMER[0]),0);
}

BOOT_FN(native_timer_Stop40178)
void native_timer_Stop40178(void)
{
    physical_atomic_clear(C33_REG_ADDR(C33_INTERRUPT.enable[8]),1);
    physical_atomic_clear(C33_REG_ADDR(C33_LAUNCHER_TIMER[0]),0);
    C33_INTERRUPT.flags[8]=2;
    physical_atomic_set(C33_REG_ADDR(C33_LAUNCHER_TIMER[0]),1);
}

BOOT_FN(native_timer_Setup40178)
void native_timer_Setup40178(void)
{
    physical_atomic_clear(C33_REG_ADDR(C33_INTERRUPT.enable[8]),1);
    physical_atomic_clear(C33_REG_ADDR(C33_LAUNCHER_TIMER[0]),0);
    physical_atomic_clear(C33_REG_ADDR(C33_CLOCKS[5]),7);
    C33_CLOCKS[5]|=0x70;
    physical_atomic_set(C33_REG_ADDR(C33_CLOCKS[5]),7);
    C33_LAUNCHER_TIMER[1]=255;
    physical_atomic_set(C33_REG_ADDR(C33_LAUNCHER_TIMER[0]),1);
    physical_atomic_clear(C33_REG_ADDR(C33_INTERRUPT.route[11]),1);
    C33_INTERRUPT.priority[9]&=0xf8;
    C33_INTERRUPT.priority[9]|=6;
    physical_atomic_set(C33_REG_ADDR(C33_INTERRUPT.flags[8]),1);
}

BOOT_FN(native_input_SelectTouchPins)
void native_input_SelectTouchPins(unsigned mode)
{
    if(mode==1){
        physical_atomic_set(C33_REG_ADDR(BBK_PEN_BUS.lines),6);
        physical_atomic_clear(C33_REG_ADDR(BBK_PEN_BUS.lines),5);
        physical_atomic_set(C33_REG_ADDR(C33_PORTS.pins[1]),6);
        C33_PORTS.pins[1]&=0x7f;
    }else if(mode==0 || mode==2){
        physical_atomic_set(C33_REG_ADDR(BBK_PEN_BUS.lines),5);
        physical_atomic_clear(C33_REG_ADDR(BBK_PEN_BUS.lines),6);
        if(!mode)C33_PORTS.pins[1]|=0xc0;
        else {
            physical_atomic_set(C33_REG_ADDR(C33_PORTS.pins[1]),7);
            C33_PORTS.pins[1]&=0xbf;
        }
    }
}
BOOT_FN(native_input_TouchSettle)
void native_input_TouchSettle(void)
{
    /* The complete 02009eea leaf is ten consecutive NOPs then RET. */
    __asm__ volatile("nop\nnop\nnop\nnop\nnop\nnop\nnop\nnop\nnop\nnop":::"memory");
}
BOOT_FN(native_power_AdcDelay)
unsigned native_power_AdcDelay(void)
{
    unsigned counter=1;
    do {
        __asm__ volatile("nop":::"memory");
    }while(counter++<=99u);
    return counter;
}
