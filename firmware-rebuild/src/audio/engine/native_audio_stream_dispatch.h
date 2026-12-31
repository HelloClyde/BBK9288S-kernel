/* SPDX-License-Identifier: Apache-2.0
 * Open, Play and Record prepare a local slot before waking the worker.
 * The active slot can be a different one. Preserve the original unsigned
 * address arithmetic, including the idle sentinel used by Stop. */
#ifndef NATIVE_AUDIO_STREAM_DISPATCH_H
#define NATIVE_AUDIO_STREAM_DISPATCH_H
#include "native_ros_flag_calls.h"
#include "native_audio_dispatch_ids.h"
#include "native_audio_control.h"
#include "native_audio_ram.h"
#define AUDIO_STREAM_ADDR(index) (NATIVE_AUDIO_RAM_STREAMS_BASE+(unsigned)(index)*sizeof(native_audio_record64))
#define AUDIO_STREAM_MEMBER(index,field) (*(volatile unsigned *)(AUDIO_STREAM_ADDR(index)+offsetof(native_audio_record64,field)))
static inline __attribute__((always_inline)) int native_audio_worker_flag(unsigned active)
{
    unsigned mode=AUDIO_STREAM_MEMBER(active,mode);
    return ((mode&STREAM_MEMORY) && *(volatile unsigned *)NATIVE_AUDIO_RAM_TASK_STATE_WAITERS) ? 6 : 7;
}
static inline __attribute__((always_inline)) void native_audio_wake_worker(void)
{
    unsigned active=*(volatile unsigned *)NATIVE_AUDIO_RAM_TASK_STATE_ACTIVE;
    if(active==0xffffffffu){
        (void)native_ros_set_flg(7,0x80u);
    }else{
        AUDIO_STREAM_MEMBER(active,state)=STREAM_READY;
        (void)native_ros_set_flg(native_audio_worker_flag(active),1);
    }
}
#endif
