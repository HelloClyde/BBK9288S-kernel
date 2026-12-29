/* SPDX-License-Identifier: Apache-2.0 */
#include "native_boot_io.h"
#include "native_runtime.h"
#include "native_private_media_storage.h"

/* The final two records are contiguous. Keep both at their original
 * locations and include the trailing tables in the word copy. */
enum {
    BBK_INITIAL_ROM=0x0225270c,
    BBK_INITIAL_END=BBK_STORAGE_RAM+sizeof(struct StorageState)
                    +sizeof(struct native_media_startup_tables)
};
_Static_assert(BBK_INITIAL_END==0x02395978,"initialized RAM end");
_Static_assert((BBK_INITIAL_END-BBK_INITIAL_RAM)%sizeof(unsigned)==0,"word copy");
_Static_assert(BBK_INITIAL_ROM+(BBK_INITIAL_END-BBK_INITIAL_RAM)==0x02268084,"ROM end");
#define FN(n) __attribute__((section(".c_" #n)))

FN(native_runtime_initialize_data)
void native_runtime_initialize_data(void)
{
    const volatile unsigned *source=(const volatile unsigned*)BBK_INITIAL_ROM;
    volatile unsigned *target=(volatile unsigned*)((int)BBK_INITIAL_RAM);
    volatile unsigned *const end=(volatile unsigned*)BBK_INITIAL_END;
    while(target<end)*target++=*source++;
}
