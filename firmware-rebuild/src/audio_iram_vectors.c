/* SPDX-License-Identifier: Apache-2.0 */
#include "native_speech_overlay.h"
#include "native_speech_kernel.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))

FN(native_audio_iram_ReadBits)
int native_audio_iram_ReadBits(int n,const short *bits)
{
    int value=0;
    for(int left=(short)n;left>0;left--) {
        if(value>16383) {
            SPEECH_INT(overflow)=1;
            value=32767;
        } else value<<=1;
        int bit=*bits++;
        /* The original computes a saturating bit-minus-one before
         * testing equality, including for malformed, signed input. */
        if(bit == -32768) SPEECH_INT(overflow)=1;
        if(bit==1) {
            if(value==32767) SPEECH_INT(overflow)=1;
            else value++;
        }
    }
    return value;
}

FN(native_audio_iram_ExpandParameters)
void native_audio_iram_ExpandParameters(int mode,const short *bits,short *dst)
{
    const short *volatile *widths=(const short *volatile *)SPEECH_TABLE_ADDR(widths);
    int count=((const volatile short *)SPEECH_TABLE_ADDR(field_counts))[mode];
    for(int n=0;n<count;n++) {
        dst[n]=(short)native_audio_iram_ReadBits(widths[mode][n],bits);
        bits+=widths[mode][n];
    }
}

FN(native_audio_iram_Copy16)
void native_audio_iram_Copy16(const short *src,short *dst,int count)
{
    for(int n=(short)count;n>0;n--) *dst++=*src++;
}

FN(native_audio_iram_Fill16)
void native_audio_iram_Fill16(int value,short *dst,int count)
{
    for(int n=(short)count;n>0;n--) *dst++=(short)value;
}

FN(native_audio_iram_ResetMean)
int native_audio_iram_ResetMean(void)
{
    native_audio_iram_Fill16(0,SPEECH_VECTOR(smoothing),7);
    SPEECH_STATE.smoothing[7]=0;
    SPEECH_STATE.smoothing[8]=0;
    return 0;
}

FN(native_audio_iram_ResetSpectral)
int native_audio_iram_ResetSpectral(void)
{
    /* Preserve the two ordered ten-halfword passes. Both fit this
     * 40-byte slot without saving any registers for helper calls. */
    volatile short *history=SPEECH_VECTOR(spectral_errors);
    do { *history++=0; } while(history!=SPEECH_VECTOR(past_lsf));
    const volatile short *initial=SPEECH_TABLE(initial_lsf);
    volatile short *current=SPEECH_VECTOR(past_lsf);
    do { *current++=*initial++; } while(current!=SPEECH_VECTOR(pitch_state));
    return 0;
}
