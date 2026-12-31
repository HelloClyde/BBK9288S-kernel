/* SPDX-License-Identifier: Apache-2.0
 * Original recorder 02089a24..02089dd2. This source keeps the legacy
 * close dispatch dependent on the ACTUAL inherited stack word. Neither
 * a stream codec nor a fixed ADP index can substitute for this input.
 *
 * The legacy worker supplies RAM contents at entry SP - 32. Give the
 * compiler the address, then read that physical word through volatile C.
 * The address constraint emits no instruction and carries no selector.
 * Recheck the emitted machine frame when changing compiler/options.
 * The check rejects a changed address, overlap, or spill into this slot.
 * A bad inherited value remains a factory defect. This is recovery,
 * not validation that an arbitrary historical slot is safe to call.
 */
#include "native_audio_levels.h"
#include "native_audio_dispatch_ids.h"
#include "native_audio_registers.h"
#include "native_boot_io.h"
#include "native_audio_ram.h"
#include "native_audio_worker.h"
unsigned native_settings_GetKeyTone(void);
unsigned native_settings_SetKeyTone(unsigned,unsigned);

static inline __attribute__((always_inline)) void wait_ready(void)
{
    for (unsigned left=8000000;left;--left)
        if (C33_PORTS.pins[1]&8u) break;
}

typedef struct {
    unsigned short samples[128];
    volatile unsigned events;
    /* Preserve byte offsets within the stack window. The compiler owns
     * the actual decoder, rate, tone and divisor as distinct C locals. */
    unsigned decoder_space;
    unsigned close_selector_slot;
    unsigned trailing_space[3];
} recording_frame;
_Static_assert(offsetof(recording_frame,events)==256 &&
               offsetof(recording_frame,close_selector_slot)==264 &&
               sizeof(recording_frame)==280,"audio stack window");

__attribute__((used,noinline,section(".c_native_audio_RunRecording")))
void native_audio_RunRecording(void)
{
    recording_frame work;
    unsigned keytone=native_settings_GetKeyTone();
    if (keytone) (void)native_settings_SetKeyTone(0,0);
    volatile native_audio_record64 *record=AUDIO_CURRENT;
    int decoder=(int)(unsigned)record->decoder;
    AUDIO_PREROLL=0;
    long start=record->position;
    AUDIO_OFFSET=(unsigned)start;
    AUDIO_ELAPSED=(unsigned)start;
    AUDIO_PREVIOUS=0;
    AUDIO_HAS_LYRICS=record->owns_scratch;
    unsigned rate=record->playback.requested_rate,blocks=0,feed=0;
    AUDIO_STALLED=0;
    AUDIO_TICKS=0;
    native_audio_SetInputRate(rate);
    native_audio_SetHardwareMode(AUDIO_CURRENT->mode);
    if (native_audio_EnableStream()) {
        AUDIO_CURRENT->state=STREAM_STOPPED;
    } else {
        AUDIO_CURRENT->state=STREAM_RUNNING;
        (void)native_audio_SendRegister(12,0x12);
        (void)native_audio_SendRegister(13,0x1000);
        (void)native_audio_SendRegister(0,0x3804);
        wait_ready();
        (void)native_audio_SendRegister(3,0x83e8);
        wait_ready();
        (void)native_ros_clr_flg(7,~5u);
        (void)native_audio_SendRegister(AUDIO_LEVEL_REGISTER,AUDIO_LEVEL_MUTED);
        for (unsigned left=8000000;left;--left)
            if (!(native_audio_ReadRegister(9)&0xff00)) break;
        unsigned divisor=native_runtime_map_divide(rate,1000);
        for (;;) {
            while ((unsigned short)native_audio_ReadRegister(9)>127) {
                for (unsigned i=0;i<128;++i)
                    work.samples[i]=(unsigned short)native_audio_ReadSample(8);
                if ((unsigned)native_audio_codec_BlockADP(decoder,work.samples,256)<=255) {
                    AUDIO_CURRENT->state=STREAM_STOPPED;
                    break;
                }
                ++blocks;
                native_resource_ResetAutoPowerCountdown();
                if (++feed==65) {
                    feed=0;
                    BBK_BOARD_AT.periodic.pending=BBK_PERIODIC_AUDIO_EVENT;
                }
            }
            if (AUDIO_CURRENT->state!=STREAM_STOPPED && (unsigned short)native_audio_ReadRegister(3)!=0x83e8)
                AUDIO_CURRENT->state=STREAM_READY;
            if (AUDIO_CURRENT->state!=STREAM_RUNNING) break;
            AUDIO_WAITING=1;
            (void)native_ros_twai_flg(&work.events,7,5,3,-1);
            AUDIO_WAITING=0;
            AUDIO_TICKS=0;
            unsigned elapsed=native_runtime_signed_divide(blocks*505u,divisor);
            elapsed+=AUDIO_OFFSET;
            AUDIO_ELAPSED=elapsed;
            if (elapsed!=AUDIO_PREVIOUS && (long)elapsed>0) {
                AUDIO_PREVIOUS=elapsed;
                record=AUDIO_CURRENT;
                long end=record->playback.end_ms;
                if (end>0 && (long)elapsed>=end) {
                    record->state=STREAM_STOPPED;
                    break;
                }
            }
        }
        (void)native_audio_SendRegister(0,0x804);
    }
    native_audio_DisableStream();
    unsigned index=AUDIO_ACTIVE;
    record=AUDIO_RECORD(index);
    if (record->state!=STREAM_STOPPED) {
        record=AUDIO_CURRENT;
        record->position=(long)AUDIO_ELAPSED;
    } else {
        native_audio_finish_proc callback=record->finished;
        if ((unsigned)callback>0x02000000u) {
            AUDIO_ACTIVE=~0u;
            (void)callback((int)(index+1),0);
        } else {
            if (AUDIO_CURRENT->owns_scratch) native_audio_ReleaseScratchBuffers();
            /* Original SP at 02089d56 is entry_SP - 4*4 - 0x47*4.
             * SP+0x10c therefore selects entry_SP-32. Check this as a
             * machine-level property, not an assumption about sizeof. */
            /* RAM here is supplied by the machine, not by a C assignment
             * to work. Cross an opaque address boundary before the load.
             * The memory clobber preserves ordering after scratch cleanup. */
            const volatile unsigned *slot=&work.close_selector_slot;
            __asm__ volatile("" : "+r"(slot) : : "memory");
            unsigned input=*slot;
            /* Preserve the 32-bit shift/add before typed dispatch. */
            unsigned at=NATIVE_AUDIO_RAM_CLOSERS_BASE+(input<<2);
            native_codec_close_proc close=*(native_codec_close_proc volatile *)at;
            (void)close(decoder);
            AUDIO_CURRENT->codec=STREAM_NONE;
            if (!--AUDIO_COUNT) native_audio_SetHardwareMode(0);
        }
    }
    if (keytone) (void)native_settings_SetKeyTone(1,0);
    AUDIO_ACTIVE=~0u;
}
