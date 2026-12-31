/* SPDX-License-Identifier: Apache-2.0
 * Speech overlay at 0x800..0x3194. These entries run in internal RAM.
 * The packet reader expects the caller's 14-byte padded scratch area.
 */
#include "native_speech_overlay.h"
#include "native_audio_speech.h"
#include "native_speech_kernel.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))

FN(native_audio_iram_InitSpeech)
int native_audio_iram_InitSpeech(void)
{
    SPEECH_STATE.lag=40;
    SPEECH_STATE.lag_state[0]=0;
    SPEECH_STATE.lag_state[1]=0;
    native_audio_iram_Fill16(0,SPEECH_VECTOR(previous_lags),9);
    native_audio_iram_ResetSpectral();
    native_audio_iram_ResetPitch();
    native_audio_iram_ResetGain();
    native_audio_iram_ResetPredictor();
    native_audio_iram_ResetMean();
    native_audio_iram_ResetLsp();
    native_audio_SpeechResetEnergy();
    native_audio_iram_ResetHistory();
    native_audio_SpeechResetDTX();
    native_audio_SpeechResetState(0);
    native_audio_iram_ResetSpeech();
    return 0;
}

FN(native_audio_iram_ResetSpeech)
int native_audio_iram_ResetSpeech(void)
{
    /* ResetState always returns zero. Reuse its result in the 18-byte slot. */
    int zero=native_audio_SpeechResetState(0);
    SPEECH_INT(last_mode)=zero;
    return zero;
}

FN(native_audio_iram_SynthesizeSpeech)
int native_audio_iram_SynthesizeSpeech(int mode,short *parameters,int type,short *samples)
{
    _Alignas(4) short scratch[62];
    native_audio_iram_ExpandParameters(type==5 ? 1 : mode,parameters,scratch);
    native_audio_SpeechDecodeCore(mode,scratch,type,samples,&scratch[18]);
    /* Double and discard the three low bits only for in-range samples.
     * Out-of-range values saturate to +32767 or -32767 by the input sign.
     * Using a single unsigned range check fits the fixed 116-byte slot. */
    unsigned remaining=160;
    do {
        int x=*samples;
        int sign=(unsigned short)x>>15;
        int pcm=(unsigned)(x+16383)>32766u ? 32767-65534*sign : (2*x)&~7;
        *samples++=(short)pcm;
    } while(--remaining);
    return 0;
}

FN(native_audio_iram_UnpackSpeech)
int native_audio_iram_UnpackSpeech(int kind,const unsigned char *packet,int *mode,short *parameters)
{
    int k=(short)kind;
    unsigned header=k==1 ? 2 : 1;
    const volatile unsigned char *src=packet;
    unsigned bits=(unsigned char)(*src++<<header);
    int count=((volatile const short *)SPEECH_TABLE_ADDR(bit_counts))[k];
    const short *volatile *permutation=(const short *volatile *)SPEECH_TABLE_ADDR(permutations);
    for(int i=0;i<count;i++) {
        parameters[permutation[k][i]]=(short)(bits>>7);
        if((i+1+header)&7) bits=(unsigned char)(bits<<1);
        else bits=*src++;
    }
    *mode=k==1 ? 0 : k;
    return k==1 ? 4+(int)(bits>>7) : 0;
}
