/* SPDX-License-Identifier: Apache-2.0
 * ROM 02000fd8..02001b98, run at 0x1584 in the stage installed by
 * native_launcher_power_Stage. This path can execute with external RAM
 * disabled. All functions except the first audio call MUST be internal.
 * Preserve 0x1400..0x1584 for wake state, IRQ handlers and delay loops. */
#include "native_iram_stages.h"
#include "native_wake_reason.h"
#include "native_key_scan_hw.h"
#include "physical_read_cpu.h"
#include "native_audio_control.h"

#include "native_wake_vectors.h"
#include "native_fs_nand_transfer.h"

#define SET physical_atomic_set
#define CLR physical_atomic_clear
#define LOCAL static __attribute__((noinline,section(".c_native_launcher_iram_EnterPower")))
#define INLINE static __attribute__((always_inline)) inline
#define CLOCK_KEY C33_CLOCK_WRITE_KEY
#define RAIL_KEY BBK_LCD_CONFIG.unlock

typedef struct wake_frame {
    unsigned day;
    unsigned char minute, hour;
    unsigned reason;
} wake_frame;

/* Only the P0.4 line is sampled here. Unlike the normal awake key
 * scanner this code must not read K5D or invoke the external driver.
 * Release polling uses a finite budget, independent of the debounce
 * window. The delay argument is an iteration count, not milliseconds. */
enum {
    WAKE_KEY_IRQ_BIT = 2,
    WAKE_RELEASE_BUDGET = 0x3000000u,
    WAKE_KEY_DELAY = 10,
    WAKE_KEY_SAMPLES = 201,
    WAKE_KEY_MIN_LOW = 171
};
_Static_assert(WAKE_KEY_MIN_LOW > 0 && WAKE_KEY_MIN_LOW <= WAKE_KEY_SAMPLES,
               "IRAM key threshold");
INLINE unsigned wake_key_down(void)
{
    return !(C33_PORTS.pins[1] & BBK_SCAN_HOLD_LINE);
}

INLINE void setup_vectors(void)
{
    volatile struct BbkWakeVectors *vectors=&BBK_WAKE_VECTORS;
    for(unsigned n=0;n<BBK_WAKE_VECTOR_COUNT;n++) vectors->address[n]=BBK_WAKE_DEFAULT;
    /* Reason4IRQ exists in IRAM but has no slot in the original table. */
    vectors->address[BBK_WAKE_IRQ7_SLOT]=BBK_WAKE_IRQ7;
    vectors->address[BBK_WAKE_RTC_SLOT]=BBK_WAKE_RTC;
    vectors->address[BBK_WAKE_KEY_SLOT]=BBK_WAKE_KEY;
    C33_BUS_BYTES[13]=0x59;
    /* Publish only after every volatile slot has been written. */
    C33_VECTOR_TABLE_BASE=BBK_WAKE_VECTOR_BASE;
    BBK_DISPLAY_LINK.status|=0x80;
    for(unsigned n=0;n<10000 && !(BBK_DISPLAY_LINK.status&0x200);n++) {}
    BBK_DISPLAY_LINK.status&=0xfeff;
}

LOCAL void shutdown_peripherals(void);

LOCAL void restart_peripherals(void);

INLINE void sleep_once(void)
{
    BBK_WAKE_CAUSE=BBK_WAKE_CLEAR;
    CLR(C33_REG_ADDR(C33_INTERRUPT.enable[5]),BBK_SCAN_IRQ_BIT);
    CLR(C33_REG_ADDR(BBK_SCAN_TIMER.control),C33_T8_RUN_BIT);
    C33_TONE_GATE[1]=1;
    CLR(C33_REG_ADDR(C33_CLOCKS[13]),7);
    C33_CLOCKS[13]&=0x8f;
    SET(C33_REG_ADDR(C33_CLOCKS[13]),7);
    BBK_SCAN_TIMER.reload=BBK_SLEEP_RELOAD;
    CLR(C33_REG_ADDR(C33_INTERRUPT.route[2]),3);
    CLOCK_KEY=0x96;
    C33_CLOCK_SLEEP=0;
    SET(C33_REG_ADDR(C33_INTERRUPT.flags[5]),BBK_SCAN_IRQ_BIT);
    SET(C33_REG_ADDR(BBK_SCAN_TIMER.control),C33_T8_PRESET_BIT);
    SET(C33_REG_ADDR(BBK_SCAN_TIMER.control),C33_T8_RUN_BIT);
    BBK_DISPLAY_POWER[0]=0;
    __asm__ volatile("slp" ::: "cc","memory");
}

