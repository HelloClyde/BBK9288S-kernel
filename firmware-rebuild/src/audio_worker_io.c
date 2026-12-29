/* SPDX-License-Identifier: Apache-2.0
 * Driver power transitions, register access and worker configuration.
 * Volatile polling follows the firmware's bounded ready test and the
 * unbounded TX/RX status waits. Delays retain counts, not wall timing.
 */
#include "native_audio_registers.h"
#include "native_audio_levels.h"
#include "native_boot_io.h"
#include "native_audio_ring.h"
#include "native_audio_worker_io.h"
#define AUDIO_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define INLINE static inline __attribute__((always_inline))
#define WORD(a) (*(volatile unsigned *)(a))
#define HALF(a) (*(volatile unsigned short *)(a))
#define BYTE(a) (*(volatile unsigned char *)(a))
#define SET(a,n) (BYTE(a)|=(unsigned char)(1u<<(n)))
#define CLEAR(a,n) (BYTE(a)&=(unsigned char)~(1u<<(n)))
#define HEAD WORD(NATIVE_AUDIO_RAM_REGISTERS_HEAD)
#define TAIL WORD(NATIVE_AUDIO_RAM_REGISTERS_TAIL)
#define QUEUE NATIVE_AUDIO_RAM_REGISTERS_SLOTS
#define INDEX WORD(NATIVE_AUDIO_RAM_LYRIC_CURRENT)
#include "native_runtime_bytes.h"

AUDIO_FN(native_audio_SecondaryVolume)
unsigned native_audio_SecondaryVolume(void)
{
    return native_settings_SecondaryVolumePercent();
}
AUDIO_FN(native_audio_PrimaryVolume)
unsigned native_audio_PrimaryVolume(void)
{
    return native_settings_GetPrimaryVolume();
}

AUDIO_FN(native_audio_NextLyric)
const native_audio_lyric_tag *native_audio_NextLyric(void)
{
    if (!WORD(BBK_IO_STORAGE_LYRIC_LOADED)) return 0;
    unsigned last=WORD(NATIVE_AUDIO_RAM_LYRIC_COUNT)-1;
    unsigned current=INDEX;
    if ((int)current>=(int)last) return 0;
    current++;
    INDEX=current;
    return (const native_audio_lyric_tag *)(WORD(NATIVE_AUDIO_RAM_LYRIC_TAGS)+sizeof(native_audio_lyric_tag)*current);
}

