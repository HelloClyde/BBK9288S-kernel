/* SPDX-License-Identifier: Apache-2.0
 * 02088f9c..02089a24. Interrupt-driven decoder refill, clock and end
 * conditions. All waits are the original synchronous waits on the live
 * register interface. The firmware uses a signed clock and unsigned
 * block sizes. MMIO and shared worker words must be read afresh.
 */
#include "native_audio_levels.h"
#include "native_audio_dispatch_ids.h"
#include "native_audio_registers.h"
#include "native_boot_io.h"
#include "native_audio_worker_playback.h"
#define AUDIO_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define INLINE static inline __attribute__((always_inline))

INLINE void remember_lyric(const native_audio_lyric_tag *tag)
{
    volatile native_audio_record64 *record=AUDIO_CURRENT;
    record->pending.tag=tag;
    if (tag) record->pending.due_ms=tag->Time;
    else AUDIO_CURRENT->pending.due_ms=AUDIO_NO_PENDING_TEXT;
}

INLINE void deliver_lyric(unsigned ending)
{
    volatile native_audio_record64 *record=AUDIO_CURRENT;
    long now=(long)AUDIO_ELAPSED;
    if (now<record->pending.due_ms) return;
    const native_audio_lyric_tag *tag=record->pending.tag;
    if (tag->CurText && !ending) {
        native_audio_lyric_proc callback=record->lyric_changed;
        if ((unsigned)callback>0x02000000u) (void)callback(tag);
    }
    remember_lyric(native_audio_NextLyric());
}

INLINE void end_preroll(void)
{
    native_audio_DriverSetVolume(native_audio_DriverGetVolume());
    AUDIO_PREROLL=0;
}

AUDIO_FN(native_audio_PlaybackTick)
short native_audio_PlaybackTick(void)
{
    if (!AUDIO_TICKS) return 1;
    AUDIO_TICKS=0;
    if (++AUDIO_WORD(BBK_IO_STORAGE_PLAYBACK_COUNTER)==4) {
        AUDIO_WORD(BBK_IO_STORAGE_PLAYBACK_COUNTER)=0;
        BBK_BOARD_AT.periodic.pending=BBK_PERIODIC_AUDIO_EVENT;
    }
    native_resource_ResetAutoPowerCountdown();
    unsigned headphone=!(BBK_RAIL_OUTPUT[6]&1u);
    if (AUDIO_HEADPHONE!=headphone) {
        AUDIO_HEADPHONE=headphone;
        if (headphone) BBK_IO_LATCHES[2]|=0x10u;
        else BBK_IO_LATCHES[2]&=0xefu;
    }
    if ((unsigned short)native_audio_ReadRegister(3)!=0x83e8u) return 1003;
    unsigned elapsed=(unsigned short)native_audio_ReadRegister(4)*1000u;
    elapsed+=AUDIO_OFFSET;
    AUDIO_ELAPSED=elapsed;
    ++AUDIO_STALLED;
    if (elapsed!=AUDIO_PREVIOUS) AUDIO_STALLED=0;
    if ((int)AUDIO_STALLED>8) {
        AUDIO_STALLED=0;
        if (AUDIO_CURRENT->codec!=STREAM_PCM) return 0;
    }
    elapsed=AUDIO_ELAPSED;
    if (elapsed!=AUDIO_PREVIOUS && (long)elapsed>0) {
        AUDIO_PREVIOUS=elapsed;
        if (!AUDIO_PREROLL) {
            unsigned ending=0;
            volatile native_audio_record64 *record=AUDIO_CURRENT;
            if (record->playback.end_ms>0) {
                int codec=record->codec;
                if ((codec!=STREAM_MP3 && codec!=STREAM_BLM) || (AUDIO_CURRENT->mode&STREAM_MEMORY)) {
                    record=AUDIO_CURRENT;
                    long now=(long)AUDIO_ELAPSED;
                    if (now>=record->playback.end_ms) ending=1;
                }
            }
            if (AUDIO_HAS_LYRICS) deliver_lyric(ending);
            if (ending) return 0;
        }
    }
    volatile native_audio_record64 *record=AUDIO_CURRENT;
    if (record->codec==STREAM_ASF) {
        long end=record->playback.end_ms;
        if (end>0 && (long)AUDIO_ELAPSED>=end) return 0;
    }
    if (AUDIO_PREROLL) {
        record=AUDIO_CURRENT;
        long now=(long)AUDIO_ELAPSED;
        if (now>record->position) end_preroll();
    }
    return 1;
}