INLINE int alarm_fired(volatile wake_frame *frame)
{
    frame->day=0;
    unsigned pending=C33_RTC.alarm_control&1;
    C33_RTC.alarm_control|=3;
    if(!pending) return 0;
    frame->minute=C33_RTC.minute;
    frame->hour=C33_RTC.hour;
    ((volatile unsigned char *)&frame->day)[0]=C33_RTC.day_lo;
    ((volatile unsigned char *)&frame->day)[1]=C33_RTC.day_hi;
    return BBK_RETAINED.alarm.time.dayfrom1900==frame->day && BBK_RETAINED.alarm.time.minute==frame->minute &&
           BBK_RETAINED.alarm.time.hour==frame->hour && (BBK_RETAINED.alarm.time.attr&1);
}

LOCAL void await_wake(volatile wake_frame *frame);

INLINE void settle(void)
{
    /* Exactly 100000 compare/branch/delay-slot iterations. */
    unsigned n=100000;
    /* Keep the initial value distinct from the first decrement.  The
     * signed compare and decrement in the branch slot stay together. */
    __asm__ volatile("" : "+r"(n) :: "memory");
    --n;
    __asm__ volatile("1: cmp %0, 0\njrgt.d 1b\nsub %0, 1"
                     :"+r"(n)::"cc","memory");
}

INLINE void restart_clocks(void)
{
    RAIL_KEY=0x96;
    BBK_RAIL_CONTROL[16]=0;
    RAIL_KEY=0x96;
    BBK_RAIL_CONTROL[17]=2;
    CLOCK_KEY=0x96;
    C33_TONE_GATE[0]=3;
    unsigned n=0,limit=132;
    /* Count from 1. The final compare sees 133 and the last slot
     * increments once more, matching the fixed clock settling time. */
    __asm__ volatile("" : "+r"(n) :: "memory");
    ++n;
    __asm__ volatile("1: cmp %0, %1\njrle.d 1b\nadd %0, 1"
                     :"+&r"(n):"r"(limit):"cc","memory");
    CLOCK_KEY=0x96;
    C33_TONE_GATE[0]=0x27;
    RAIL_KEY=0x96;
    CLR(C33_REG_ADDR(BBK_RAIL_CONTROL[22]),0);
    settle();
    RAIL_KEY=0x96;
    BBK_RAIL_CONTROL[22]&=0xfc;
    settle();
    for(unsigned step=1;step!=9;step++) {
        RAIL_KEY=0x96;
        BBK_RAIL_CONTROL[21]=(unsigned char)(0xffu<<step);
        settle();
        /* Advance only after settling the current rail setting. */
        __asm__ volatile("" : "+r"(step));
    }
}

/* The wake reader and the normal NAND driver share the same 8-bit port.
 * Keep the early read independent of external memory and its drivers. */
#define WAKE_NAND_LINES FS_REG_ADDR(FS_NAND_PORT.lines)
_Static_assert(WAKE_NAND_LINES==C33_REG_ADDR(C33_PORTS.pins[9]) &&
               WAKE_NAND_LINES==0x402d9u && sizeof(FS_NAND_PORT.lines)==1,
               "IRAM NAND port and R7");
/* Read ten data sectors without their spare bytes. The ID byte selects
 * the address-cycle format, not the hardware model. No ECC, relocation
 * or file system access is performed by this early reader. The replacement
 * stage overlaps the entry at 0x1584 but never the running copy loop. */
enum {
    WAKE_NAND_READ_ID=0x90,
    WAKE_NAND_ID_ADDRESS=0,
    WAKE_NAND_ID_SPLIT=0xc0,
    WAKE_NAND_CLEAR_CLE=0xffu ^ (1u << FS_NAND_COMMAND),
    WAKE_BOOT_FIRST_SECTOR=2,
    WAKE_BOOT_SECTORS=10,
    WAKE_BOOT_LIMIT=WAKE_BOOT_FIRST_SECTOR+WAKE_BOOT_SECTORS,
    WAKE_BOOT_DEST=0x200,
    WAKE_BOOT_END=WAKE_BOOT_DEST+WAKE_BOOT_SECTORS*FS_NAND_SECTOR_BYTES
};
_Static_assert(WAKE_BOOT_END==0x1600 && WAKE_BOOT_LIMIT==12,
               "IRAM boot handoff R2 and R6");
_Static_assert(FS_NAND_READY_MASK==0x40u && WAKE_NAND_CLEAR_CLE==0xefu,
               "IRAM boot handoff R1 and small-page R3");
