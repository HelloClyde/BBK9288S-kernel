/* SPDX-License-Identifier: Apache-2.0
 * Complete original3-instruction203F83C..203F846, normal status mode producer.
 * No argument register is read; the original returns full word R4=0.
 */
#include "native_power_display_ram.h"
#include "native_launcher_normal_mode.h"
__attribute__((used,noinline,section(".c_native_launcher_UseNormalStatusMode")))
unsigned native_launcher_UseNormalStatusMode(void)
{
    native_status_power_display.shell_mode=0;
    return 0;
}
