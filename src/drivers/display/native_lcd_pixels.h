/* SPDX-License-Identifier: Apache-2.0
 * The LCD uses two adjacent 2-bit images. The GUI renders the landscape
 * front buffer. The rotation service reads it from its last scanline and
 * writes the portrait shadow buffer also used by faults and pen strokes.
 * These are hardware addresses. There is no C allocation or zero-fill.
 */
#ifndef NATIVE_LCD_PIXELS_H
#define NATIVE_LCD_PIXELS_H
enum {
    BBK_PORTRAIT_WIDTH=160, BBK_PORTRAIT_HEIGHT=240,
    BBK_PACKED_PIXELS=4,
    BBK_PORTRAIT_PITCH=BBK_PORTRAIT_WIDTH/BBK_PACKED_PIXELS,
    BBK_LANDSCAPE_PITCH=BBK_PORTRAIT_HEIGHT/BBK_PACKED_PIXELS
};
struct native_lcd_pixels {
    unsigned char portrait[BBK_PORTRAIT_HEIGHT][BBK_PORTRAIT_PITCH];
    unsigned char landscape[BBK_PORTRAIT_WIDTH][BBK_LANDSCAPE_PITCH];
};
#define BBK_LCD_PIXELS (*(volatile struct native_lcd_pixels *)0x3c0000u)
#define BBK_LCD_PORTRAIT ((unsigned)&BBK_LCD_PIXELS.portrait)
#define BBK_LCD_LANDSCAPE ((unsigned)&BBK_LCD_PIXELS.landscape)
#define BBK_LCD_BOTTOM_ROW ((unsigned)&BBK_LCD_PIXELS.landscape[BBK_PORTRAIT_WIDTH-1])
_Static_assert(BBK_PORTRAIT_PITCH==40 && BBK_LANDSCAPE_PITCH==60 &&
               sizeof(struct native_lcd_pixels)==19200 &&
               __builtin_offsetof(struct native_lcd_pixels,landscape)==9600 &&
               BBK_LCD_PORTRAIT==0x3c0000u && BBK_LCD_LANDSCAPE==0x3c2580u &&
               BBK_LCD_BOTTOM_ROW==0x3c4ac4u,"factory frame geometry");
#endif
