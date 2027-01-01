/* SPDX-License-Identifier: Apache-2.0
 * Frame synthesis in the resident part of the decoder. All low addresses
 * below refer to the installed speech overlay, never the power overlay. */
#include "native_speech_overlay.h"
#include "native_speech_kernel.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define EXCITATION ((short *)SPEECH_WORD(excitation))
static __attribute__((always_inline)) inline int product(int x,int y)
{
    return (int)((unsigned)((short)x*(short)y)<<1);
}

FN(native_audio_SpeechDecodeCore)
void native_audio_SpeechDecodeCore(int mode,short *fields,int type,short *pcm,short *lpc)
{
    int state=native_audio_SpeechReceiveDTX(type);
    if(state){
        native_audio_SpeechResetState(1);
        native_audio_SpeechSynthesizeDTX(SPEECH_VECTOR(synthesis_memory),state,mode,fields,pcm,lpc);
        native_audio_iram_SpectralCosine(SPEECH_VECTOR(past_lsf),SPEECH_VECTOR(last_lsp),10);
    }else{
        short spectrum[10],previous[10],interpolated[10];
        short code[40],boosted[40],filtered[40];
        short *synthesis=filtered;
        short pitch=0,codeGain;
        int gainIndex=0;
        SPEECH_STATE.bad_frame_state=native_audio_iram_Sub16(SPEECH_STATE.bad_frame_state,6)==0?5:0;
        if(!native_audio_iram_Sub16(SPEECH_RECEIVE_LOW,1))SPEECH_STATE.bad_frame_state=5;
        native_audio_iram_Copy16(SPEECH_VECTOR(past_lsf),previous,10);
        native_audio_iram_DecodeSpectral(mode,fields,spectrum);
        fields+=3;
        native_audio_iram_InterpolateLpc(SPEECH_VECTOR(last_lsp),spectrum,lpc);
        native_audio_iram_Copy16(spectrum,SPEECH_VECTOR(last_lsp),10);
        for(int frame=0;frame<4;frame++,lpc+=11){
            int offset=frame*40;
            int even=!(frame&1);
            int index=*fields++;
            int lower=native_audio_iram_Sub16(SPEECH_STATE.last_lag,5);
            if(native_audio_iram_Sub16(lower,20)<0)lower=20;
            int upper=native_audio_iram_Add16(lower,9);
            if(upper>143){upper=143;lower=134;}
            short lag,fraction;
            native_audio_iram_DecodePitch(index,lower,upper,offset,SPEECH_STATE.last_lag,&lag,&fraction,1);
            SPEECH_STATE.lag=lag;
            native_audio_iram_PitchFilter(EXCITATION,lag,fraction);
            int positions=*fields++;
            int signs=*fields++;
            native_audio_iram_DecodePulses(frame,signs,positions,code);
            int sharpening=native_audio_iram_Left16(SPEECH_STATE.sharpening,1);
            for(int i=lag;i<40;i++){
                int delayed=native_audio_iram_ProductQ15(code[i-lag],sharpening);
                code[i]=native_audio_iram_Add16(code[i],delayed);
            }
            if(even)gainIndex=*fields++;
            native_audio_iram_DecodeGain(gainIndex,code,even,&pitch,&codeGain);
            native_audio_iram_StorePitch(&pitch);
            native_audio_iram_StoreGain(&codeGain);
            int clipped=native_audio_iram_Sub16(pitch,13017)>0?13017:pitch;
            if(!even)SPEECH_STATE.sharpening=clipped;
            int emphasis=native_audio_iram_Left16(clipped,1);
            if(native_audio_iram_Sub16(emphasis,16384)>0){
                for(int i=0;i<40;i++){
                    int partial=native_audio_iram_ProductQ15(EXCITATION[i],emphasis);
                    boosted[i]=native_audio_iram_RoundWord(product(partial,pitch));
                }
            }
            native_audio_iram_Copy16(SPEECH_VECTOR(previous_lags[1]),SPEECH_VECTOR(previous_lags),8);
            SPEECH_STATE.previous_lags[8]=pitch;
            native_audio_iram_InterpolateSpectral(previous,SPEECH_VECTOR(past_lsf),offset,interpolated);
            int gain=native_audio_iram_SmoothGain(mode,codeGain,interpolated,SPEECH_VECTOR(mean_lsf));
            for(int i=0;i<40;i++){
                int sample=EXCITATION[i];
                filtered[i]=sample;
                int mixed=native_audio_iram_Add32(product(sample,pitch),product(code[i],codeGain));
                EXCITATION[i]=native_audio_iram_RoundWord(native_audio_iram_Left32(mixed,1));
            }
            native_audio_iram_PhaseDispersion(filtered,gain,pitch,code,pitch,1);
            unsigned energy=0;
            for(int i=0;i<40;i++)energy+=(unsigned)(filtered[i]*filtered[i]);
            short scale;
            int root=native_audio_iram_RootTable((int)(energy<<1)>>1,&scale);
            int exponent=(scale>>1)+15;
            int level=native_audio_iram_Right32(root,exponent)>>2;
            native_audio_iram_Copy16(SPEECH_VECTOR(gain_history[1]),SPEECH_VECTOR(gain_history),8);
            SPEECH_STATE.gain_history[8]=level;
            /* Stock slot SP+344 is initialized once per frame. After
             * boosting it continues to refer to the compensated buffer. */
            if(native_audio_iram_Sub16(emphasis,16384)>0){
                for(int i=0;i<40;i++)boosted[i]=native_audio_iram_Add16(boosted[i],filtered[i]);
                native_audio_SpeechMatchGain(filtered,boosted);
                synthesis=boosted;
            }
            SPEECH_WORD(overflow)=0;
            native_audio_iram_SynthesisFilter(lpc,synthesis,pcm+offset,40,SPEECH_VECTOR(synthesis_memory),0);
            if(SPEECH_WORD(overflow)){
                short *history=SPEECH_VECTOR(excitation_history);
                for(int i=0;i<194;i++)history[i]>>=2;
                for(int i=0;i<40;i++)filtered[i]>>=2;
                native_audio_iram_SynthesisFilter(lpc,filtered,pcm+offset,40,SPEECH_VECTOR(synthesis_memory),1);
            }else native_audio_iram_Copy16(pcm+offset+30,SPEECH_VECTOR(synthesis_memory),10);
            native_audio_iram_Copy16(SPEECH_VECTOR(excitation_history[40]),SPEECH_VECTOR(excitation_history),154);
            SPEECH_STATE.last_lag=lag;
        }
        SPEECH_STATE.lag_state[0]=native_audio_SpeechBackground(SPEECH_VECTOR(previous_lags),pcm,SPEECH_VECTOR(lag_state[1]));
        native_audio_SpeechHistory(SPEECH_VECTOR(past_lsf),pcm);
    }
    native_audio_iram_AverageLsp(SPEECH_VECTOR(past_lsf));
    SPEECH_WORD(receive_state)=(unsigned)state;
}
