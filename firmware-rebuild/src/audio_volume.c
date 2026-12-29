/* SPDX-License-Identifier: Apache-2.0
 * Ordinary volume conversion and the original 16-slot codec register queue.
 * A full queue rejects even an update to an existing register. Duplicate
 * updates otherwise retain their first live position and the write index.
 */
#include "native_audio_levels.h"
#include "native_audio_ring.h"
#include "native_audio_volume.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define WORD(a) (*(volatile unsigned *)(unsigned)(a))
typedef native_audio_register_entry register_record;
static volatile register_record *record(unsigned index)
{return (volatile register_record *)(AUDIO_QUEUE_SLOT(index));}
/* Keep the original signed remainder, including its raw-word overflow rule.
 * Normal ring producers store only indices 0..15. */
static unsigned advance(unsigned index)
{
    unsigned next=index+1u,rounded=next;
    if((int)next<0)rounded=index+AUDIO_QUEUE_COUNT;
    return next-(rounded&~(AUDIO_QUEUE_COUNT-1u));
}
FN(native_audio_QueueRegister)
unsigned native_audio_QueueRegister(unsigned reg,unsigned value)
{
    unsigned tail=WORD(NATIVE_AUDIO_RAM_REGISTERS_TAIL),next=advance(tail);
    if(WORD(NATIVE_AUDIO_RAM_REGISTERS_HEAD)==next)return 0;
    unsigned cursor=WORD(NATIVE_AUDIO_RAM_REGISTERS_HEAD),end=WORD(NATIVE_AUDIO_RAM_REGISTERS_TAIL);
    while(cursor!=end){
        if(record(cursor)->reg==reg){record(cursor)->value=value;return 1;}
        cursor=advance(cursor);
    }
    tail=WORD(NATIVE_AUDIO_RAM_REGISTERS_TAIL);
    record(tail)->reg=reg;record(tail)->value=value;
    WORD(NATIVE_AUDIO_RAM_REGISTERS_TAIL)=advance(tail);return 1;
}
#include "native_runtime_integer.h"
FN(native_audio_DriverSetVolume)
void native_audio_DriverSetVolume(int volume)
{
    if(volume>100)volume=100;
    if(volume<0)volume=0;
    WORD(NATIVE_AUDIO_RAM_DRIVER_VOLUME)=(unsigned)volume;
    unsigned index=native_runtime_signed_divide((unsigned)volume*AUDIO_LEVEL_STEPS,AUDIO_LEVEL_SET_DIVISOR);
    unsigned value=native_audio_level_word(BBK_ROM_AUDIO_MIXER_VOLUME,index);
    (void)native_audio_QueueRegister(AUDIO_LEVEL_REGISTER,value);
}
