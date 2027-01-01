/* SPDX-License-Identifier: Apache-2.0
 * Battery status, ADC sampling and backlight timeout for the GUI event loop. */
#include "native_power_registers.h"
#include "native_service_ram.h"
#include "native_battery_state.h"
#include "native_gui_event_power.h"
/* Preserve the single-instruction MMIO bit updates from the original. */
#include "physical_read_cpu.h"
#define POWER_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#include "native_usb_ports.h"
#include "native_usb_line.h"
enum { ADC_POLLS=2000, ADC_MASK=0x3ff, ADC_SAMPLES=6, ADC_READY_BIT=3 };

POWER_FN(native_gui_power_ReadCableStatus)
unsigned native_gui_power_ReadCableStatus(void)
{return USB_IO(line_status)&(1u<<USB_VBUS_SHIFT);}

POWER_FN(native_gui_power_SampleBatteryAdc)
unsigned native_gui_power_SampleBatteryAdc(void)
{
    unsigned count=0;
    unsigned short sample;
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
    while(count<ADC_POLLS){
        if(C33_ADC.control&(1u<<ADC_READY_BIT)){
            C33_ADC.control&=0xfbu;
            sample=C33_ADC_RESULT;
            sample&=ADC_MASK;
            C33_ADC_RESULT&=(unsigned short)~ADC_MASK;
            physical_atomic_clear(C33_REG_ADDR(C33_ADC.control),ADC_READY_BIT);
            break;
        }
        ++count;
    }
    if(count==ADC_POLLS)sample=0;
    return sample;
}

POWER_FN(native_gui_power_ReadBatteryAverage)
unsigned native_gui_power_ReadBatteryAverage(void)
{
    unsigned short samples[ADC_SAMPLES];
    if((unsigned char)native_gui_power_ReadCableStatus())return ADC_MASK;
    for(unsigned i=0;i<ADC_SAMPLES;++i)samples[i]=(unsigned short)native_gui_power_SampleBatteryAdc();
    unsigned sum=samples[0];
    for(unsigned i=1;i<ADC_SAMPLES;++i)sum+=samples[i];
    return(unsigned short)native_runtime_map_divide(sum,ADC_SAMPLES);
}

POWER_FN(native_gui_event_backend_678C8)
void native_gui_event_backend_678C8(void)
{
    native_audio_status status;
    unsigned state=0;
    (void)native_gui_GetTickCount();
    if((unsigned char)native_gui_power_ReadCableStatus())native_gui_power_SelectStatusGraphic(4);
    else{
        unsigned value=native_gui_power_ReadBatteryAverage();
        native_gui_BatteryReading=value;
        if(value<=native_gui_BatteryLimits[3]){
            (void)native_audio_GetStatus(0,&status);
            if(status.IsRunning)(void)native_audio_CloseAll();
            native_gui_power_SelectStatusGraphic(1);state=4;
        }else if(value<=native_gui_BatteryLimits[2]){
            native_gui_power_SelectStatusGraphic(1);
            (void)native_audio_GetStatus(0,&status);
            if(status.IsRunning)(void)native_audio_CloseAll();
            state=1;
        }else if(value<=native_gui_BatteryLimits[1]){
            native_gui_power_SelectStatusGraphic(2);
            (void)native_audio_GetStatus(0,&status);
            if(status.IsRunning)(void)native_audio_CloseAll();
            state=2;
        }else native_gui_power_SelectStatusGraphic(value<native_gui_BatteryLimits[0]?3u:4u);
    }
    native_gui_BatteryState=state;
}

POWER_FN(native_gui_event_backend_679F8)
void native_gui_event_backend_679F8(void)
{native_launcher_backlight_notify(0);}

/* Per-object NOLOAD storage. No implicit reset or clearing. */
__attribute__((used,aligned(4),section(".bss.native_gui_BatteryState")))
__typeof__(native_gui_BatteryState) native_gui_BatteryState;
_Static_assert(sizeof(native_gui_BatteryState)==4,"native_gui_BatteryState extent");

__attribute__((used,aligned(4),section(".bss.native_gui_BatteryReading")))
__typeof__(native_gui_BatteryReading) native_gui_BatteryReading;
_Static_assert(sizeof(native_gui_BatteryReading)==4,"gui_BatteryReading extent");
