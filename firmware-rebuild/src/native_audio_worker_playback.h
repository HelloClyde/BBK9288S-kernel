/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_WORKER_PLAYBACK_H
#define NATIVE_AUDIO_WORKER_PLAYBACK_H
#include "native_audio_stream_dispatch.h"
#include "native_audio_worker_io.h"
#include "native_audio_codec_files.h"
#include "native_audio_play.h"
#include "native_audio_open.h"

#include "native_resource_timers.h"
short native_audio_PlaybackTick(void);
void native_audio_RunPlayback(void);

/* Worker state is shared with the interrupt/control interfaces. The last
 * callback may change the active index, including leaving it at -1.
 * Address arithmetic is word-sized, as in the original worker. */
#define AUDIO_WORD(a) (*(volatile unsigned *)(a))
#define AUDIO_BYTE(a) (*(volatile unsigned char *)(a))
#define AUDIO_HALF(a) (*(volatile unsigned short *)(a))
#define AUDIO_ACTIVE          AUDIO_WORD(NATIVE_AUDIO_RAM_TASK_STATE_ACTIVE)
#define AUDIO_ELAPSED         AUDIO_WORD(NATIVE_AUDIO_RAM_TASK_STATE_ELAPSED)
#define AUDIO_PREVIOUS        AUDIO_WORD(NATIVE_AUDIO_RAM_TASK_STATE_PREVIOUS)
#define AUDIO_OFFSET          AUDIO_WORD(NATIVE_AUDIO_RAM_TASK_STATE_OFFSET)
#define AUDIO_PREROLL         AUDIO_WORD(NATIVE_AUDIO_RAM_TASK_STATE_PREROLL)
#define AUDIO_HAS_LYRICS      AUDIO_WORD(NATIVE_AUDIO_RAM_TASK_STATE_HAS_LYRICS)
#define AUDIO_TICKS           AUDIO_WORD(NATIVE_AUDIO_RAM_TASK_STATE_TICKS)
#define AUDIO_WAITING         AUDIO_WORD(NATIVE_AUDIO_RAM_TASK_STATE_WAITING)
#define AUDIO_EOF             AUDIO_WORD(NATIVE_AUDIO_RAM_TASK_STATE_EOF)
#define AUDIO_COUNT           AUDIO_WORD(NATIVE_AUDIO_RAM_TASK_STATE_COUNT)
#define AUDIO_STALLED         AUDIO_WORD(NATIVE_AUDIO_RAM_TASK_STATE_STALLED)
#define AUDIO_HEADPHONE       AUDIO_WORD(NATIVE_AUDIO_RAM_TASK_STATE_HEADPHONE)
#define AUDIO_BYTES_READ      AUDIO_WORD(NATIVE_AUDIO_RAM_PROGRESS_BYTES_READ)
#define AUDIO_RECORD(i) ((volatile native_audio_record64 *)(AUDIO_STREAM_ADDR(i)))
#define AUDIO_CURRENT AUDIO_RECORD(AUDIO_ACTIVE)

#define AUDIO_FACTORY ((native_audio_factory_proc volatile *)NATIVE_AUDIO_RAM_FACTORIES_BASE)
#define AUDIO_CLOSE ((native_codec_close_proc volatile *)NATIVE_AUDIO_RAM_CLOSERS_BASE)
#define AUDIO_SEEK ((native_audio_codec_seek_proc volatile *)NATIVE_AUDIO_RAM_SEEKERS_BASE)
#define AUDIO_READ ((native_audio_codec_read_proc volatile *)NATIVE_AUDIO_RAM_READERS_BASE)
#define AUDIO_BLOCK ((native_audio_codec_write_proc volatile *)NATIVE_AUDIO_RAM_BLOCKS_BASE)
#define AUDIO_OPERATION5 ((native_audio_codec_operation5_proc volatile *)NATIVE_AUDIO_RAM_OPERATION5_BASE)
#define AUDIO_WRITE ((native_audio_codec_write_proc volatile *)NATIVE_AUDIO_RAM_WRITERS_BASE)
#define AUDIO_STATUS ((native_codec_status_proc volatile *)NATIVE_AUDIO_RAM_STATUSES_BASE)
_Static_assert(offsetof(native_audio_media_info,dwFrameDuration)==28 &&
               offsetof(native_audio_record64,end_byte_offset)==60,"worker media offsets");
#endif
