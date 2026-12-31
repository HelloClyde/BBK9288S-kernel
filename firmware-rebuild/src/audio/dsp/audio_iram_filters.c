#include "native_speech_overlay.h"
#include "native_speech_kernel.h"
#include "native_audio_rom.h"
/* SPDX-License-Identifier: Apache-2.0
 * Speech-overlay short-vector transforms and spectral arithmetic.
 * Tables in high memory are the original read-only codec constants. */
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define OVERFLOW SPEECH_WORD(overflow)
#define INLINE static __attribute__((always_inline)) inline


FN(native_audio_iram_Reflection)
void native_audio_iram_Reflection(const short *input,short *reflection)
{
    short current[10],next[10];
    native_audio_iram_Copy16(input,current,10);
    for(int k=9;k>=0;k--){
        if(native_audio_iram_Abs16(current[k])>=4096)goto unstable;
        int coefficient=current[k]*8;
        reflection[k]=coefficient;
        int divisor=0x7fffffff-2*coefficient*coefficient;
        int bits=native_audio_iram_Normalize32(divisor);
        int scale=15-bits;
        int mantissa=native_audio_iram_RoundWord(native_audio_iram_Left32(divisor,bits));
        int fraction=native_audio_iram_RatioQ15(16384,mantissa);
        for(int i=0;i<k;i++){
            int residual=native_audio_iram_Sub32(current[i]*65536,2*coefficient*current[k-1-i]);
            int product=(int)((unsigned)(fraction*native_audio_iram_RoundWord(residual))<<1);
            int updated=native_audio_iram_RoundedRight32(product,scale);
            if(native_audio_iram_Abs32(updated)>32767)goto unstable;
            next[i]=updated;
        }
        native_audio_iram_Copy16(next,current,k);
    }
    return;
unstable:
    native_audio_iram_Fill16(0,reflection,10);
}

/* Shared saturation exit stored in the remaining space of Reflection.
 * Both overflow cases inherit the sign of the first operand. */
static __attribute__((used,noinline,section(".c_native_audio_iram_Reflection")))
int speech_overflow(int x);

FN(native_audio_iram_Limit16)
int native_audio_iram_Limit16(int value)
{
    if(value>32767 || value< -32768)return speech_overflow(value)>>16;
    return value;
}
FN(native_audio_iram_Add32)
int native_audio_iram_Add32(int x,int y)
{
    int result=(int)((unsigned)x+(unsigned)y);
    if(((result^x)&(result^y))<0)return speech_overflow(x);
    return result;
}
FN(native_audio_iram_Sub32)
int native_audio_iram_Sub32(int x,int y)
{
    int result=(int)((unsigned)x-(unsigned)y);
    if(((x^y)&(x^result))<0)return speech_overflow(x);
    return result;
}
FN(native_audio_iram_RoundWord)
int native_audio_iram_RoundWord(int value)
{
    return native_audio_iram_Add32(value,32768)>>16;
}

INLINE int interpolate(const short *table,int index,int fraction)
{
    int left=table[index];
    int slope=native_audio_iram_Sub16(left,table[index+1]);
    return left*65536-2*slope*fraction;
}

FN(native_audio_iram_SelectSpectral)
void native_audio_iram_SelectSpectral(int index)
{
    native_audio_iram_Copy16((const short *)((int)BBK_ROM_SPEECH_BOOKS_PREDICTORS)+10*(short)index,SPEECH_VECTOR(spectral_errors),10);
}

FN(native_audio_iram_StoreGain)
void native_audio_iram_StoreGain(const short *value)
{
    SPEECH_STATE.gain_state[6]=*value;
    SPEECH_STATE.gain_state[5]=*value;
    for(int i=0;i<4;i++)SPEECH_ELEMENT(gain_state,i)=SPEECH_ELEMENT(gain_state,i+1);
    SPEECH_STATE.gain_state[4]=*value;
}

FN(native_audio_iram_StorePitch)
void native_audio_iram_StorePitch(const short *value)
{
    SPEECH_STATE.pitch_state[6]=*value;
    SPEECH_STATE.pitch_state[5]=*value;
    if(native_audio_iram_Sub16(SPEECH_STATE.pitch_state[5],16384)>0)SPEECH_STATE.pitch_state[5]=16384;
    for(int i=0;i<4;i++)SPEECH_ELEMENT(pitch_state,i)=SPEECH_ELEMENT(pitch_state,i+1);
    SPEECH_STATE.pitch_state[4]=SPEECH_STATE.pitch_state[5];
}

FN(native_audio_iram_PushPredictor)
void native_audio_iram_PushPredictor(int value)
{
    for(int i=3;i>0;i--)SPEECH_ELEMENT(predictor,i)=SPEECH_ELEMENT(predictor,i-1);
    SPEECH_STATE.predictor[0]=value;
}

