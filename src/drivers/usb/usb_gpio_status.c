/* SPDX-License-Identifier: Apache-2.0 */
#include "native_usb_status_io.h"
#define FN(n) __attribute__((section(".c_" #n)))
#define GPIO(n,bit) FN(n) void n(unsigned enabled){if(enabled)USB_STATUS_GPIO|=1u<<bit;else USB_STATUS_GPIO&=~(1u<<bit);}
GPIO(native_usb_gpio_bit0,0)
GPIO(native_usb_gpio_bit1,1)
GPIO(native_usb_gpio_bit2,2)
GPIO(native_usb_gpio_bit3,3)
GPIO(native_usb_gpio_bit4,4)
GPIO(native_usb_gpio_bit5,5)
GPIO(native_usb_gpio_bit6,6)
GPIO(native_usb_gpio_bit7,7)
