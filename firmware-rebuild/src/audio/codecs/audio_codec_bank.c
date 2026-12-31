/* SPDX-License-Identifier: Apache-2.0
 * Dispatch entries with no argument-dependent behavior and nine state
 * initializers. Each return-only entry below is the entire original
 * two-instruction body, explicitly checked at its own vector position.
 */
#include "native_audio_mixer_lists.h"
#include "native_audio_codec_contexts.h"
#include "native_audio_codec_bank.h"
#define AUDIO_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#include "native_runtime_bytes.h"

AUDIO_FN(native_audio_codec_InitMP3)
int native_audio_codec_InitMP3(void)
{
    (void)native_runtime_memset((unsigned)native_audio_ram_mp3_contexts,0,
                                sizeof(native_audio_ram_mp3_contexts));
    return 1;
}

/* 0208c672, original column 4, codec 0. */
AUDIO_FN(native_audio_codec_BlockMP3)
long native_audio_codec_BlockMP3(int index,const void *data,long bytes)
{
    (void)index;
    (void)data;
    (void)bytes;
    return 0;
}

/* 0208c676, original column 5, codec 0. */
AUDIO_FN(native_audio_codec_Operation5MP3)
int native_audio_codec_Operation5MP3(void)
{
    return 0;
}

AUDIO_FN(native_audio_codec_InitASF)
int native_audio_codec_InitASF(void)
{
    (void)native_runtime_memset((unsigned)native_audio_ram_asf_contexts,0,
                                sizeof(native_audio_ram_asf_contexts));
    return 1;
}

/* 0208d5d2, original column 4, codec 1. */
AUDIO_FN(native_audio_codec_BlockASF)
long native_audio_codec_BlockASF(int index,const void *data,long bytes)
{
    (void)index;
    (void)data;
    (void)bytes;
    return 0;
}

/* 0208d5d6, original column 5, codec 1. */
AUDIO_FN(native_audio_codec_Operation5ASF)
int native_audio_codec_Operation5ASF(void)
{
    return 0;
}

/* 0208d5da, original column 6, codec 1. */
AUDIO_FN(native_audio_codec_WriteASF)
long native_audio_codec_WriteASF(int index,const void *data,long bytes)
{
    (void)index;
    (void)data;
    (void)bytes;
    return 0;
}

AUDIO_FN(native_audio_codec_InitWAV)
int native_audio_codec_InitWAV(void)
{
    (void)native_runtime_memset((unsigned)native_audio_ram_wav_contexts,0,
                                sizeof(native_audio_ram_wav_contexts));
    return 1;
}

/* 0208ed5c, original column 4, codec 2. */
AUDIO_FN(native_audio_codec_BlockWAV)
long native_audio_codec_BlockWAV(int index,const void *data,long bytes)
{
    (void)index;
    (void)data;
    (void)bytes;
    return 0;
}

/* 0208ed60, original column 5, codec 2. */
AUDIO_FN(native_audio_codec_Operation5WAV)
int native_audio_codec_Operation5WAV(void)
{
    return 0;
}

/* 0208ed64, original column 6, codec 2. */
AUDIO_FN(native_audio_codec_WriteWAV)
long native_audio_codec_WriteWAV(int index,const void *data,long bytes)
{
    (void)index;
    (void)data;
    (void)bytes;
    return 0;
}

AUDIO_FN(native_audio_codec_InitMID)
int native_audio_codec_InitMID(void)
{
    (void)native_runtime_memset((unsigned)native_audio_ram_mid_contexts,0,
                                sizeof(native_audio_ram_mid_contexts));
    return 1;
}

/* 0208e444, original column 4, codec 3. */
AUDIO_FN(native_audio_codec_BlockMID)
long native_audio_codec_BlockMID(int index,const void *data,long bytes)
{
    (void)index;
    (void)data;
    (void)bytes;
    return 0;
}

/* 0208e448, original column 5, codec 3. */
AUDIO_FN(native_audio_codec_Operation5MID)
int native_audio_codec_Operation5MID(void)
{
    return 0;
}

/* 0208e44c, original column 6, codec 3. */
AUDIO_FN(native_audio_codec_WriteMID)
long native_audio_codec_WriteMID(int index,const void *data,long bytes)
{
    (void)index;
    (void)data;
    (void)bytes;
    return 0;
}

