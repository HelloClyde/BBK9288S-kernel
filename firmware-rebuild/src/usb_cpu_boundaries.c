/* Exact CPU-only factory boundaries. No policy, synthetic return or data blob. */
typedef unsigned u32;
#define FN(n) __attribute__((section(".c_" #n),naked))
FN(native_usb_halt3) void native_usb_halt3(u32 ignored)
{__asm__ volatile("halt\nhalt\nhalt\nret\n");}
FN(native_usb_ie_set) void native_usb_ie_set(void)
{__asm__ volatile("pushn %r0\nld.w %r0, %psr\nor %r0, 16\nld.w %psr, %r0\npopn %r0\nret\n");}
FN(native_usb_ie_clear) void native_usb_ie_clear(void)
{__asm__ volatile("pushn %r0\nld.w %r0, %psr\nand %r0, -17\nld.w %psr, %r0\npopn %r0\nret\n");}
