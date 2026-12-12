/* SPDX-License-Identifier: Apache-2.0
 * Ordinary volume conversion and the original 16-slot codec register queue.
 * A full queue rejects even an update to an existing register. Duplicate
 * updates otherwise retain their first live position and the write index.
 */
#include "native_audio_volume.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define WORD(a) (*(volatile unsigned *)(unsigned)(a))
typedef struct { unsigned reg,value; } register_record;
static volatile register_record *record(unsigned index)
{return (volatile register_record *)(0x2319a58u+index*8u);}
/* Keep the original signed remainder, including its raw-word overflow rule.
 * Normal ring producers store only indices 0..15. */
static unsigned advance(unsigned index)
{
    unsigned next=index+1u,rounded=next;
    if((int)next<0)rounded=index+16u;
    return next-(rounded&~15u);
}
FN(native_audio_QueueRegister)
unsigned native_audio_QueueRegister(unsigned reg,unsigned value)
{
    unsigned tail=WORD(0x2319a54u),next=advance(tail);
    if(WORD(0x2319a50u)==next)return 0;
    unsigned cursor=WORD(0x2319a50u),end=WORD(0x2319a54u);
    while(cursor!=end){
        if(record(cursor)->reg==reg){record(cursor)->value=value;return 1;}
        cursor=advance(cursor);
    }
    tail=WORD(0x2319a54u);
    record(tail)->reg=reg;record(tail)->value=value;
    WORD(0x2319a54u)=advance(tail);return 1;
}
unsigned native_runtime_signed_divide(unsigned,unsigned);
FN(native_audio_DriverSetVolume)
void native_audio_DriverSetVolume(int volume)
{
    if(volume>100)volume=100;
    if(volume<0)volume=0;
    WORD(0x2319a34u)=(unsigned)volume;
    unsigned index=native_runtime_signed_divide((unsigned)volume<<6,101);
    unsigned value=*(const volatile unsigned short *)(0x224ebe8u+index*2u);
    (void)native_audio_QueueRegister(11,value);
}
