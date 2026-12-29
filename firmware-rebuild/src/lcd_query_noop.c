/* SPDX-License-Identifier: Apache-2.0
 * The 9288S board provides an empty brightness query at 0200529e. */
__attribute__((used,noinline,section(".c_native_lcd_BrightnessNoop")))
void native_lcd_BrightnessNoop(void) {}
