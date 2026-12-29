/* SPDX-License-Identifier: Apache-2.0
 * SDK GUI +0x5b8. The hardware callback immediately returns and leaves R4
 * unchanged on this ROM. The public getter exposes the low byte of R4.
 * This is distinct from native_settings_GetBrightness (saved preference).
 */
extern void native_lcd_BrightnessNoop(void);
__attribute__((used,noinline,section(".c_native_gui_GetBrightness")))
unsigned char native_gui_GetBrightness(void)
{
    register unsigned value __asm__("r4");
    native_lcd_BrightnessNoop();
    /* Read the CPU return register directly. Ordinary C masking changes PSR. */
    __asm__ volatile("ld.ub %0, %%r4" : "=r"(value));
    __builtin_assume(value <= 255u);
    return (unsigned char)value;
}


