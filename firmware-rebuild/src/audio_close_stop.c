/* SPDX-License-Identifier: Apache-2.0
 * Original Stop 020888B6..0208892E and Close 0208815E..020882A4.
 * Active codec providers, their exact C vector types, and the audio worker's
 * lifetime remain open. No codec return, ROS wait, or hardware result is faked.
 */
#include "native_ros_flag_calls.h"
#include "native_audio_dispatch_ids.h"
#include "native_audio_stream_dispatch.h"
#include "native_audio_stream_slot.h"
#include "native_audio_close_stop.h"
#include "native_runtime.h"

#include "native_runtime_bytes.h"

#define AUDIO_FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define AUDIO_WORD(a) (*(volatile unsigned *)(unsigned)(a))
#define AUDIO_WRITE_VECTOR ((const volatile native_audio_codec_write_proc *)NATIVE_AUDIO_RAM_WRITERS_BASE)
#define AUDIO_CLOSE_VECTOR ((const volatile native_codec_close_proc *)NATIVE_AUDIO_RAM_CLOSERS_BASE)

AUDIO_FN(native_audio_Stop)
short native_audio_Stop(int handle)
{
    unsigned index=native_audio_public_index(handle);
    if (!native_audio_valid_index(index)) return 0;
    volatile native_audio_record64 *record=native_audio_stream_at(index);
    if(record->codec==STREAM_NONE)return 0;
    if(record->state==STREAM_RUNNING){
        record->state=STREAM_PAUSED;
        /* The factory selects the flag using the GLOBAL active record, not
         * the requested handle. Preserve its unsigned address arithmetic. */
        unsigned active=AUDIO_WORD(NATIVE_AUDIO_RAM_TASK_STATE_ACTIVE);
        (void)native_ros_set_flg(native_audio_worker_flag(active),1);
    }
    record->state=STREAM_STOPPED;
    return 1;
}

AUDIO_FN(native_audio_Close)
short native_audio_Close(int handle)
{
    /* Original frame storage stays alive through the final close callback.
     * The private write provider's asynchronous pointer lifetime is still open. */
    unsigned char pending[512] __attribute__((aligned(4)));
    unsigned flags;
    unsigned index=native_audio_public_index(handle);
    if (!native_audio_valid_index(index)) return 0;
    volatile native_audio_record64 *record=native_audio_stream_at(index);
    int codec=record->codec;
    if(codec==STREAM_NONE)return 0;
    if(record->state==STREAM_RUNNING){
        if(record->mode&STREAM_MEMORY){
            if(!AUDIO_WORD(NATIVE_AUDIO_RAM_TASK_STATE_EOF)){
                native_runtime_memset((unsigned)pending,0,512);
                /* The vector load precedes the context load in the original.
                 * A combined function-call expression would not guarantee it. */
                native_audio_codec_write_proc write=AUDIO_WRITE_VECTOR[codec];
                int decoder=(int)(unsigned)record->decoder;
                (void)write(decoder,pending,512);
                AUDIO_WORD(NATIVE_AUDIO_RAM_TASK_STATE_EOF)=1;
                (void)native_ros_set_flg(6,1);
            }
            (void)native_ros_clr_flg(6,~4u);
            (void)native_ros_twai_flg(&flags,6,4,2,-1);
            (void)native_ros_clr_flg(6,~4u);
        }else{
            record->state=STREAM_PAUSED;
            (void)native_ros_set_flg(7,1);
        }
    }
    if(record->owns_scratch)native_audio_ReleaseScratchBuffers();
    /* Cache the original codec across all waits, retire the record before
     * invoking its actual close provider, and reload count after that call. */
    record->codec=STREAM_NONE;
    native_codec_close_proc close=AUDIO_CLOSE_VECTOR[codec];
    int decoder=(int)(unsigned)record->decoder;
    short result=(short)close(decoder);
    unsigned remaining=AUDIO_WORD(NATIVE_AUDIO_RAM_TASK_STATE_COUNT)-1u;
    AUDIO_WORD(NATIVE_AUDIO_RAM_TASK_STATE_COUNT)=remaining;
    if(!remaining)native_audio_SetHardwareMode(0);
    return result;
}
