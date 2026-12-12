/* SPDX-License-Identifier: Apache-2.0
 * Native 02005276..0200529e, 020052a0..02005332 and 02039c80..02039c8a.
 * Transmit eight bits, most significant first, preserving unrelated port
 * bits. Every volatile read/write and every delay call remains explicit.
 * Port 00300f42 and mask80 were observed before the first native IO access.
 * Timing in cycles and physical LCD electrical behavior remain unverified.
 */
#include "native_lcd_brightness.h"
#undef FN
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
FN(native_lcd_BrightnessDelay)
void native_lcd_BrightnessDelay(unsigned units)
{
    unsigned limit=units*50u;
    for(volatile unsigned counter=0;counter<limit;++counter){}
}
FN(native_lcd_WriteBrightnessByte)
void native_lcd_WriteBrightnessByte(unsigned value)
{
    volatile unsigned char *port=(volatile unsigned char *)0x300f42u;
    *port=(unsigned char)(*port&~4u);
    *port=(unsigned char)(*port&~2u);
    native_lcd_BrightnessDelay(50);
    for(unsigned mask=0x80u;mask;mask>>=1){
        unsigned byte=*port;
        *port=(unsigned char)((value&mask)?(byte|8u):(byte&~8u));
        *port=(unsigned char)(*port&~4u);
        native_lcd_BrightnessDelay(50);
        *port=(unsigned char)(*port|4u);
        native_lcd_BrightnessDelay(50);
    }
    *port=(unsigned char)(*port&~4u);
    native_lcd_BrightnessDelay(50);
    *port=(unsigned char)(*port|2u);
    native_lcd_BrightnessDelay(100);
    *port=(unsigned char)(*port&~2u);
    native_lcd_BrightnessDelay(100);
}
FN(native_lcd_SetBrightness)
void native_lcd_SetBrightness(unsigned char value)
{native_lcd_WriteBrightnessByte(value);}
FN(native_gui_SetBrightness)
void native_gui_SetBrightness(unsigned char value)
{native_lcd_SetBrightness(value);}
