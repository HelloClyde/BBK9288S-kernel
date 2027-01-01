/* Five stand-alone providers before the wake overlay. Callers outside
 * the kernel are not known. Preserve byte stores and halfword accesses. */
#include "native_power_registers.h"
#include "physical_read_cpu.h"
#define HERE(name) __attribute__((used,noinline,section(".c_" #name))) void name
#define INLINE static __attribute__((always_inline)) inline

/* The prefix writes these two registers separately. The first takes
 * bits 7..4 of the input byte, the second takes all eight bits. */
struct prefix_pair {
    unsigned char high_nibble, value;
};
struct prefix_power_registers {
    struct prefix_pair clock, rail;
    unsigned char reserved_34_36[3];
    unsigned char rail_update, bus_start, link_flag;
};
#define PREFIX_POWER (*(volatile struct prefix_power_registers *)&BBK_RAIL_CONTROL[16])
_Static_assert(sizeof(struct prefix_pair)==2 &&
               __builtin_offsetof(struct prefix_pair,value)==1 &&
               __builtin_offsetof(struct prefix_power_registers,clock)==0 &&
               __builtin_offsetof(struct prefix_power_registers,rail)==2 &&
               __builtin_offsetof(struct prefix_power_registers,rail_update)==7 &&
               __builtin_offsetof(struct prefix_power_registers,bus_start)==8 &&
               __builtin_offsetof(struct prefix_power_registers,link_flag)==9 &&
               sizeof(struct prefix_power_registers)==10,"prefix power register offsets");

enum {
    WRITE_KEY=0x96, RAIL_ENABLE_BIT=7,
    CLOCK_LIMIT=132, LCD_OFF_LIMIT=99999, MEMORY_LIMIT=999,
    LINK_READY=8, LINK_PULSES=8
};

/* Use the corresponding unlock port before each protected byte write.
 * The rail enable bit is set with a separate keyed atomic operation. */
INLINE void clock_gate(unsigned char value)
{
    C33_CLOCK_WRITE_KEY=WRITE_KEY;
    C33_TONE_GATE[0]=value;
}
INLINE void rail_byte(volatile unsigned char *reg, unsigned char value)
{
    BBK_LCD_CONFIG.unlock=WRITE_KEY;
    *reg=value;
}

/* Count starts at one. The signed <= branch compares the old value,
 * then its slot increments on both edges, including the final exit.
 * A limit of N therefore takes N+1 passes, even for the short delay. */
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
    rail_byte(&PREFIX_POWER.link_flag,0);
    rail_byte(&PREFIX_POWER.bus_start,1);
}

HERE(native_prefix_SetClockPair)(unsigned raw)
{
    unsigned value=(unsigned char)raw;
    clock_gate(3);
    clock_gate(1);
    rail_byte(&PREFIX_POWER.clock.high_nibble,value>>4);
    rail_byte(&PREFIX_POWER.clock.value,value);
    clock_gate(3);
    delay(CLOCK_LIMIT);
    clock_gate(0x27);
}

HERE(native_prefix_SetRailPair)(unsigned raw)
{
    unsigned value=(unsigned char)raw;
    if(BBK_LCD_SETUP&2) {
        BBK_LCD_SETUP=0;
        delay(LCD_OFF_LIMIT);
    }
    rail_byte(&PREFIX_POWER.rail_update,1);
    rail_byte(&PREFIX_POWER.rail.high_nibble,value>>4);
    rail_byte(&PREFIX_POWER.rail.value,value);
    rail_byte(&PREFIX_POWER.rail_update,0);
    BBK_LCD_CONFIG.unlock=WRITE_KEY;
    physical_atomic_set(C33_REG_ADDR(PREFIX_POWER.rail.value),RAIL_ENABLE_BIT);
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
    delay(MEMORY_LIMIT);
    BBK_DISPLAY_LINK.third=0x177;
    BBK_DISPLAY_LINK.status=0x8f;
    BBK_DISPLAY_LINK.fifth=2;
    BBK_DISPLAY_LINK.first=9;
    while(BBK_DISPLAY_LINK.second!=LINK_READY) {
        BBK_DISPLAY_LINK.second=2;
        delay_short();
        for(unsigned i=0;i<LINK_PULSES;i++) BBK_DISPLAY_LINK.second=1;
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
    if(!PREFIX_POWER.link_flag)BBK_DISPLAY_LINK.enable&=7;
    BBK_DISPLAY_POWER[0]=1;
    BBK_DISPLAY_POWER[1]=(unsigned char)raw;
}
