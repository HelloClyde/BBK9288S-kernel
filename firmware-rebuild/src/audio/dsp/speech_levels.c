/* SPDX-License-Identifier: Apache-2.0
 * Fixed-point speech decoder. The C33 MAC keeps the low 32 bits of the
 * double-width dot product. Only the later normalizing shifts saturate.
 * Work buffers and interpolation tables belong to the installed overlay. */
#include "native_speech_overlay.h"
#include "native_speech_kernel.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define INLINE static __attribute__((always_inline)) inline
#define OVERFLOW SPEECH_WORD(overflow)

INLINE int bounded16(int value)
{
    if(value>32767){OVERFLOW=1;return 32767;}
    if(value< -32768){OVERFLOW=1;return -32768;}
    return value;
}

INLINE int energy(const short *src,int count)
{
    unsigned sum=0;
    for(int i=0;i<count;i++){
        int x=src[i];
        sum+=(unsigned)(x*x);
    }
    return (int)(sum<<1);
}

/* Signed fixed-point shifts. Right shifts on C33 retain the sign. */
INLINE int shift32(int value,int bits)
{
    if(bits<0)return value>>(-bits>31?31:-bits);
    for(int i=0;i<bits;i++){
        if(value>0x3fffffff){OVERFLOW=1;return 0x7fffffff;}
        if(value< -0x40000000){OVERFLOW=1;return (-0x7fffffff-1);}
        value+=value;
    }
    return value;
}

/* The stock SCAN1 sequence starts from value << 1 and returns 32 for zero. */
INLINE int norm32(int value)
{
    unsigned word=(unsigned)value<<1;
    int count=0;
    while(word && word<0x80000000u){
        count++;
        word<<=1;
    }
    return word?count:32;
}

INLINE int roundedHigh(int value)
{
    if(value>0x7fff7fff){OVERFLOW=1;return 32767;}
    return (value+32768)>>16;
}

INLINE int q15Ratio(int numerator,int denominator)
{
    if(numerator<=0 || denominator<=0 || numerator>denominator)return 0;
    if(numerator==denominator)return 32767;
    int ratio=0;
    for(int i=0;i<15;i++){
        numerator*=2;
        ratio*=2;
        if(numerator>=denominator){
            numerator-=denominator;
            ratio++;
        }
    }
    return ratio;
}

/* The logarithm and inverse-root routines both interpolate in Q15.
 * Tables are 33 and 49 entries, respectively, in the stock overlay. */
INLINE int interpolate(const short *table,int index,int fraction)
{
    int left=table[index];
    int delta=bounded16(left-table[index+1]);
    return left*65536-2*delta*fraction;
}

INLINE int inverseRoot(int x)
{
    if(x<=0)return 0x3fffffff;
    int bits=norm32(x);
    int normalized=shift32(x,bits);
    int exponent=30-bits;
    if(!(exponent&1))normalized>>=1;
    int index=(normalized>>25)-16;
    int fraction=(normalized>>10)&32767;
    int root=interpolate(SPEECH_TABLE(inverse_sqrt),index,fraction);
    return root>>((exponent>>1)+1);
}

FN(native_audio_SpeechBackground)
int native_audio_SpeechBackground(const short *gain,const short *speech,short *hang)
{
    short *history=SPEECH_VECTOR(energy_history);
    int current=shift32(energy(speech,160),2)>>16;
    int minimum=32767;
    for(int i=0;i<60;i++)
        if(bounded16(history[i]-minimum)<0)minimum=history[i];
    int floor=bounded16(minimum*16);
    int peak=history[0];
    for(int i=1;i<56;i++)
        if(bounded16(peak-history[i])<0)peak=history[i];
    int recent=history[40];
    for(int i=41;i<60;i++)
        if(bounded16(recent-history[i])<0)recent=history[i];
    int count=0;
    if(bounded16(peak-20)>0 && bounded16(current-17578)<0 &&
       bounded16(current-20)>0 &&
       (bounded16(current-floor)<0 || bounded16(recent-1953)<0)){
        count=bounded16(SPEECH_STATE.background_count+1);
        if(bounded16(count-30)>0)count=30;
    }
    SPEECH_STATE.background_count=count;
    int background=bounded16(count-1)>0;
    native_audio_iram_Copy16(history+1,history,59);
    history[59]=current;

    int threshold=bounded16(count-8)>0?15565:13926;
    if(bounded16(count-15)>0)threshold=16383;
    int voiced=bounded16(native_audio_SpeechMedian(gain+4,5)-threshold)>0;
    if(bounded16(count-20)>0)voiced=bounded16(native_audio_SpeechMedian(gain,9)-threshold)>0;
    if(voiced)*hang=0;
    else{
        int next=bounded16(*hang+1);
        *hang=bounded16(next-10)>0?10:next;
    }
    return background;
}

FN(native_audio_SpeechHistory)
void native_audio_SpeechHistory(const short *lsf,const short *speech)
{
    int slot=bounded16(SPEECH_STATE.spectrum_index+10);
    if(!bounded16(slot-80))slot=0;
    SPEECH_STATE.spectrum_index=slot;
    native_audio_iram_Copy16(lsf,SPEECH_VECTOR(spectrum_history)+slot,10);
    int x=energy(speech,160);
    int shifts=norm32(x);
    int scaled=shift32(x,shifts);
    int exponent=0,fraction=0;
    if(scaled>0){
        exponent=30-shifts;
        fraction=interpolate(SPEECH_TABLE(log2_values),(scaled>>25)-32,(scaled>>10)&32767)>>16;
    }
    int logEnergy=bounded16(bounded16(exponent*1024)+(fraction>>5));
    logEnergy=bounded16(logEnergy-8521);
    int row=bounded16(SPEECH_STATE.energy_index+1);
    if(!bounded16(row-8))row=0;
    SPEECH_STATE.energy_index=row;
    (SPEECH_VECTOR(dtx_energy_history))[row]=logEnergy;
}

FN(native_audio_SpeechEnergy40)
int native_audio_SpeechEnergy40(const short *samples)
{
    int value=energy(samples,40);
    /* The stock saturating subtract of 0x7fffffff also sets the sticky
     * overflow bit for negative even results. Equality is impossible
     * because the multiply-accumulate result ends with a left shift. */
    if(value<0)OVERFLOW=1;
    return value>>4;
}

FN(native_audio_SpeechMatchGain)
void native_audio_SpeechMatchGain(const short *input,short *output)
{
    int target=native_audio_SpeechEnergy40(output);
    if(!target)return;
    int targetBits=norm32(target)-1;
    int targetMantissa=roundedHigh(shift32(target,targetBits));
    int reference=native_audio_SpeechEnergy40(input);
    int gain=0;
    if(reference){
        int bits=norm32(reference);
        int sourceMantissa=roundedHigh(shift32(reference,bits));
        int ratio=q15Ratio(targetMantissa,sourceMantissa);
        int scaled=shift32(ratio*128,bits-targetBits);
        gain=roundedHigh(shift32(inverseRoot(scaled),9));
    }
    for(int i=0;i<40;i++)output[i]=shift32(2*output[i]*gain,3)>>16;
}