/* Use the second ID byte, with the original single NOP after ALE. */
INLINE unsigned wake_uses_large_pages(void)
{
    SET(WAKE_NAND_LINES,FS_NAND_COMMAND);
    FS_NAND_IO=WAKE_NAND_READ_ID;
    CLR(WAKE_NAND_LINES,FS_NAND_COMMAND);
    SET(WAKE_NAND_LINES,FS_NAND_ADDRESS);
    FS_NAND_IO=WAKE_NAND_ID_ADDRESS;
    CLR(WAKE_NAND_LINES,FS_NAND_ADDRESS);
    __asm__ volatile("nop" ::: "memory");
    (void)FS_NAND_IO;
    return FS_NAND_IO>WAKE_NAND_ID_SPLIT;
}

INLINE void wake_select_sector(unsigned sector,unsigned large)
{
    SET(WAKE_NAND_LINES,FS_NAND_COMMAND);
    FS_NAND_IO=FS_NAND_CMD_READ;
    /* The small-page path uses a byte read/modify/write here. Only the
     * large-page path uses an atomic bit clear and a read confirm. */
    if(large) CLR(WAKE_NAND_LINES,FS_NAND_COMMAND);
    else FS_NAND_PORT.lines&=WAKE_NAND_CLEAR_CLE;
    SET(WAKE_NAND_LINES,FS_NAND_ADDRESS);
    if(large) fs_nand1_data(sector);
    else fs_nand0_sector(sector);
    CLR(WAKE_NAND_LINES,FS_NAND_ADDRESS);
    if(large) {
        SET(WAKE_NAND_LINES,FS_NAND_COMMAND);
        FS_NAND_IO=FS_NAND_CMD_READ_CONFIRM;
        CLR(WAKE_NAND_LINES,FS_NAND_COMMAND);
    }
    while(!(FS_NAND_PORT.lines&FS_NAND_READY_MASK)) {}
}

INLINE unsigned load_boot_stage(void)
{
    unsigned large=wake_uses_large_pages();
    volatile unsigned char *dst=(volatile unsigned char *)WAKE_BOOT_DEST;
    for(unsigned sector=WAKE_BOOT_FIRST_SECTOR;sector<WAKE_BOOT_LIMIT;sector++) {
        wake_select_sector(sector,large);
        for(unsigned n=0;n<FS_NAND_SECTOR_BYTES;n++) *dst++=FS_NAND_IO;
    }
    return large;
}

/* The next stage is downloaded code with no exposed function prototype.
 * Keep the complete handoff register context, including the part-dependent
 * scratch value. It may return to the saved main frame. */
INLINE void transfer_boot_stage(unsigned large)
{
    register unsigned r0 __asm__("r0")=0;
    register unsigned r1 __asm__("r1")=FS_NAND_READY_MASK;
    register unsigned r2 __asm__("r2")=WAKE_BOOT_END;
    register unsigned r3 __asm__("r3")=large ? C33_REG_ADDR(BBK_SCAN_TIMER.control) : WAKE_NAND_CLEAR_CLE;
    register unsigned r4 __asm__("r4")=WAKE_BOOT_DEST;
    register unsigned r5 __asm__("r5")=C33_REG_ADDR(C33_INTERRUPT.flags[7]);
    register unsigned r6 __asm__("r6")=WAKE_BOOT_LIMIT;
    register unsigned r7 __asm__("r7")=WAKE_NAND_LINES;
    register unsigned r8 __asm__("r8")=C33_REG_ADDR(FS_NAND_IO);
    register unsigned r9 __asm__("r9")=C33_REG_ADDR(FS_NAND_IO);
    register unsigned r10 __asm__("r10")=C33_REG_ADDR(BBK_RAIL_LEVELS[0]);
    register unsigned r11 __asm__("r11")=C33_REG_ADDR(BBK_RAIL_OUTPUT[0]);
    _Static_assert(C33_REG_ADDR(BBK_RAIL_OUTPUT[1])==C33_REG_ADDR(BBK_RAIL_OUTPUT[0])+1,
                   "adjacent boot rail registers");
    register unsigned r12 __asm__("r12")=r11;
    register unsigned r13 __asm__("r13")=C33_REG_ADDR(C33_INTERRUPT.enable[0]);
    register unsigned r14 __asm__("r14")=C33_REG_ADDR(BBK_IO_SELECTORS[4]);
    /* The original hands off with PSR=0 for either NAND geometry.
     * Choosing R3 above can leave the small-page comparison flags set.
     * Derive the adjacent rail from R11 so the explicit status restore
     * fits in the same IRAM slot and preserves the saved return PC. */
    __asm__ volatile("add %%r12, 1\n\tld.w %%psr, %%r0\n\tcall %%r4"
        : "+r"(r0),"+r"(r1),"+r"(r2),"+r"(r3),"+r"(r4),"+r"(r5),"+r"(r6),
          "+r"(r7),"+r"(r8),"+r"(r9),"+r"(r10),"+r"(r11),"+r"(r12),"+r"(r13),"+r"(r14)
        :: "cc", "memory");
}

