/* Five stand-alone providers before the wake overlay. Callers outside
 * the kernel are not known. Preserve byte stores and halfword accesses. */
#include "native_power_registers.h"
#include "physical_read_cpu.h"
#define B(address) (*(volatile unsigned char *)(address))
#define H(address) (*(volatile unsigned short *)(address))
#define CLOCK_KEY C33_CLOCK_WRITE_KEY
#define RAIL_KEY BBK_LCD_CONFIG.unlock
#define HERE(name) __attribute__((used,noinline,section(".c_" #name))) void name
#define KEY 0x96

/* The branch and its delay instruction together advance the counter.
 * Keep the calibrated CPU loop even when no data depends on the count. */
static __attribute__((always_inline)) inline void delay(unsigned limit)
{
    unsigned count=1;
    __asm__ volatile("1: cmp %0, %1\n\tjrle.d 1b\n\tadd %0, 1"
                     : "+&r"(count) : "r"(limit) : "cc","memory");
}
static __attribute__((always_inline)) inline void delay_short(void)
{
    unsigned count=1;
    __asm__ volatile("1: cmp %0, 1\n\tjrle.d 1b\n\tadd %0, 1"
                     : "+r"(count) : : "cc","memory");
}

HERE(native_prefix_SetBusControl)(void)
{
    C33_BUS_WORDS[8]=0xc00;
    C33_BUS_BYTES[30]=0;
    C33_BUS_BYTES[28]=0;
    C33_BUS_BYTES[14]|=9;
    C33_BUS_WORDS[5]=0x141;
    C33_BUS_WORDS[3]=2;
    C33_BUS_WORDS[2]=0x42;
    C33_BUS_WORDS[1]=0;
    C33_BUS_WORDS[0]=2;
    C33_BUS_WORDS[9]=0x1300;
    RAIL_KEY=KEY;
    BBK_RAIL_CONTROL[25]=0;
    RAIL_KEY=KEY;
    BBK_RAIL_CONTROL[24]=1;
}

HERE(native_prefix_SetClockPair)(unsigned raw)
{
    unsigned value=(unsigned char)raw;
    CLOCK_KEY=KEY; C33_TONE_GATE[0]=3;
    CLOCK_KEY=KEY; C33_TONE_GATE[0]=1;
    RAIL_KEY=KEY; BBK_RAIL_CONTROL[16]=value>>4;
    RAIL_KEY=KEY; BBK_RAIL_CONTROL[17]=value;
    CLOCK_KEY=KEY; C33_TONE_GATE[0]=3;
    delay(132);
    CLOCK_KEY=KEY; C33_TONE_GATE[0]=0x27;
}

HERE(native_prefix_SetRailPair)(unsigned raw)
{
    unsigned value=(unsigned char)raw;
    if(BBK_LCD_SETUP&2) {
        BBK_LCD_SETUP=0;
        delay(99999);
    }
    RAIL_KEY=KEY; BBK_RAIL_CONTROL[23]=1;
    RAIL_KEY=KEY; BBK_RAIL_CONTROL[18]=value>>4;
    RAIL_KEY=KEY; BBK_RAIL_CONTROL[19]=value;
    RAIL_KEY=KEY; BBK_RAIL_CONTROL[23]=0;
    RAIL_KEY=KEY; physical_atomic_set(C33_REG_ADDR(BBK_RAIL_CONTROL[19]),7);
}

HERE(native_prefix_StartMemory)(void)
{
    physical_atomic_set(C33_REG_ADDR(C33_BUS_BYTES[15]),7);
    BBK_RAIL_LEVELS[0]=0x1a;
    physical_atomic_set(C33_REG_ADDR(C33_PORTS.pins[12]),0);
    BBK_IO_SELECTORS[4]=5;
    BBK_IO_SELECTORS[12]=0x57;
    BBK_IO_SELECTORS[10]&=0x3f;
    physical_atomic_set(C33_REG_ADDR(BBK_IO_SELECTORS[10]),7);
    delay(999);
    BBK_DISPLAY_LINK.third=0x177;
    BBK_DISPLAY_LINK.status=0x8f;
    BBK_DISPLAY_LINK.fifth=2;
    BBK_DISPLAY_LINK.first=9;
    while(BBK_DISPLAY_LINK.second!=8) {
        BBK_DISPLAY_LINK.second=2;
        delay_short();
        for(unsigned i=0;i<8;i++) BBK_DISPLAY_LINK.second=1;
        delay_short();
        BBK_DISPLAY_LINK.second=4;
        delay_short();
    }
    BBK_DISPLAY_LINK.enable=15;
}

HERE(native_prefix_FinishBus)(unsigned raw)
{
    unsigned flags=C33_BUS_WORDS[15];
    C33_BUS_BYTES[28]|=flags;
    if(C33_BUS_WORDS[8]==0x800) physical_atomic_clear(C33_REG_ADDR(C33_BUS_BYTES[28]),2);
    else physical_atomic_clear(C33_REG_ADDR(C33_BUS_BYTES[28]),5);
    if(!BBK_RAIL_CONTROL[25])BBK_DISPLAY_LINK.enable&=7;
    BBK_DISPLAY_POWER[0]=1;
    BBK_DISPLAY_POWER[1]=(unsigned char)raw;
}
