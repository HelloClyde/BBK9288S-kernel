/* SPDX-License-Identifier: Apache-2.0 */
#include "native_board_registers.h"
#include "native_gui_boot.h"

/* Four individually unlocked low-bit writes precede the final byte. */
BOOT_FN(native_lcd_WriteConfig)
void native_lcd_WriteConfig(unsigned value)
{
    value=(unsigned char)value;
    for(unsigned mask=1;mask<=15u;mask<<=1){
        unsigned combined=(BBK_LCD_CONFIG.settings&~mask)|(value&mask);
        BBK_LCD_CONFIG.unlock=0x96;
        BBK_LCD_CONFIG.settings=(unsigned char)combined;
    }
    BBK_LCD_CONFIG.unlock=0x96;
    BBK_LCD_CONFIG.settings=(unsigned char)value;
}