__attribute__((used,noinline,section(".c_native_launcher_iram_EnterPower")))
void native_launcher_iram_EnterPower(unsigned reason)
{
    volatile wake_frame frame;
    frame.reason=reason&255;
    native_audio_ForceHardwareIdle();
    setup_vectors();
    shutdown_peripherals();
    await_wake(&frame);
    restart_clocks();
    restart_peripherals();
    physical_restore_psr(C33_PSR_CLEARED);
    /* This overwrites 0x0200..0x15ff, including the first bytes of
     * this very function. The remaining code must execute above it. */
    unsigned large=load_boot_stage();
    BBK_RETAINED.boot_marker=BBK_RETAINED.restart_flag==0x55 ? 0x55 : 0xaa;
    C33_INTERRUPT.enable[7]&=0xc3;
    SET(C33_REG_ADDR(C33_INTERRUPT.flags[7]),WAKE_KEY_IRQ_BIT);
    transfer_boot_stage(large);
}

LOCAL void shutdown_peripherals(void)
{

    /* Drive board power pins in the original order. */
    CLR(C33_REG_ADDR(C33_PORTS.pins[5]),5);
    CLR(C33_REG_ADDR(C33_PORTS.pins[4]),5);
    SET(C33_REG_ADDR(C33_PORTS.pins[6]),5);
    bbk_wake_delay4000(100);
    SET(C33_REG_ADDR(BBK_IO_LATCHES[3]),4);
    BBK_IO_SELECTORS[11]|=0x3;
    CLR(C33_REG_ADDR(BBK_IO_SELECTORS[11]),1);
    SET(C33_REG_ADDR(BBK_IO_LATCHES[2]),4);
    SET(C33_REG_ADDR(BBK_IO_LATCHES[2]),2);
    SET(C33_REG_ADDR(BBK_IO_LATCHES[3]),2);
    BBK_IO_SELECTORS[10]|=0x30;
    CLR(C33_REG_ADDR(BBK_IO_SELECTORS[10]),5);
    BBK_PEN_BUS.lines&=0xfe;
    BBK_IO_SELECTORS[8]&=0xfc;
    SET(C33_REG_ADDR(BBK_IO_SELECTORS[8]),0);
    SET(C33_REG_ADDR(BBK_PEN_BUS.direction),0);
    BBK_PEN_BUS.lines&=0xfd;
    BBK_IO_SELECTORS[8]&=0xf3;
    SET(C33_REG_ADDR(BBK_IO_SELECTORS[8]),2);
    SET(C33_REG_ADDR(BBK_PEN_BUS.direction),1);
    BBK_PEN_BUS.lines&=0xfb;
    BBK_IO_SELECTORS[8]&=0xcf;
    SET(C33_REG_ADDR(BBK_IO_SELECTORS[8]),4);
    SET(C33_REG_ADDR(BBK_PEN_BUS.direction),2);
    BBK_IO_SELECTORS[6]=0x0;
    C33_PORTS.pins[12]&=0xf1;
    CLR(C33_REG_ADDR(C33_PORTS.pins[15]),3);
    C33_PORTS.pins[13]&=0xf1;
    C33_PORTS.pins[14]|=0xe;
    BBK_IO_SELECTORS[0]&=0xcf;
    CLR(C33_REG_ADDR(C33_PORTS.pins[0]),3);
    SET(C33_REG_ADDR(C33_PORTS.pins[2]),3);
    CLR(C33_REG_ADDR(C33_PORTS.pins[1]),3);
    SET(C33_REG_ADDR(C33_PORTS.pins[9]),3);
    CLR(C33_REG_ADDR(C33_PORTS.pins[5]),6);
    CLR(C33_REG_ADDR(C33_PORTS.pins[4]),6);
    SET(C33_REG_ADDR(C33_PORTS.pins[6]),6);
    bbk_wake_delay4000(50);

    /* Three separate settling delays surround the controller and rail changes. */
    CLR(C33_REG_ADDR(BBK_LCD_GATE.brightness),0);
    BBK_LCD_GATE.levels[0]&=0xfc;
    SET(C33_REG_ADDR(BBK_LCD_GATE.setup),0);
    CLR(C33_REG_ADDR(BBK_IO_LATCHES[2]),0);
    SET(C33_REG_ADDR(BBK_IO_LATCHES[3]),0);
    BBK_IO_SELECTORS[10]|=0x3;
    CLR(C33_REG_ADDR(BBK_IO_SELECTORS[10]),1);
    BBK_LCD_GATE.brightness&=0x1;
    bbk_wake_delay4000(16);
    BBK_LCD_SETUP&=0xfffc;
    bbk_wake_delay4000(16);
    RAIL_KEY=0x96;
    SET(C33_REG_ADDR(BBK_RAIL_CONTROL[17]),1);
    bbk_wake_delay4000(16);

    /* Port mux, audio and peripheral pins. */
    C33_PORTS.pins[8]&=0xcf;
    C33_PORTS.pins[10]|=0x30;
    C33_PORTS.pins[9]&=0xcf;
    C33_PORTS.pins[8]&=0x3f;
    SET(C33_REG_ADDR(C33_PORTS.pins[10]),7);
    CLR(WAKE_NAND_LINES,FS_NAND_WRITE);
    CLR(C33_REG_ADDR(C33_PORTS.pins[10]),6);
    BBK_IO_SELECTORS[7]&=0xf0;
    C33_PORTS.pins[12]&=0xcf;
    C33_PORTS.pins[14]|=0x30;
    C33_PORTS.pins[13]|=0x30;
    CLR(C33_REG_ADDR(BBK_IO_SELECTORS[10]),3);
    SET(C33_REG_ADDR(BBK_IO_SELECTORS[10]),2);
    CLR(C33_REG_ADDR(BBK_IO_LATCHES[2]),1);
    SET(C33_REG_ADDR(BBK_IO_LATCHES[3]),1);
    BBK_BOARD_POWER[0]&=0xf0;
    BBK_ADC_GATE&=0xf8;
    SET(C33_REG_ADDR(BBK_ADC_GATE),0);
    BBK_BOARD_POWER[4]&=0xb0;
    BBK_BOARD_POWER[6]=0x0;
    BBK_BOARD_POWER[8]=0x0;
    BBK_IO_SELECTORS[12]&=0xf3;
    BBK_IO_SELECTORS[12]&=0xcf;
    BBK_IO_SELECTORS[12]&=0x3f;
    SET(C33_REG_ADDR(BBK_IO_LATCHES[5]),1);
    CLR(C33_REG_ADDR(BBK_IO_LATCHES[4]),1);
    SET(C33_REG_ADDR(BBK_IO_LATCHES[5]),2);
    CLR(C33_REG_ADDR(BBK_IO_LATCHES[4]),2);
    SET(C33_REG_ADDR(BBK_IO_LATCHES[5]),3);
    CLR(C33_REG_ADDR(BBK_IO_LATCHES[4]),3);
    CLR(C33_REG_ADDR(BBK_IO_SELECTORS[12]),1);
    SET(C33_REG_ADDR(BBK_IO_SELECTORS[12]),0);
    CLR(C33_REG_ADDR(BBK_IO_LATCHES[5]),0);
    SET(C33_REG_ADDR(BBK_IO_LATCHES[5]),0);
    BBK_RAIL_LEVELS[0]=0x15;
    BBK_RAIL_OUTPUT[1]|=0x7;
    BBK_RAIL_OUTPUT[0]&=0xf8;
    BBK_IO_SELECTORS[4]=0x0;
    C33_PORTS.pins[8]&=0xfc;
    C33_PORTS.pins[9]&=0xfc;
    C33_PORTS.pins[10]|=0x3;
    CLR(C33_REG_ADDR(BBK_IO_SELECTORS[10]),7);
    SET(C33_REG_ADDR(BBK_IO_SELECTORS[10]),6);
    CLR(C33_REG_ADDR(BBK_IO_LATCHES[2]),3);
    SET(C33_REG_ADDR(BBK_IO_LATCHES[3]),3);

    /* Interrupt masks and timer gates. */
    BBK_DISPLAY_LINK.first&=0xf7;
    C33_INTERRUPT.enable[0]&=0xc0;
    C33_INTERRUPT.enable[1]&=0xe0;
    C33_INTERRUPT.enable[2]&=0x33;
    C33_INTERRUPT.enable[3]&=0x33;
    C33_INTERRUPT.enable[4]&=0x33;
    C33_INTERRUPT.enable[5]&=0xf0;
    C33_INTERRUPT.enable[6]&=0xc0;
    C33_INTERRUPT.enable[7]&=0xc2;
    C33_INTERRUPT.enable[8]&=0xfc;
    C33_INTERRUPT.enable[9]&=0xc0;
    C33_IRQ_AUXILIARY[6]&=0x1f;
    (void)C33_INTERRUPT.route[4];
    C33_INTERRUPT.route[4]=0x0;
    (void)C33_INTERRUPT.route[5];
    C33_INTERRUPT.route[5]=0x0;
    (void)C33_INTERRUPT.route[6];
    C33_INTERRUPT.route[6]=0x0;
    C33_INTERRUPT.route[7]&=0x8;
    C33_INTERRUPT.route[12]&=0xc0;
    C33_IRQ_AUXILIARY[14]&=0x1f;
    C33_IRQ_AUXILIARY[20]&=0xf3;
    for(unsigned p=C33_REG_ADDR(C33_CLOCKS[7]);p<=C33_REG_ADDR(C33_CLOCKS[12]);p++) CLR(p,3);
    for(unsigned p=C33_REG_ADDR(C33_TIMERS[0].control);p<=C33_REG_ADDR(C33_TIMERS[5].control);p+=8) CLR(p,0);
    CLR(C33_REG_ADDR(C33_CLOCKS[13]),3);
    CLR(C33_REG_ADDR(C33_TIMERS8[0].control),C33_T8_RUN_BIT);
    CLR(C33_REG_ADDR(C33_CLOCKS[14]),3);
    CLR(C33_REG_ADDR(C33_TIMERS8[2].control),C33_T8_RUN_BIT);
    CLR(C33_REG_ADDR(C33_CLOCKS[14]),7);
    CLR(C33_REG_ADDR(C33_TIMERS8[3].control),C33_T8_RUN_BIT);
    CLR(C33_REG_ADDR(C33_CLOCKS[5]),3);
    CLR(C33_REG_ADDR(C33_CLOCK_CHANNELS[20]),0);
    CLR(C33_REG_ADDR(C33_CLOCKS[5]),7);
    CLR(C33_REG_ADDR(C33_LAUNCHER_TIMER[0]),0);
    CLR(C33_REG_ADDR(C33_CLOCKS[15]),3);
    CLR(C33_REG_ADDR(C33_ADC.control),2);

    /* Power-down pin directions. */
    BBK_IO_SELECTORS[8]=0x55;
    BBK_PEN_SELECT=0x55;
    BBK_PEN_BUS.direction=0xff;
    BBK_PEN_BUS.lines=0x0;
    C33_PORTS.pins[12]&=0xc1;
    CLR(C33_REG_ADDR(C33_PORTS.pins[15]),3);
    BBK_IO_SELECTORS[6]&=0x3;
    C33_PORTS.pins[14]|=0x3e;
    C33_PORTS.pins[13]&=0xc1;
    C33_PORTS.select[3]=0x1;
    BBK_LCD_GATE.levels[0]=0x0;
    BBK_LCD_GATE.levels[1]=0x0;
    BBK_LCD_GATE.levels[2]=0x0;
    BBK_LCD_GATE.setup=0xff;
    BBK_LCD_GATE.brightness=0x0;
    BBK_RAIL_OUTPUT[5]|=0xf;
    BBK_RAIL_OUTPUT[4]&=0xf0;

    /* Each protected register needs a fresh key write. */
    RAIL_KEY=0x96;
    SET(C33_REG_ADDR(BBK_RAIL_CONTROL[17]),1);
    RAIL_KEY=0x96;
    CLR(C33_REG_ADDR(BBK_RAIL_CONTROL[19]),7);
    RAIL_KEY=0x96;
    CLR(C33_REG_ADDR(BBK_LCD_CONFIG.settings),7);
    RAIL_KEY=0x96;
    BBK_RAIL_CONTROL[21]=0xff;
    RAIL_KEY=0x96;
    BBK_RAIL_CONTROL[22]|=0x3;

    /* Final port masks before switching the clock. */
    BBK_IO_SELECTORS[0]&=0xf0;
    C33_PORTS.pins[0]&=0xfc;
    C33_PORTS.pins[2]|=0x3;
    C33_PORTS.pins[1]&=0xfc;
    CLR(C33_REG_ADDR(BBK_RAIL_LEVELS[0]),5);
    SET(C33_REG_ADDR(BBK_RAIL_LEVELS[0]),4);
    SET(C33_REG_ADDR(BBK_RAIL_OUTPUT[1]),2);
    CLR(C33_REG_ADDR(BBK_RAIL_OUTPUT[0]),2);
    CLR(C33_REG_ADDR(C33_PORTS.pins[0]),2);
    BBK_IO_SELECTORS[0]&=0xcf;
    SET(C33_REG_ADDR(C33_PORTS.pins[2]),2);
    C33_PORTS.pins[1]&=0xfb;
    CLR(C33_REG_ADDR(C33_PORTS.pins[2]),4);
    SET(C33_REG_ADDR(C33_PORTS.pins[2]),5);
    C33_PORTS.pins[15]&=0xf;
    C33_PORTS.pins[0]&=0xf;
    CLR(C33_REG_ADDR(C33_PORTS.pins[1]),5);
    BBK_IO_SELECTORS[4]=0x0;
    CLR(C33_REG_ADDR(C33_PORTS.pins[8]),2);
    SET(C33_REG_ADDR(C33_PORTS.pins[10]),2);
    CLR(C33_REG_ADDR(C33_PORTS.pins[9]),2);
    CLR(C33_REG_ADDR(BBK_IO_SELECTORS[11]),3);
    SET(C33_REG_ADDR(BBK_IO_SELECTORS[11]),2);
    SET(C33_REG_ADDR(BBK_IO_LATCHES[3]),5);
    CLR(C33_REG_ADDR(BBK_IO_LATCHES[2]),5);
    BBK_RAIL_OUTPUT[7]=0xff;
    BBK_RAIL_OUTPUT[6]=0x0;
    CLR(C33_REG_ADDR(C33_PORTS.pins[15]),1);
    C33_PORTS.pins[4]&=0xf4;
    C33_PORTS.pins[5]&=0xf4;
    C33_PORTS.pins[6]|=0xb;
    CLR(C33_REG_ADDR(C33_PORTS.pins[15]),6);
    CLR(C33_REG_ADDR(C33_PORTS.pins[0]),6);
    SET(C33_REG_ADDR(C33_PORTS.pins[2]),6);
    CLR(C33_REG_ADDR(C33_PORTS.pins[1]),6);
    BBK_RAIL_CONTROL[0]=0x0;
    BBK_IO_SELECTORS[12]=0x0;
    BBK_RAIL_LEVELS[0]=0x0;
    BBK_BOARD_POWER[1]|=0x1b;
    CLR(C33_REG_ADDR(BBK_IO_LATCHES[2]),3);
    CLR(C33_REG_ADDR(BBK_IO_LATCHES[2]),1);
    CLR(C33_REG_ADDR(C33_INTERRUPT.enable[0]),BBK_WAKE_BANK0_BIT);
    C33_INTERRUPT.enable[7]&=~BBK_WAKE_BANK7;
    C33_INTERRUPT.flags[7]|=BBK_WAKE_BANK7;
    SET(C33_REG_ADDR(C33_INTERRUPT.flags[0]),BBK_WAKE_BANK0_BIT);
    C33_INTERRUPT.priority[12]=0x66;
    C33_INTERRUPT.priority[2]&=0xf8;
    C33_INTERRUPT.priority[2]|=0x6;
    C33_PORTS.select[7]&=0xf0;
    C33_PORTS.select[7]|=0xa;
    C33_PORTS.select[8]&=0xcf;
    C33_PORTS.select[9]|=0x30;
    C33_INTERRUPT.enable[7]&=0xc3;
    SET(C33_REG_ADDR(C33_INTERRUPT.enable[7]),WAKE_KEY_IRQ_BIT);
    BBK_WAKE_STATE.key_wait_counter=WAKE_RELEASE_BUDGET;
}

