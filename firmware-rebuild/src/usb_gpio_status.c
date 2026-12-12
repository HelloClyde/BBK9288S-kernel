typedef unsigned u32;
typedef unsigned char u8;
#define FN(n) __attribute__((section(".c_" #n)))
#define GPIO_BYTE (*(volatile u8*)0x00040301u)
#define GPIO(n,bit) FN(n) void n(u32 enabled){if(enabled)GPIO_BYTE|=1u<<bit;else GPIO_BYTE&=~(1u<<bit);}
GPIO(native_usb_gpio_bit0,0)
GPIO(native_usb_gpio_bit1,1)
GPIO(native_usb_gpio_bit2,2)
GPIO(native_usb_gpio_bit3,3)
GPIO(native_usb_gpio_bit4,4)
GPIO(native_usb_gpio_bit5,5)
GPIO(native_usb_gpio_bit6,6)
GPIO(native_usb_gpio_bit7,7)
