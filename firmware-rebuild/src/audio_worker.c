/* SPDX-License-Identifier: Apache-2.0
 * Audio task at 02088b2e. The codec vectors are RAM data, initialized
 * once by this task before any streams are serviced. Keep the original
 * codec order, including MID before WAV. Each RHS must be a C symbol.
 */
#include "native_audio_codec_list.h"
#include "native_audio_registers.h"
#include "native_audio_mixer_lists.h"
#include "native_audio_codec_contexts.h"
#include "native_audio_worker.h"
#define AUDIO_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#include "native_runtime_bytes.h"

/* Expand to the original eight typed volatile stores per codec.
 * Keep the separate Init pass below: all vectors must be installed first. */
#define INSTALL_AUDIO_CODEC(name) \
    AUDIO_FACTORY[STREAM_##name]    = native_audio_codec_Open##name; \
    AUDIO_CLOSE[STREAM_##name]      = native_codec_Close##name; \
    AUDIO_SEEK[STREAM_##name]       = native_audio_codec_Seek##name; \
    AUDIO_READ[STREAM_##name]       = native_audio_codec_Read##name; \
    AUDIO_BLOCK[STREAM_##name]      = native_audio_codec_Block##name; \
    AUDIO_OPERATION5[STREAM_##name] = native_audio_codec_Operation5##name; \
    AUDIO_WRITE[STREAM_##name]      = native_audio_codec_Write##name; \
    AUDIO_STATUS[STREAM_##name]     = native_codec_Status##name;

#define INIT_AUDIO_CODEC(name) (void)native_audio_codec_Init##name();

AUDIO_FN(native_audio_Worker)
void native_audio_Worker(void)
{
    volatile unsigned events;
    (void)native_audio_InitDriver();

    BBK_FOR_EACH_AUDIO_CODEC(INSTALL_AUDIO_CODEC)

    (void)native_runtime_memset(NATIVE_AUDIO_RAM_STREAMS_BASE,0xff,10*sizeof(native_audio_record64));
    AUDIO_HEADPHONE=0;
    AUDIO_WORD(NATIVE_AUDIO_RAM_TASK_STATE_CLEARED_BY_WORKER)=0;
    AUDIO_STALLED=0;
    AUDIO_COUNT=0;
    AUDIO_WORD(NATIVE_AUDIO_RAM_TASK_STATE_WAITERS)=0;
    AUDIO_WORD(NATIVE_AUDIO_RAM_TASK_STATE_ERROR)=0;
    AUDIO_ACTIVE=~0u;
    AUDIO_TICKS=0;
    AUDIO_WAITING=0;
    BBK_FOR_EACH_AUDIO_CODEC(INIT_AUDIO_CODEC)
    (void)native_audio_codec_InitMixer();

    (void)native_ros_clr_flg(7,~128u);
    for (;;) {
        (void)native_ros_twai_flg(&events,7,128,2,-1);
        (void)native_ros_clr_flg(7,~128u);
        for (;;) {
            int index;
            for (index=9;index>=0;--index) {
                volatile native_audio_record64 *record=AUDIO_RECORD(index);
                if (record->codec!=STREAM_NONE && record->state==STREAM_READY) break;
            }
            AUDIO_ACTIVE=(unsigned)index;
            if (index==-1) break;
            volatile native_audio_record64 *record=AUDIO_RECORD(index);
            if (record->codec==STREAM_PCM)
                native_audio_DriverSetVolume((int)native_audio_PrimaryVolume());
            if (record->mode&STREAM_PLAYBACK) native_audio_RunPlayback();
            else native_audio_RunRecording();
        }
        BBK_RAIL_OUTPUT[6]&=0x7fu;
    }
}

#undef INIT_AUDIO_CODEC
#undef INSTALL_AUDIO_CODEC

/* Fixed NOLOAD objects. No C startup clear is emitted for this storage. */
__attribute__((used,aligned(4),section(".bss.native_audio_ram_streams")))
native_audio_record64 volatile native_audio_ram_streams[10];
_Static_assert(sizeof(native_audio_ram_streams)==640,"native_audio_ram_streams");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_task_state")))
native_audio_worker_state volatile native_audio_ram_task_state;
_Static_assert(sizeof(native_audio_ram_task_state)==60,"native_audio_ram_task_state");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_factories")))
native_audio_factory_proc volatile native_audio_ram_factories[8];
_Static_assert(sizeof(native_audio_ram_factories)==32,"native_audio_ram_factories");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_closers")))
native_codec_close_proc volatile native_audio_ram_closers[8];
_Static_assert(sizeof(native_audio_ram_closers)==32,"native_audio_ram_closers");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_seekers")))
native_audio_codec_seek_proc volatile native_audio_ram_seekers[8];
_Static_assert(sizeof(native_audio_ram_seekers)==32,"native_audio_ram_seekers");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_readers")))
native_audio_codec_read_proc volatile native_audio_ram_readers[8];
_Static_assert(sizeof(native_audio_ram_readers)==32,"native_audio_ram_readers");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_blocks")))
native_audio_codec_write_proc volatile native_audio_ram_blocks[8];
_Static_assert(sizeof(native_audio_ram_blocks)==32,"native_audio_ram_blocks");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_operation5")))
native_audio_codec_operation5_proc volatile native_audio_ram_operation5[8];
_Static_assert(sizeof(native_audio_ram_operation5)==32,"native_audio_ram_operation5");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_writers")))
native_audio_codec_write_proc volatile native_audio_ram_writers[8];
_Static_assert(sizeof(native_audio_ram_writers)==32,"native_audio_ram_writers");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_statuses")))
native_codec_status_proc volatile native_audio_ram_statuses[8];
_Static_assert(sizeof(native_audio_ram_statuses)==32,"native_audio_ram_statuses");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_lyric")))
native_audio_lyric_state volatile native_audio_ram_lyric;
_Static_assert(sizeof(native_audio_ram_lyric)==76,"native_audio_ram_lyric");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_driver")))
native_audio_driver_state volatile native_audio_ram_driver;
_Static_assert(sizeof(native_audio_ram_driver)==28,"native_audio_ram_driver");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_registers")))
native_audio_register_queue volatile native_audio_ram_registers;
_Static_assert(sizeof(native_audio_ram_registers)==136,"native_audio_ram_registers");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_mp3_contexts")))
native_audio_address32 volatile native_audio_ram_mp3_contexts[NATIVE_AUDIO_CONTEXT_COUNT];
_Static_assert(sizeof(native_audio_ram_mp3_contexts)==40,"native_audio_ram_mp3_contexts");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_progress")))
native_audio_progress volatile native_audio_ram_progress;
_Static_assert(sizeof(native_audio_ram_progress)==8,"native_audio_ram_progress");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_favorites")))
native_audio_fav volatile native_audio_ram_favorites;
_Static_assert(sizeof(native_audio_ram_favorites)==12,"native_audio_ram_favorites");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_pcm_contexts")))
native_audio_address32 volatile native_audio_ram_pcm_contexts[NATIVE_AUDIO_CONTEXT_COUNT];
_Static_assert(sizeof(native_audio_ram_pcm_contexts)==40,"native_audio_ram_pcm_contexts");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_asf_contexts")))
native_audio_address32 volatile native_audio_ram_asf_contexts[NATIVE_AUDIO_CONTEXT_COUNT];
_Static_assert(sizeof(native_audio_ram_asf_contexts)==40,"native_audio_ram_asf_contexts");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_mid_contexts")))
native_audio_address32 volatile native_audio_ram_mid_contexts[NATIVE_AUDIO_CONTEXT_COUNT];
_Static_assert(sizeof(native_audio_ram_mid_contexts)==40,"native_audio_ram_mid_contexts");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_midi")))
native_audio_mid_state volatile native_audio_ram_midi;
_Static_assert(sizeof(native_audio_ram_midi)==20,"native_audio_ram_midi");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_wav_contexts")))
native_audio_address32 volatile native_audio_ram_wav_contexts[NATIVE_AUDIO_CONTEXT_COUNT];
_Static_assert(sizeof(native_audio_ram_wav_contexts)==40,"native_audio_ram_wav_contexts");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_adp_contexts")))
native_audio_address32 volatile native_audio_ram_adp_contexts[NATIVE_AUDIO_CONTEXT_COUNT];
_Static_assert(sizeof(native_audio_ram_adp_contexts)==40,"native_audio_ram_adp_contexts");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_blm_contexts")))
native_audio_address32 volatile native_audio_ram_blm_contexts[NATIVE_AUDIO_CONTEXT_COUNT];
_Static_assert(sizeof(native_audio_ram_blm_contexts)==40,"native_audio_ram_blm_contexts");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_mix_contexts")))
native_audio_address32 volatile native_audio_ram_mix_contexts[NATIVE_AUDIO_CONTEXT_COUNT];
_Static_assert(sizeof(native_audio_ram_mix_contexts)==40,"native_audio_ram_mix_contexts");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_mixer")))
native_audio_mixer_state volatile native_audio_ram_mixer;
_Static_assert(sizeof(native_audio_ram_mixer)==12,"native_audio_ram_mixer");
__attribute__((used,aligned(1),section(".bss.native_audio_ram_channels")))
unsigned char volatile native_audio_ram_channels;
_Static_assert(sizeof(native_audio_ram_channels)==1,"native_audio_ram_channels");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_nodes")))
native_mix_pool volatile native_audio_ram_nodes;
_Static_assert(sizeof(native_audio_ram_nodes)==384,"native_audio_ram_nodes");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_cache")))
native_audio_address32 volatile native_audio_ram_cache;
_Static_assert(sizeof(native_audio_ram_cache)==4,"native_audio_ram_cache");
__attribute__((used,aligned(4),section(".bss.native_audio_ram_lists")))
native_mix_heads volatile native_audio_ram_lists;
_Static_assert(sizeof(native_audio_ram_lists)==32,"native_audio_ram_lists");