LOCAL void await_wake(volatile wake_frame *frame)
{
    /* Optional key release before enabling IRQs. The count at 0x1410
     * underflows to UINT_MAX on timeout, as on the factory board. */
    if(frame->reason) {
        unsigned count=BBK_WAKE_STATE.key_wait_counter;
        while(count-- && wake_key_down()) {}
        BBK_WAKE_STATE.key_wait_counter=count;
    }
    /* Only enable IRQs after the key wait. Keep the PSR snapshot, IE
     * update and restoration of the interrupted R0 consecutive. */
    __asm__ volatile("pushn %%r0\nld.w %%r0, %%psr\nor %%r0, %0\nld.w %%psr, %%r0\npopn %%r0"
                     :: "i"(C33_PSR_IE) : "cc","memory");
    CLOCK_KEY=0x96;
    C33_TONE_GATE[0]=3;
    CLOCK_KEY=0x96;
    C33_TONE_GATE[0]=1;
    for(;;) {
        sleep_once();
        if(BBK_WAKE_CAUSE==BBK_WAKE_RTC_EVENT) {
            if(alarm_fired(frame)) {
                CLR(BBK_RETAINED_ADDR(alarm.time.attr),0);
                BBK_RETAINED.alarm_pending=1;
                return;
            }
            BBK_WAKE_CAUSE=BBK_WAKE_FALLBACK;
        }
        if(BBK_WAKE_CAUSE!=BBK_WAKE_KEY_EDGE) continue;
        /* Count all low samples, not a consecutive run. Complete the
         * entire window even when the result is already known. */
        unsigned low_samples=0;
        for(unsigned n=0;n<WAKE_KEY_SAMPLES;n++) {
            bbk_wake_delay4(WAKE_KEY_DELAY);
            if(wake_key_down()) ++low_samples;
        }
        if(low_samples>=WAKE_KEY_MIN_LOW) return;
    }
}

