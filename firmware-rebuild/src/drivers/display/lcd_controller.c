/* SPDX-License-Identifier: Apache-2.0
 * Early LCD setup, separate from the SDK backlight service. Busy waits
 * preserve the stock loop counts. Their clock periods are board-specific. */
#include "native_board_registers.h"
#include "native_screen_layout.h"
#include "native_gui_boot.h"
#include "physical_read_cpu.h"
extern volatile int native_gui_screen_width;
void native_gui_hw_CopyBytes(const volatile unsigned char *,volatile unsigned char *,unsigned,unsigned);
#define CONTROL C33_REG_ADDR(BBK_LCD_GATE.brightness)

static __attribute__((always_inline)) inline unsigned wait50(unsigned ticks)
{
    unsigned limit=ticks*50u;
    for(volatile unsigned count=0;count<limit;++count){}
    return limit?limit:ticks;
}
BOOT_FN(native_lcd_EarlyDelay)
unsigned native_lcd_EarlyDelay(unsigned ticks)
{
    return wait50(ticks);
}
BOOT_FN(native_lcd_ControllerDelay)
unsigned native_lcd_ControllerDelay(unsigned ticks)
{
    return wait50(ticks);
}
BOOT_FN(native_lcd_WriteStartupByte)
void native_lcd_WriteStartupByte(unsigned value)
{
    physical_atomic_clear(CONTROL,2);
    physical_atomic_clear(CONTROL,1);
    (void)native_lcd_ControllerDelay(50);
    physical_atomic_set(CONTROL,2);
    (void)native_lcd_ControllerDelay(1);
    physical_atomic_set(CONTROL,1);
    (void)native_lcd_ControllerDelay(100);
    physical_atomic_clear(CONTROL,1);
    (void)native_lcd_ControllerDelay(1);
    physical_atomic_clear(CONTROL,2);
    (void)native_lcd_ControllerDelay(20);
    for(unsigned bit=0;bit<8;++bit){
        if(value&0x80u)BOOT_B(CONTROL)|=8;
        else BOOT_B(CONTROL)&=0xf7u;
        physical_atomic_clear(CONTROL,2);
        (void)native_lcd_ControllerDelay(50);
        physical_atomic_set(CONTROL,2);
        value<<=1;
        (void)native_lcd_ControllerDelay(50);
    }
    physical_atomic_clear(CONTROL,2);
    (void)native_lcd_ControllerDelay(50);
    physical_atomic_set(CONTROL,1);
    (void)native_lcd_ControllerDelay(100);
    physical_atomic_clear(CONTROL,1);
    (void)native_lcd_ControllerDelay(100);
}

static __attribute__((always_inline)) inline void wait_controller(void)
{
    for(volatile unsigned count=100000u;count;--count){}
}

BOOT_FN(native_lcd_ConfigureController)
void native_lcd_ConfigureController(unsigned ignored)
{
    /* The incoming 0x83 is replaced by a literal before first use. */
    (void)ignored;
    BBK_LCD_GATE.levels[0]=0;
    BBK_LCD_GATE.levels[1]=0x55;
    BBK_LCD_GATE.setup|=15;
    physical_atomic_clear(CONTROL,0);
    BBK_LCD_GATE.levels[2]=0x55;
    for(unsigned bit=1;bit<16;bit<<=1){
        unsigned selected=bit&0x83u;
        unsigned other=BBK_LCD_CONFIG.settings&~bit;
        BBK_LCD_CONFIG.unlock=0x96;
        BBK_LCD_CONFIG.settings=selected|other;
    }
    BBK_LCD_CONFIG.unlock=0x96;
    BBK_LCD_CONFIG.settings=0x83;
    BBK_LCD_MODE.format=0x2200;
    BBK_LCD_MODE.enable=1;
    BBK_LCD_LEVELS[0]=0x4000;
    BBK_LCD_LEVELS[1]=0x6800;
    BBK_LCD_LEVELS[2]=0xa000;
    BBK_LCD_LEVELS[3]=0xfc00;
    BBK_LCD_AXIS.first=5;
    BBK_LCD_AXIS.third=6;
    BBK_LCD_AXIS.second=native_gui_screen_width/8-1;
    BBK_LCD_AXIS.fourth=BOOT_H(BBK_SCREEN_HEIGHT_ADDR)-1u;
    BBK_LCD_MODE.control=0;
    BBK_LCD_SETUP|=3u;
    wait_controller();
    native_lcd_WriteStartupByte(0x96u);
    wait_controller();
    physical_atomic_set(CONTROL,0);
}

BOOT_FN(native_lcd_StartController)
void native_lcd_StartController(unsigned mode)
{
    native_lcd_ConfigureController(mode);
}
BOOT_FN(native_lcd_EnableController)
void native_lcd_EnableController(void)
{
    native_lcd_StartController(0x83u);
    physical_atomic_set(CONTROL,0);
}
BOOT_FN(native_lcd_DisableController)
void native_lcd_DisableController(void)
{
    physical_atomic_clear(C33_REG_ADDR(C33_PORTS.pins[5]),6);
    wait_controller();
    physical_atomic_clear(CONTROL,0);
}
BOOT_FN(native_lcd_ClearBothPages)
void native_lcd_ClearBothPages(void)
{
    BOOT_W(BOOT_W(BBK_LCD_SHADOW_ADDR))=0;
    BOOT_W(BOOT_W(BBK_LCD_FRONT_ADDR))=0;
    volatile unsigned char *page=(volatile unsigned char *)BOOT_W(BBK_LCD_SHADOW_ADDR);
    native_gui_hw_CopyBytes(page,page+4,BBK_LCD_PAGE_REMAINDER,0x77000000u);
    page=(volatile unsigned char *)BOOT_W(BBK_LCD_FRONT_ADDR);
    native_gui_hw_CopyBytes(page,page+4,BBK_LCD_PAGE_REMAINDER,0x77000000u);
}