AUDIO_FN(native_audio_codec_InitPCM)
int native_audio_codec_InitPCM(void)
{
    (void)native_runtime_memset((unsigned)native_audio_ram_pcm_contexts,0,
                                sizeof(native_audio_ram_pcm_contexts));
    return 1;
}

/* 0208ccc0, original column 4, codec 4. */
AUDIO_FN(native_audio_codec_BlockPCM)
long native_audio_codec_BlockPCM(int index,const void *data,long bytes)
{
    (void)index;
    (void)data;
    (void)bytes;
    return 0;
}

/* 0208ccc4, original column 5, codec 4. */
AUDIO_FN(native_audio_codec_Operation5PCM)
int native_audio_codec_Operation5PCM(void)
{
    return 0;
}

AUDIO_FN(native_audio_codec_InitADP)
int native_audio_codec_InitADP(void)
{
    (void)native_runtime_memset((unsigned)native_audio_ram_adp_contexts,0,
                                sizeof(native_audio_ram_adp_contexts));
    return 1;
}

/* 0208f188, original column 2, codec 5. */
AUDIO_FN(native_audio_codec_SeekADP)
int native_audio_codec_SeekADP(int index,long time)
{
    (void)index;
    (void)time;
    return 1;
}

/* 0208f18c, original column 3, codec 5. */
AUDIO_FN(native_audio_codec_ReadADP)
long native_audio_codec_ReadADP(int index,void *out,long bytes)
{
    (void)index;
    (void)out;
    (void)bytes;
    return 0;
}

/* 0208f240, original column 5, codec 5. */
AUDIO_FN(native_audio_codec_Operation5ADP)
int native_audio_codec_Operation5ADP(void)
{
    return 0;
}

/* 0208f244, original column 6, codec 5. */
AUDIO_FN(native_audio_codec_WriteADP)
long native_audio_codec_WriteADP(int index,const void *data,long bytes)
{
    (void)index;
    (void)data;
    (void)bytes;
    return 0;
}

AUDIO_FN(native_audio_codec_InitBLM)
int native_audio_codec_InitBLM(void)
{
    (void)native_runtime_memset((unsigned)native_audio_ram_blm_contexts,0,
                                sizeof(native_audio_ram_blm_contexts));
    return 1;
}

/* 0208f934, original column 4, codec 6. */
AUDIO_FN(native_audio_codec_BlockBLM)
long native_audio_codec_BlockBLM(int index,const void *data,long bytes)
{
    (void)index;
    (void)data;
    (void)bytes;
    return 0;
}

/* 0208f938, original column 5, codec 6. */
AUDIO_FN(native_audio_codec_Operation5BLM)
int native_audio_codec_Operation5BLM(void)
{
    return 0;
}

/* 0208f93c, original column 6, codec 6. */
AUDIO_FN(native_audio_codec_WriteBLM)
long native_audio_codec_WriteBLM(int index,const void *data,long bytes)
{
    (void)index;
    (void)data;
    (void)bytes;
    return 0;
}

AUDIO_FN(native_audio_codec_InitMIX)
int native_audio_codec_InitMIX(void)
{
    (void)native_runtime_memset((unsigned)native_audio_ram_mix_contexts,0,
                                sizeof(native_audio_ram_mix_contexts));
    return 1;
}

/* 02090160, original column 4, codec 7. */
AUDIO_FN(native_audio_codec_BlockMIX)
long native_audio_codec_BlockMIX(int index,const void *data,long bytes)
{
    (void)index;
    (void)data;
    (void)bytes;
    return 0;
}

/* 02090164, original column 5, codec 7. */
AUDIO_FN(native_audio_codec_Operation5MIX)
int native_audio_codec_Operation5MIX(void)
{
    return 0;
}

/* 02090168, original column 6, codec 7. */
AUDIO_FN(native_audio_codec_WriteMIX)
long native_audio_codec_WriteMIX(int index,const void *data,long bytes)
{
    (void)index;
    (void)data;
    (void)bytes;
    return 0;
}

AUDIO_FN(native_audio_codec_InitMixer)
int native_audio_codec_InitMixer(void)
{
    AUDIO_MIX_STATE.open=0;
    AUDIO_MIX_STATE.running=0;
    return 1;
}