AUDIO_FN(native_audio_InitPins)
void native_audio_InitPins(void)
{
    SET(C33_REG_ADDR(BBK_BOARD_POWER[8]),0);
    BBK_RAIL_LEVELS[6]&=0xfcu;
    CLEAR(C33_REG_ADDR(BBK_RAIL_OUTPUT[7]),0);
    SET(C33_REG_ADDR(BBK_IO_LATCHES[2]),4);
    SET(C33_REG_ADDR(BBK_IO_LATCHES[3]),4);
    BBK_IO_SELECTORS[11]|=3u;
    CLEAR(C33_REG_ADDR(BBK_IO_SELECTORS[11]),1);
    CLEAR(C33_REG_ADDR(BBK_IO_LATCHES[0]),2);
    BBK_IO_SELECTORS[8]&=0xcfu;
    SET(C33_REG_ADDR(BBK_IO_SELECTORS[8]),4);
    SET(C33_REG_ADDR(BBK_IO_LATCHES[1]),2);
    CLEAR(C33_REG_ADDR(BBK_RAIL_OUTPUT[6]),7);
    SET(C33_REG_ADDR(BBK_RAIL_OUTPUT[7]),7);
    SET(C33_REG_ADDR(BBK_IO_LATCHES[2]),0);
    SET(C33_REG_ADDR(BBK_IO_LATCHES[3]),0);
    BBK_IO_SELECTORS[10]|=3u;
    CLEAR(C33_REG_ADDR(BBK_IO_SELECTORS[10]),1);
    CLEAR(C33_REG_ADDR(BBK_IO_LATCHES[2]),2);
    SET(C33_REG_ADDR(BBK_IO_LATCHES[3]),2);
    BBK_IO_SELECTORS[10]|=0x30u;
    CLEAR(C33_REG_ADDR(BBK_IO_SELECTORS[10]),5);
    SET(C33_REG_ADDR(BBK_IO_LATCHES[0]),1);
    SET(C33_REG_ADDR(BBK_IO_LATCHES[0]),0);
    BBK_IO_SELECTORS[8]&=0xfcu;
    SET(C33_REG_ADDR(BBK_IO_SELECTORS[8]),0);
    BBK_IO_SELECTORS[8]&=0xf3u;
    SET(C33_REG_ADDR(BBK_IO_SELECTORS[8]),2);
    SET(C33_REG_ADDR(BBK_IO_LATCHES[1]),0);
    SET(C33_REG_ADDR(BBK_IO_LATCHES[1]),1);
    BBK_IO_SELECTORS[0]&=0x3fu;
    CLEAR(C33_REG_ADDR(C33_PORTS.pins[0]),3);
    CLEAR(C33_REG_ADDR(C33_PORTS.pins[2]),3);
    CLEAR(C33_REG_ADDR(BBK_IO_LATCHES[0]),0);
    CLEAR(C33_REG_ADDR(BBK_IO_LATCHES[0]),1);
    BBK_IO_SELECTORS[6]=0x40u;
    C33_PORTS.pins[12]&=0xf1u;
    CLEAR(C33_REG_ADDR(C33_PORTS.pins[15]),3);
    C33_PORTS.pins[13]&=0xf9u;
    C33_PORTS.pins[14]|=6u;
    CLEAR(C33_REG_ADDR(BBK_BOARD_POWER[0]),2);
}

AUDIO_FN(native_audio_ClearRegisterQueue)
void native_audio_ClearRegisterQueue(void)
{
    HEAD=0;
    TAIL=0;
    (void)native_runtime_memset(QUEUE,0,AUDIO_QUEUE_BYTES);
}

AUDIO_FN(native_audio_InitDriver)
int native_audio_InitDriver(void)
{
    native_audio_InitPins();
    WORD(NATIVE_AUDIO_RAM_DRIVER_VOLUME)=50;
    WORD(NATIVE_AUDIO_RAM_DRIVER_EQ)=0;
    WORD(NATIVE_AUDIO_RAM_DRIVER_CHANNEL)=0;
    WORD(NATIVE_AUDIO_RAM_DRIVER_ENABLED)=0;
    WORD(NATIVE_AUDIO_RAM_DRIVER_RATE)=8000;
    WORD(NATIVE_AUDIO_RAM_DRIVER_SHUTDOWN_COUNT)=0;
    WORD(NATIVE_AUDIO_RAM_DRIVER_SHUTTING_DOWN)=0;
    native_audio_ClearRegisterQueue();
    return 1;
}

INLINE int ready(void)
{
    unsigned left=8000000;
    while (left && !(C33_PORTS.pins[1]&8u)) left--;
    return left!=0;
}
INLINE void wait_tx(void)
{
    while (!(BBK_AUDIO_LINK.status&16u)) {}
}
AUDIO_FN(native_audio_EnableStream)
int native_audio_EnableStream(void)
{
    BBK_AUDIO_LINK.control|=1u;
    (void)native_audio_SendRegister(0,0x804);
    native_audio_ControlDelay(1);
    if (!ready()) {
        if (native_audio_ResetHardware()==-1) return -1;
    } else {
        (void)native_audio_SendRegister(3,0x83e8);
        if (!ready()) return -1;
        unsigned index=native_runtime_signed_divide(WORD(NATIVE_AUDIO_RAM_DRIVER_VOLUME)*AUDIO_LEVEL_STEPS,AUDIO_LEVEL_RESTORE_DIVISOR);
        (void)native_audio_SendRegister(AUDIO_LEVEL_REGISTER,native_audio_level_word(BBK_ROM_AUDIO_MIXER_VOLUME,index));
        CLEAR(C33_REG_ADDR(BBK_IO_LATCHES[0]),0);
        for (unsigned n=0;n<4;n++) {
            wait_tx();
            BBK_AUDIO_LINK.transmit=0;
        }
        wait_tx();
        SET(C33_REG_ADDR(BBK_IO_LATCHES[0]),0);
    }
    SET(C33_REG_ADDR(C33_CLOCKS[11]),3);
    SET(C33_REG_ADDR(C33_TIMERS[4].control),0);
    SET(C33_REG_ADDR(C33_INTERRUPT.enable[0]),3);
    return 0;
}

