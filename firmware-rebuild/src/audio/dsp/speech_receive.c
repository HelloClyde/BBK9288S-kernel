/* SPDX-License-Identifier: Apache-2.0
 * Receive-side speech frame state, energy median and comfort noise.
 * These are called after native_audio_InstallSpeechDecoder. */
#include "native_speech_overlay.h"
#include "native_speech_kernel.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define OVERFLOW SPEECH_WORD(overflow)

/* Original Word16 arithmetic leaves the overflow latch set until
 * explicitly reset. The arguments here are at most 17 bits. */
static __attribute__((always_inline)) inline int bounded16(int value)
{
    if(value>32767){OVERFLOW=1;return 32767;}
    if(value< -32768){OVERFLOW=1;return -32768;}
    return value;
}

FN(native_audio_SpeechReceiveDTX)
int native_audio_SpeechReceiveDTX(int frame)
{
    int type=(short)frame;
    int state=0;
    if(!bounded16(type-4) || !bounded16(type-5) ||
        ((!bounded16(SPEECH_RECEIVE_LOW-1) || !bounded16(SPEECH_RECEIVE_LOW-2)) &&
         !bounded16(type-7))){
        state=1;
        if(!bounded16(SPEECH_RECEIVE_LOW-2) &&
           (!bounded16(type-4) || !bounded16(type-7)))state=2;
        SPEECH_STATE.elapsed=bounded16(SPEECH_STATE.elapsed+1);
        if(bounded16(type-5) && bounded16(SPEECH_STATE.elapsed-50)>0)state=2;
    }else SPEECH_STATE.elapsed=0;

    if(!SPEECH_STATE.dtx_initialized && !bounded16(type-5))SPEECH_STATE.analysis_count=0;
    SPEECH_STATE.analysis_count=bounded16(SPEECH_STATE.analysis_count+1);
    SPEECH_STATE.sid_update=0;
    int silence=!bounded16(type-4) || !bounded16(type-5) || !bounded16(type-7);
    if(silence && type==7)silence=state!=0;
    if(!silence)SPEECH_STATE.hangover=7;
    else if(bounded16(SPEECH_STATE.analysis_count-30)>0){
        SPEECH_STATE.sid_update=1;
        SPEECH_STATE.analysis_count=0;
        SPEECH_STATE.hangover=0;
    }else if(!SPEECH_STATE.hangover)SPEECH_STATE.analysis_count=0;
    else SPEECH_STATE.hangover=bounded16(SPEECH_STATE.hangover-1);

    if(state){
        SPEECH_STATE.sid=0;
        SPEECH_STATE.sid_data=0;
        if(!bounded16(type-4))SPEECH_STATE.sid=1;
        else if(!bounded16(type-5)){
            SPEECH_STATE.sid=1;
            SPEECH_STATE.sid_data=1;
        }
    }
    return state;
}

/* Stock callers pass five or nine samples. The descending selection
 * deliberately keeps the last tied index and the original -32767 floor. */
FN(native_audio_SpeechMedian)
int native_audio_SpeechMedian(const short *samples,int length)
{
    short indices[10],remaining[10];
    int n=(short)length;
    int selected=0;
    native_audio_iram_Copy16(samples,remaining,n);
    for(int i=0;i<n;i++){
        int peak=-32767;
        for(int j=0;j<n;j++){
            if(bounded16(remaining[j]-peak)>=0){
                peak=remaining[j];
                selected=j;
            }
        }
        remaining[selected]=-32768;
        indices[i]=selected;
    }
    return samples[indices[n>>1]];
}

/* One to three bits per request in the stock comfort noise generator. */
FN(native_audio_SpeechNoiseBits)
int native_audio_SpeechNoiseBits(int *seed,int length)
{
    int acc=0;
    for(int i=0;i<(short)length;i++){
        int value=*seed;
        unsigned feedback=((unsigned)value^((unsigned)value>>28))&1u;
        acc=bounded16(2*acc)|(value&1);
        *seed=(value>>1)|(int)(feedback<<30);
    }
    return acc;
}

FN(native_audio_SpeechNoiseCode)
void native_audio_SpeechNoiseCode(int *seed,short *code)
{
    native_audio_iram_Fill16(0,code,40);
    for(int i=0;i<10;i++){
        int pos=10*native_audio_SpeechNoiseBits(seed,2)+i;
        code[pos]=native_audio_SpeechNoiseBits(seed,1)?4096:-4096;
    }
}
