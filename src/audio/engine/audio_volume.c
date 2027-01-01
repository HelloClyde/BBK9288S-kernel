/* SPDX-License-Identifier: Apache-2.0
 * Ordinary volume conversion and the original 16-slot codec register queue.
 * A full queue rejects even an update to an existing register. Duplicate
 * updates otherwise retain their first live position and the write index.
 */
#include "native_audio_levels.h"
#include "native_audio_ring.h"
#include "native_audio_volume.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
FN(native_audio_QueueRegister)
unsigned native_audio_QueueRegister(unsigned reg,unsigned value)
{
    unsigned tail=AUDIO_REGISTER_FIFO.tail,next=native_audio_queue_next(tail);
    if(AUDIO_REGISTER_FIFO.head==next)return 0;
    unsigned cursor=AUDIO_REGISTER_FIFO.head,end=AUDIO_REGISTER_FIFO.tail;
    while(cursor!=end){
        if(native_audio_queue_slot(cursor)->reg==reg) {
            native_audio_queue_slot(cursor)->value=value;
            return 1;
        }
        cursor=native_audio_queue_next(cursor);
    }
    tail=AUDIO_REGISTER_FIFO.tail;
    native_audio_queue_slot(tail)->reg=reg;
    native_audio_queue_slot(tail)->value=value;
    AUDIO_REGISTER_FIFO.tail=native_audio_queue_next(tail);
    return 1;
}
#include "native_runtime_integer.h"
FN(native_audio_DriverSetVolume)
void native_audio_DriverSetVolume(int volume)
{
    if(volume>100)volume=100;
    if(volume<0)volume=0;
    AUDIO_DRIVER_STATE.volume=(unsigned)volume;
    unsigned index=native_runtime_signed_divide((unsigned)volume*AUDIO_LEVEL_STEPS,AUDIO_LEVEL_SET_DIVISOR);
    unsigned value=native_audio_level_word(BBK_ROM_AUDIO_MIXER_VOLUME,index);
    (void)native_audio_QueueRegister(AUDIO_LEVEL_REGISTER,value);
}