FN(native_audio_iram_InverseRoot)
int native_audio_iram_InverseRoot(int x)
{
    if(x<=0)return 0x3fffffff;
    int count=native_audio_iram_Normalize32(x);
    int normalized=native_audio_iram_Left32(x,count);
    int exponent=30-count;
    if(!(exponent&1))normalized>>=1;
    int index=(normalized>>25)-16;
    int root=interpolate(SPEECH_TABLE(inverse_sqrt),index,(normalized>>10)&32767);
    return root>>((exponent>>1)+1);
}

FN(native_audio_iram_NormalizedLog)
void native_audio_iram_NormalizedLog(int x,int count,short *exponent,short *fraction)
{
    if(x<=0){*exponent=0;*fraction=0;return;}
    *exponent=native_audio_iram_Sub16(30,count);
    *fraction=interpolate(SPEECH_TABLE(log2_values),(x>>25)-32,(x>>10)&32767)>>16;
}

FN(native_audio_iram_Log2)
void native_audio_iram_Log2(int x,short *exponent,short *fraction)
{
    int count=native_audio_iram_Normalize32(x);
    int normalized=native_audio_iram_Left32(x,count);
    native_audio_iram_NormalizedLog(normalized,count,exponent,fraction);
}

FN(native_audio_iram_SpectralCosine)
void native_audio_iram_SpectralCosine(const short *lsf,short *lsp,int n)
{
    const short *table=(const short *)((int)BBK_ROM_SPEECH_BOOKS_COSINE);
    for(int i=0;i<(short)n;i++){
        int index=lsf[i]>>8;
        int position=lsf[i]&255;
        int slope=native_audio_iram_Sub16(table[index+1],table[index]);
        lsp[i]=native_audio_iram_Add16(table[index],(slope*position)>>8);
    }
}

FN(native_audio_iram_Split32)
void native_audio_iram_Split32(int x,short *high,short *low)
{
    *high=x>>16;
    *low=(x>>1)&32767;
}

FN(native_audio_iram_Exp2)
int native_audio_iram_Exp2(int exponent,int fraction)
{
    int x=(short)fraction;
    int normalized=interpolate(SPEECH_TABLE(exp2_values),x>>10,(x&1023)<<5);
    return native_audio_iram_RoundedRight32(normalized,native_audio_iram_Sub16(30,exponent));
}

FN(native_audio_iram_SeparateSpectral)
void native_audio_iram_SeparateSpectral(short *lsf,int gap,int n)
{
    int floor=(short)gap;
    for(int i=0;i<(short)n;i++){
        if(native_audio_iram_Sub16(lsf[i],floor)<0)lsf[i]=floor;
        floor=native_audio_iram_Add16(lsf[i],gap);
    }
}

/* The original CALL at 0x27d4 computes a correction but reloads the
 * non-interpolated table value into r4 at 0x27dc before returning. */
FN(native_audio_iram_RootTable)
int native_audio_iram_RootTable(int x,short *scale)
{
    if(x<=0){*scale=0;return 0;}
    int bits=native_audio_iram_Normalize32(x)&~1;
    int normalized=native_audio_iram_Left32(x,bits);
    *scale=bits;
    const short *table=(const short *)((int)BBK_ROM_SPEECH_BOOKS_ROOT);
    int index=(normalized>>25)-16;
    int value=table[index];
    int slope=native_audio_iram_Sub16(value,table[index+1]);
    (void)native_audio_iram_Sub32(normalized>>10,2*slope*((normalized>>10)&32767));
    return value*65536;
}

FN(native_audio_iram_SynthesisFilter)
void native_audio_iram_SynthesisFilter(const short *coeff,const short *input,short *output,
                                    int count,short *memory,int update)
{
    short work[80];
    native_audio_iram_Copy16(memory,work,10);
    int length=(short)count;
    for(int i=0;i<length;i++){
        unsigned sum=0;
        for(int j=0;j<10;j++)sum+=(unsigned)(coeff[10-j]*work[i+j]);
        int source=(int)((unsigned)(input[i]*coeff[0])<<1);
        int residual=native_audio_iram_Sub32(source,(int)(sum<<1));
        work[i+10]=native_audio_iram_RoundWord(native_audio_iram_Left32(residual,3));
    }
    native_audio_iram_Copy16(work+10,output,length);
    if((short)update)native_audio_iram_Copy16(output+length-10,memory,10);
}


static int speech_overflow(int x)
{
    OVERFLOW=1;
    return x<0?(-0x7fffffff-1):0x7fffffff;
}
