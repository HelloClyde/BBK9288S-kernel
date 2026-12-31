/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_LCD_BRIGHTNESS_H
#define NATIVE_LCD_BRIGHTNESS_H
void native_lcd_BrightnessDelay(unsigned units);
void native_lcd_WriteBrightnessByte(unsigned value);
void native_lcd_SetBrightness(unsigned char value);
/* Genuine SDK T_GUI_RelocationTable.SetBrightness, slot 0x5b4. */
void native_gui_SetBrightness(unsigned char value);
#endif
