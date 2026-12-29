/* SPDX-License-Identifier: Apache-2.0
 * Original stand-alone conversions inline the same ADC bus sequences
 * used at boot. Each batch ends with a conversion whose result is ignored.
 */
#include "native_pointer_state.h"
#include "native_gui_boot.h"
void native_gui_boot_TouchCommand(unsigned);
unsigned native_gui_boot_TouchRead(void);
#define COUNT native_input_pointer_state.threshold
#define INDEX native_input_pointer_state.index

static __attribute__((always_inline)) inline void read_batch(
    volatile unsigned short *samples,unsigned command,unsigned next)
{
    INDEX=0;
    if(COUNT){
        unsigned char i;
        do{
            native_gui_boot_TouchCommand(command);
            unsigned sample=native_gui_boot_TouchRead();
            samples[INDEX]=(unsigned short)sample;
            i=(unsigned char)(INDEX+1u);
            INDEX=i;
        }while(i<COUNT);
    }
    native_gui_boot_TouchCommand(next);
    (void)native_gui_boot_TouchRead();
}

BOOT_FN(native_input_ReadTouchBatchY)
void native_input_ReadTouchBatchY(volatile unsigned short *samples)
{
    read_batch(samples,0x93u,0xd3u);
}

BOOT_FN(native_input_ReadTouchBatchX)
void native_input_ReadTouchBatchX(volatile unsigned short *samples)
{
    read_batch(samples,0xd3u,0x90u);
}

BOOT_FN(native_input_ReadTouchSampleY)
void native_input_ReadTouchSampleY(volatile unsigned short *sample)
{
    native_gui_boot_TouchCommand(0x93u);
    *sample=(unsigned short)native_gui_boot_TouchRead();
}

BOOT_FN(native_input_ReadTouchSampleX)
void native_input_ReadTouchSampleX(volatile unsigned short *sample)
{
    native_gui_boot_TouchCommand(0xd3u);
    *sample=(unsigned short)native_gui_boot_TouchRead();
}
