/* SPDX-License-Identifier: Apache-2.0 */
#include "native_usb_status_io.h"

__attribute__((used,noinline,section(".c_native_usb_ReadVolumeSeen")))
unsigned native_usb_ReadVolumeSeen(void)
{
    return native_boot_ram_storage.read_capacity;
}