INLINE void send_byte(unsigned value)
{
    BBK_AUDIO_LINK.transmit=(unsigned short)value;
    while (!(BBK_AUDIO_LINK.status&16u)) {}
}

/* One word-aligned refill area lives in the playback frame. Take a
 * pointer to the entire array so the inline helper and its caller agree
 * on size. The limit test below uses a signed long after unsigned
 * subtraction, preserving the original second volatile read. */
typedef unsigned PlaybackBuffer[512];
enum {
    REFILL_BYTES = sizeof(PlaybackBuffer),
    BURST_BYTES = 32,
    PADDING_BYTES = 4
};
_Static_assert(REFILL_BYTES == 2048 && _Alignof(PlaybackBuffer) == 4,
               "C33 playback buffer");
_Static_assert(REFILL_BYTES % BURST_BYTES == 0, "whole playback bursts");

INLINE void send_padding(void)
{
    for (unsigned i=0;i<PADDING_BYTES;i++) send_byte(0);
}

INLINE void wait_events(volatile unsigned *events,unsigned bits)
{
    AUDIO_WAITING=1;
    (void)native_ros_twai_flg(events,7,bits,2,-1);
    (void)native_ros_clr_flg(7,~bits);
    AUDIO_WAITING=0;
}

INLINE void refill(int decoder,int codec,PlaybackBuffer *storage,volatile unsigned *events)
{
    /* Materialize the buffer address before the refill test. The C33
     * backend can otherwise insert a frame-address ADD between the
     * EOF comparison and its branch. ADD replaces the condition flags,
     * so even a nonempty first read can be discarded. Keep the cursor
     * nonvolatile on the per-byte path. */
    unsigned char *volatile buffer=(unsigned char *)storage;
    unsigned left=0;
    unsigned char *cursor=buffer;
    for (;;) {
        if (C33_PORTS.pins[1]&8u) {
            if (!left) {
                long request=REFILL_BYTES;
                volatile native_audio_record64 *record=AUDIO_CURRENT;
                if (record->playback.end_ms>0) {
                    int type=record->codec;
                    if (type==STREAM_MP3 || type==STREAM_BLM) {
                        record=AUDIO_CURRENT;
                        if (!(record->mode&STREAM_MEMORY)) {
                            long position=(long)AUDIO_BYTES_READ;
                            if (position>=(long)record->end_byte_offset) {
                                AUDIO_EOF=1;
                                return;
                            }
                            unsigned limit=AUDIO_CURRENT->end_byte_offset;
                            if ((long)(limit-AUDIO_BYTES_READ)<=REFILL_BYTES-1) {
                                limit=AUDIO_CURRENT->end_byte_offset;
                                request=(long)(limit-AUDIO_BYTES_READ);
                            }
                        }
                    }
                }
                left=(unsigned)AUDIO_READ[codec](decoder,buffer,request);
                if (AUDIO_CURRENT->state!=STREAM_RUNNING) return;
                if (!left) AUDIO_EOF=1;
                if (AUDIO_EOF) {
                    send_padding();
                    return;
                }
                cursor=buffer;
            }
            if (left<BURST_BYTES) {
                for (unsigned i=0;i<left;++i) send_byte(*cursor++);
                send_padding();
                left=0;
            } else {
                for (unsigned i=0;i<BURST_BYTES;++i) send_byte(*cursor++);
                left-=BURST_BYTES;
            }
        } else {
            wait_events(events,7);
            BBK_IO_LATCHES[0]|=1;
            if ((int)AUDIO_TICKS>8) {
                AUDIO_TICKS=0;
                volatile native_audio_record64 *record=AUDIO_CURRENT;
                if ((unsigned)record->codec-STREAM_MID>(STREAM_PCM-STREAM_MID)) record->state=STREAM_STOPPED;
            }
            if (AUDIO_CURRENT->state!=STREAM_RUNNING) return;
            if (!AUDIO_PREROLL) native_audio_DrainRegisterQueue();
            short result=native_audio_PlaybackTick();
            if (!result || result==1003) {
                AUDIO_CURRENT->state=result?STREAM_READY:STREAM_STOPPED;
                return;
            }
            BBK_IO_LATCHES[0]&=0xfeu;
        }
    }
}

