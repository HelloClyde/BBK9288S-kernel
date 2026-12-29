/* SPDX-License-Identifier: Apache-2.0
 * Audio driver controls, mixer switches and fixed preference descriptors. */
#include "native_gui_font_rom.h"
#include "native_audio_levels.h"
#include "native_audio_mixer_lists.h"
#include "native_audio_close_stop.h"
#include "native_audio_volume.h"
#include "native_runtime_integer.h"
#define AUDIO_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define WORD(a) (*(volatile unsigned *)(unsigned)(a))

AUDIO_FN(native_audio_DriverMute)
void native_audio_DriverMute(short on)
{
    /* The unmute divisor is 100, unlike SetVolume's 101. */
    unsigned value=AUDIO_LEVEL_MUTED;
    if (!on) {
        unsigned index=native_runtime_signed_divide(WORD(NATIVE_AUDIO_RAM_DRIVER_VOLUME)*AUDIO_LEVEL_STEPS,AUDIO_LEVEL_RESTORE_DIVISOR);
        value=native_audio_level_word(BBK_ROM_AUDIO_MIXER_VOLUME,index);
    }
    (void)native_audio_QueueRegister(AUDIO_LEVEL_REGISTER,value);
}

AUDIO_FN(native_audio_DriverGetVolume)
int native_audio_DriverGetVolume(void)
{
    return (int)WORD(NATIVE_AUDIO_RAM_DRIVER_VOLUME);
}

AUDIO_FN(native_audio_DriverSetEQ)
void native_audio_DriverSetEQ(int eq)
{
    if ((unsigned)eq>=AUDIO_EQ_PRESETS) return;
    (void)native_audio_QueueRegister(AUDIO_EQ_REGISTER,native_audio_level_word(BBK_ROM_AUDIO_MIXER_EQUALIZER,(unsigned)eq));
    WORD(NATIVE_AUDIO_RAM_DRIVER_EQ)=(unsigned)eq;
}

AUDIO_FN(native_audio_DriverGetEQ)
int native_audio_DriverGetEQ(void)
{
    return (int)WORD(NATIVE_AUDIO_RAM_DRIVER_EQ);
}

AUDIO_FN(native_audio_DriverSetChannel)
void native_audio_DriverSetChannel(int channel)
{
    WORD(NATIVE_AUDIO_RAM_DRIVER_CHANNEL)=(unsigned)channel<=2u ? (unsigned)channel : 0;
    native_audio_DriverSetVolume((int)WORD(NATIVE_AUDIO_RAM_DRIVER_VOLUME));
}

AUDIO_FN(native_audio_DriverGetChannel)
int native_audio_DriverGetChannel(void)
{
    return (int)WORD(NATIVE_AUDIO_RAM_DRIVER_CHANNEL);
}

/* The two original public source APIs at 02090586/0209058a each consist
 * of ld.w r4,1 and ret. They succeed without inspecting the descriptor. */
AUDIO_FN(native_audio_MSourceOpen)
short native_audio_MSourceOpen(native_audio_mix_source *source)
{
    (void)source;
    return 1;
}

AUDIO_FN(native_audio_MSourceClose)
short native_audio_MSourceClose(native_audio_mix_source *source)
{
    (void)source;
    return 1;
}

AUDIO_FN(native_audio_MStart)
short native_audio_MStart(void)
{
    if (!AUDIO_MIX_STATE.open || AUDIO_MIX_STATE.running) return 0;
    AUDIO_MIX_STATE.running=1;
    return 1;
}

AUDIO_FN(native_audio_MStop)
short native_audio_MStop(void)
{
    if (!AUDIO_MIX_STATE.open || !AUDIO_MIX_STATE.running) return 0;
    AUDIO_MIX_STATE.running=0;
    return 1;
}

AUDIO_FN(native_audio_MClose)
short native_audio_MClose(void)
{
    if (!AUDIO_MIX_STATE.open) return 0;
    (void)native_audio_Close((int)AUDIO_MIX_STATE.handle);
    AUDIO_MIX_STATE.open=0;
    return 1;
}

AUDIO_FN(native_audio_GetFavParam)
void *native_audio_GetFavParam(void)
{
    WORD(NATIVE_AUDIO_RAM_FAVORITES_MILLISECONDS)=NATIVE_AUDIO_RAM_PROGRESS_MILLISECONDS;
    WORD(NATIVE_AUDIO_RAM_FAVORITES_FIRST)=BBK_RAW_FONT(narrow_8x16);
    WORD(NATIVE_AUDIO_RAM_FAVORITES_SECOND)=BBK_GBK_FONT(glyph);
    return (void *)NATIVE_AUDIO_RAM_FAVORITES_MILLISECONDS;
}
