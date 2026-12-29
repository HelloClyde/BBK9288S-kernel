/* SPDX-License-Identifier: Apache-2.0
 * Original 9288S binary behaviour. V600 three-level control is not migrated.
 */
#include "native_subsystems.h"
#include "native_mmio_ports.h"
__attribute__((section(".c_native_backlight_set")))
unsigned native_backlight_set(unsigned enabled)
{
    unsigned value=native_backlight_port;
    value=(unsigned char)enabled ? value&(0xffu ^ BBK_LIGHT_OFF_MASK) : value|BBK_LIGHT_OFF_MASK;
    native_backlight_port=value;
    return value;
}
__attribute__((section(".c_native_backlight_get")))
unsigned native_backlight_get(void)
{
    return ((native_backlight_port>>BBK_LIGHT_OFF_BIT)^1)&1;
}
