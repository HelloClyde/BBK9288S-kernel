/* SPDX-License-Identifier: Apache-2.0
 * Original 9288S binary behaviour. V600 three-level control is not migrated.
 */
#include "native_subsystems.h"
extern volatile native_u8 native_backlight_port;
__attribute__((section(".c_native_backlight_set")))
unsigned native_backlight_set(unsigned enabled)
{
    unsigned value=native_backlight_port;
    value=(unsigned char)enabled ? value&0xf7 : value|8;
    native_backlight_port=value;
    return value;
}
__attribute__((section(".c_native_backlight_get")))
unsigned native_backlight_get(void)
{
    return ((native_backlight_port>>3)^1)&1;
}
