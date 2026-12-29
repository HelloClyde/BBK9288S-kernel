/* SPDX-License-Identifier: Apache-2.0
 * Complete original0200824A..020082A2. No invented default output is added. */
#include "native_board_registers.h"
#include "native_gui_power_key_sampler.h"
#define KEY_FN(n) __attribute__((used,noinline,section(".c_" #n)))
KEY_FN(native_gui_power_ReadHardwareKeys)
int native_gui_power_ReadHardwareKeys(struct native_gui_power_keys6 *out)
{
    unsigned raw=C33_PORTS.select[1]&0x0fu;
    raw|=C33_PORTS.pins[1]&0x30u;
    if(raw==0x3fu||!out)return 0;
    (void)native_runtime_memset((unsigned)out,0,6);
    unsigned char *bytes=(unsigned char *)out;
    for(unsigned i=0;i<6;++i){
        if(!(raw&1u))bytes[i]=1;
        raw>>=1;
    }
    return 1;
}