LOCAL void restart_peripherals(void)
{
    /* Restore board clocks and the boot media interface. */
    CLR(C33_REG_ADDR(C33_CLOCKS[13]),7);
    SET(C33_REG_ADDR(C33_PORTS.pins[5]),5);
    bbk_wake_delay4000(50);
    C33_TONE_GATE[1]=0x0;
    BBK_BOARD_POWER[1]=0x0;
    BBK_IO_SELECTORS[12]=0x1;
    BBK_RAIL_LEVELS[0]=0x35;
    C33_BUS_BYTES[17]=0x4;
    SET(C33_REG_ADDR(BBK_BOARD_POWER[0]),3);
    BBK_ADC_GATE|=0x7;
    BBK_BOARD_POWER[4]|=0x4f;
    SET(C33_REG_ADDR(BBK_IO_LATCHES[5]),0);
    SET(C33_REG_ADDR(BBK_IO_LATCHES[4]),0);
    CLR(C33_REG_ADDR(BBK_IO_LATCHES[4]),0);
    SET(C33_REG_ADDR(BBK_BOARD_POWER[4]),2);
    CLR(C33_REG_ADDR(C33_PORTS.pins[11]),3);
    CLR(C33_REG_ADDR(C33_PORTS.pins[8]),4);
    CLR(WAKE_NAND_LINES,FS_NAND_COMMAND);
    SET(C33_REG_ADDR(C33_PORTS.pins[10]),4);
    CLR(C33_REG_ADDR(C33_PORTS.pins[11]),2);
    CLR(C33_REG_ADDR(C33_PORTS.pins[8]),5);
    CLR(WAKE_NAND_LINES,FS_NAND_ADDRESS);
    SET(C33_REG_ADDR(C33_PORTS.pins[10]),5);
    CLR(C33_REG_ADDR(C33_PORTS.pins[11]),1);
    CLR(C33_REG_ADDR(C33_PORTS.pins[8]),6);
    SET(WAKE_NAND_LINES,FS_NAND_READY);
    CLR(C33_REG_ADDR(C33_PORTS.pins[10]),6);
    BBK_IO_SELECTORS[7]&=0xfc;
    SET(C33_REG_ADDR(BBK_IO_SELECTORS[7]),0);
    BBK_IO_SELECTORS[7]&=0xf3;
    SET(C33_REG_ADDR(BBK_IO_SELECTORS[7]),2);
    BBK_IO_AUXILIARY[3]=0x0;
    C33_BUS_BYTES[0]=0x42;
    BBK_IO_SELECTORS[10]&=0xf3;
    SET(C33_REG_ADDR(BBK_IO_SELECTORS[10]),2);
    CLR(C33_REG_ADDR(BBK_IO_LATCHES[2]),1);
    SET(C33_REG_ADDR(BBK_IO_LATCHES[3]),1);
    CLR(C33_REG_ADDR(C33_PORTS.pins[11]),0);
    CLR(C33_REG_ADDR(C33_PORTS.pins[8]),7);
    CLR(WAKE_NAND_LINES,FS_NAND_WRITE);
    SET(C33_REG_ADDR(C33_PORTS.pins[10]),7);
    BBK_IO_AUXILIARY[0]&=0xfc;
    C33_PORTS.pins[5]=0x3f;
    C33_PORTS.pins[6]=0x5f;
}