INLINE void drain(unsigned memory,volatile unsigned *events)
{
    if (AUDIO_CURRENT->codec!=STREAM_PCM) C33_INTERRUPT.enable[0]&=0xf7u;
    if (!AUDIO_EOF) return;
    if (memory) {
        wait_events(events,4);
        wait_events(events,4);
        AUDIO_CURRENT->state=STREAM_PAUSED;
        return;
    }
    AUDIO_EOF=0;
    while ((unsigned short)native_audio_ReadRegister(9)) {
        wait_events(events,7);
        if (AUDIO_CURRENT->state!=STREAM_RUNNING) return;
        if (!AUDIO_PREROLL) native_audio_DrainRegisterQueue();
        short result=native_audio_PlaybackTick();
        if (!result) break;
        if (result==1003) {
            AUDIO_CURRENT->state=STREAM_READY;
            return;
        }
    }
    AUDIO_CURRENT->state=STREAM_STOPPED;
}

INLINE void playback_exit(int decoder,int codec)
{
    unsigned index=AUDIO_ACTIVE;
    volatile native_audio_record64 *record=AUDIO_RECORD(index);
    if (record->state!=STREAM_STOPPED) {
        record=AUDIO_CURRENT;
        record->position=(long)AUDIO_ELAPSED;
    } else if (record->playback.loops_remaining) {
        record=AUDIO_CURRENT;
        unsigned loops=record->playback.loops_remaining;
        if (loops!=AUDIO_REPEAT_FOREVER) record->playback.loops_remaining=loops-1;
        record=AUDIO_CURRENT;
        record->position=record->playback.start_ms;
        record->state=STREAM_READY;
    } else {
        native_audio_finish_proc callback=record->finished;
        if ((unsigned)callback>0x02000000u) {
            AUDIO_ACTIVE=~0u;
            (void)callback((int)(index+1),0);
        } else {
            if (AUDIO_CURRENT->owns_scratch) native_audio_ReleaseScratchBuffers();
            (void)AUDIO_CLOSE[codec](decoder);
            AUDIO_CURRENT->codec=STREAM_NONE;
            if (!--AUDIO_COUNT) native_audio_SetHardwareMode(0);
        }
    }
    /* Original 020899a6 reloads the index after the callback. */
    if (AUDIO_CURRENT->codec==STREAM_PCM)
        native_audio_DriverSetVolume((int)native_audio_SecondaryVolume());
    if ((AUDIO_CURRENT->mode&STREAM_MEMORY) && AUDIO_EOF) (void)native_ros_set_flg(6,4);
    if (AUDIO_PREROLL) end_preroll();
    AUDIO_ACTIVE=~0u;
}

AUDIO_FN(native_audio_RunPlayback)
void native_audio_RunPlayback(void)
{
    PlaybackBuffer buffer;
    native_audio_media_info info,asf;
    volatile unsigned events;
    AUDIO_PREROLL=0;
    AUDIO_EOF=0;
    AUDIO_PREVIOUS=0;
    volatile native_audio_record64 *record=AUDIO_CURRENT;
    long position=record->position;
    AUDIO_OFFSET=(unsigned)position;
    AUDIO_ELAPSED=(unsigned)position;
    int decoder=(int)(unsigned)record->decoder;
    int codec=record->codec;
    AUDIO_HAS_LYRICS=record->owns_scratch;
    unsigned memory=record->mode&STREAM_MEMORY;
    AUDIO_STALLED=0;
    AUDIO_TICKS=0;
    (void)AUDIO_SEEK[codec](decoder,position);
    native_audio_SetHardwareMode(AUDIO_CURRENT->mode);
    if (memory) (void)AUDIO_STATUS[codec](decoder,&info);
    if (AUDIO_HAS_LYRICS) {
        remember_lyric(native_audio_GetLyricCursor(AUDIO_CURRENT->position));
        deliver_lyric(0);
    }
    if (native_audio_EnableStream()) {
        AUDIO_CURRENT->state=STREAM_STOPPED;
    } else {
        AUDIO_CURRENT->state=STREAM_RUNNING;
        if (codec==STREAM_ASF) {
            (void)AUDIO_STATUS[1](decoder,&asf);
            if ((unsigned)AUDIO_CURRENT->position>=asf.dwFrameDuration) {
                AUDIO_OFFSET-=asf.dwFrameDuration*2u;
                AUDIO_PREROLL=1;
                (void)native_audio_SendRegister(AUDIO_LEVEL_REGISTER,AUDIO_LEVEL_MUTED);
            }
        }
        (void)native_ros_clr_flg(7,~7u);
        BBK_IO_LATCHES[0]&=0xfeu;
        refill(decoder,codec,&buffer,&events);
        drain(memory,&events);
        BBK_IO_LATCHES[0]|=1;
        (void)native_audio_SendRegister(0,0x804);
    }
    native_audio_DisableStream();
    playback_exit(decoder,codec);
}
