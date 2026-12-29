/* SPDX-License-Identifier: Apache-2.0
 * 0205ebd0 uses a different poll word from the low IRAM idle leaf.
 * Its control sequence and HALT tail otherwise match the original IRAM
 * image. This entry was not part of the low-address bootstrap copy.
 */
#include "native_power_registers.h"
#include "native_service_ram.h"
#include "native_gui_boot.h"
#define STATUS BBK_DISPLAY_LINK.status

BOOT_FN(native_system_EnterHalt2)
void native_system_EnterHalt2(void)
{
    STATUS|=0x80u;
    native_system_HaltPollCount=0;
    if(!(STATUS&0x200u)){
        unsigned count=native_system_HaltPollCount;
        do{
            ++count;
            if((int)count>49)break;
        }while(!(STATUS&0x200u));
        native_system_HaltPollCount=count;
    }
    unsigned key=C33_REG_ADDR(C33_CLOCK_WRITE_KEY);
    BOOT_B(key)=0x96u;
    __asm__ volatile("sub %0, 14\nbset [%0], 3\nhalt\nnop\nnop\nnop"
                     :"+r"(key)::"cc","memory");
}

__attribute__((used,aligned(4),section(".bss.native_system_HaltPollCount")))
__typeof__(native_system_HaltPollCount) native_system_HaltPollCount;
_Static_assert(sizeof(native_system_HaltPollCount)==4,"system_HaltPollCount extent");