AUDIO_FN(native_audio_DisableStream)
void native_audio_DisableStream(void)
{
    CLEAR(C33_REG_ADDR(C33_INTERRUPT.enable[0]),3);
    CLEAR(C33_REG_ADDR(C33_TIMERS[4].control),0);
    CLEAR(C33_REG_ADDR(C33_CLOCKS[11]),3);
    BBK_AUDIO_LINK.control&=0xfffeu;
}

AUDIO_FN(native_audio_SetInputRate)
void native_audio_SetInputRate(unsigned rate)
{
    if (rate-1000u<=47000u) WORD(NATIVE_AUDIO_RAM_DRIVER_RATE)=rate;
}

INLINE unsigned read_register(unsigned reg,unsigned little_endian)
{
    if (!WORD(NATIVE_AUDIO_RAM_DRIVER_ENABLED)) return 0;
    CLEAR(C33_REG_ADDR(BBK_IO_LATCHES[0]),1);
    wait_tx();
    BBK_AUDIO_LINK.transmit=3;
    wait_tx();
    BBK_AUDIO_LINK.transmit=(unsigned short)(signed char)reg;
    wait_tx();
    BBK_AUDIO_LINK.transmit=255;
    wait_tx();
    for (volatile unsigned n=0;n<200;n++) {}
    while (!(BBK_AUDIO_LINK.status&4u)) {}
    unsigned first=(unsigned char)BBK_AUDIO_LINK.receive;
    BBK_AUDIO_LINK.transmit=255;
    wait_tx();
    for (volatile unsigned n=0;n<20;n++) {}
    while (!(BBK_AUDIO_LINK.status&4u)) {}
    unsigned second=(unsigned char)BBK_AUDIO_LINK.receive;
    SET(C33_REG_ADDR(BBK_IO_LATCHES[0]),1);
    return little_endian ? first|(second<<8) : (first<<8)|second;
}

AUDIO_FN(native_audio_ReadRegister)
unsigned native_audio_ReadRegister(unsigned reg)
{
    return read_register(reg,0);
}
AUDIO_FN(native_audio_ReadSample)
unsigned native_audio_ReadSample(unsigned reg)
{
    return read_register(reg,1);
}

AUDIO_FN(native_audio_DequeueRegister)
int native_audio_DequeueRegister(unsigned *reg,unsigned *value)
{
    unsigned cursor=HEAD;
    if (cursor==TAIL) return 0;
    *reg=WORD(AUDIO_QUEUE_FIELD(HEAD,reg));
    *value=WORD(AUDIO_QUEUE_FIELD(HEAD,value));
    cursor=HEAD;
    unsigned next=cursor+1;
    unsigned rounded=(int)next<0 ? cursor+AUDIO_QUEUE_COUNT : next;
    HEAD=next-(rounded&~(AUDIO_QUEUE_COUNT-1u));
    return 1;
}
AUDIO_FN(native_audio_DrainRegisterQueue)
void native_audio_DrainRegisterQueue(void)
{
    unsigned reg,value;
    while (native_audio_DequeueRegister(&reg,&value))
        (void)native_audio_SendRegister((unsigned)(signed char)reg,(unsigned short)value);
}
