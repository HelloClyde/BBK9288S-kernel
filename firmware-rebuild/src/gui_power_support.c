/* SPDX-License-Identifier: Apache-2.0
 * Standalone power, touch and standby helpers. */
#include "native_power_display_ram.h"
#include "native_board_registers.h"
#include "native_boot_io.h"
#include "native_battery_state.h"
#include "native_settings_record.h"
#include "fs_first_abi.h"
#include "native_gui_event_power.h"
#include "native_gui_messagebox.h"
#include "native_gui_rectangles.h"
#include "physical_read_cpu.h"

#define POWER_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define POWER_B(a) (*(volatile unsigned char *)(unsigned)(a))

POWER_FN(native_gui_power_StartAdc)
void native_gui_power_StartAdc(void)
{
    physical_atomic_clear(C33_REG_ADDR(C33_ADC.control),2);
    physical_atomic_set(C33_REG_ADDR(C33_PORTS.select[3]),0);
    physical_atomic_clear(C33_REG_ADDR(C33_ADC_ROUTE),0);
    C33_CLOCKS[15]=4u;
    C33_ADC.setup&=0xc0u;
    physical_atomic_clear(C33_REG_ADDR(C33_ADC.input),5);
    C33_ADC.input&=0xe7u;
    physical_atomic_set(C33_REG_ADDR(C33_CLOCKS[15]),3);
    physical_atomic_set(C33_REG_ADDR(C33_ADC.control),2);
    physical_atomic_set(C33_REG_ADDR(C33_ADC.control),1);
    physical_atomic_clear(C33_REG_ADDR(BBK_ADC_GATE),1);
}

POWER_FN(native_gui_power_WindowHit)
int native_gui_power_WindowHit(int window,int message,unsigned wp,unsigned lp)
{
    (void)message;
    (void)wp;
    native_gui_rectangle rect;
    native_gui_GetWindowRect((unsigned)window,(unsigned *)&rect);
    return native_gui_PtInRect(&rect,(short)lp,(short)(lp>>16));
}

POWER_FN(native_gui_power_RefreshBattery)
unsigned native_gui_power_RefreshBattery(void)
{
    native_gui_event_backend_678C8();
    return native_gui_BatteryState;
}

POWER_FN(native_resource_ResetStandbyCountdown)
void native_resource_ResetStandbyCountdown(void)
{
    POWER_B(BBK_IO_BOARD_INTERVAL4)=native_settings_Record.auto_backlight;
    POWER_B(BBK_IO_BOARD_EVENT6)=0;
}

POWER_FN(native_gui_power_CountOccupiedSlots)
unsigned native_gui_power_CountOccupiedSlots(void)
{
    unsigned count=0;
    for(unsigned i=0;i<sizeof native_fs_file_table/sizeof native_fs_file_table[0];++i)
        if(native_fs_file_table[i])++count;
    return count;
}
