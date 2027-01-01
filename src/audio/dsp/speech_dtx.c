/* SPDX-License-Identifier: Apache-2.0
 * Resident discontinuous-transmission synthesis. The speech installer
 * owns the history, LSP tables and mutable state in internal RAM. */
#include "native_speech_overlay.h"
#include "native_speech_kernel.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))
#define Add16 native_audio_iram_Add16
#define Sub16 native_audio_iram_Sub16
#define Add32 native_audio_iram_Add32
#define Sub32 native_audio_iram_Sub32
#define Left16 native_audio_iram_Left16
#define Left32 native_audio_iram_Left32
#define MulQ15 native_audio_iram_ProductQ15
#define Copy16 native_audio_iram_Copy16
static __attribute__((always_inline)) inline int product(int x,int y)
{
    return (int)((unsigned)((short)x*(short)y)<<1);
}

FN(native_audio_SpeechSynthesizeDTX)
void native_audio_SpeechSynthesizeDTX(short *memory,int state,int mode,short *fields,short *pcm,short *lpc)
{
    short *history=SPEECH_VECTOR(spectrum_history),*energy=SPEECH_VECTOR(dtx_energy_history);
    short *perturbation=SPEECH_VECTOR(deviations);
    const short *adjustment=SPEECH_TABLE(dtx_offset);
    short *current=SPEECH_VECTOR(current_lsp),*previous=SPEECH_VECTOR(previous_lsp);
    int *noiseSeed=(int *)SPEECH_ADDR(noise_seed);
    short lsp[10],lsf[10],randomLsf[10],randomLsp[10],stable[11],varied[11],reflection[10],pulses[40];

    if(SPEECH_STATE.sid_update && SPEECH_STATE.sid){
        SPEECH_STATE.energy_offset=adjustment[mode];
        int slot=Add16(SPEECH_STATE.spectrum_index,10);
        if(!Sub16(slot,80))slot=0;
        Copy16(history+SPEECH_STATE.spectrum_index,history+slot,10);
        int next=Add16(SPEECH_STATE.energy_index,1);
        if(!Sub16(next,8))next=0;
        energy[next]=energy[SPEECH_STATE.energy_index];
        SPEECH_STATE.log_energy=0;
        for(int i=0;i<8;i++)SPEECH_STATE.log_energy=Add16(SPEECH_STATE.log_energy,energy[i]>>3);
        for(int j=0;j<10;j++){
            int sum=0;
            for(int i=0;i<8;i++)sum+=history[10*i+j];
            lsf[j]=sum>>3;
        }
        native_audio_iram_SpectralCosine(lsf,current,10);
        SPEECH_STATE.log_energy=Sub16(SPEECH_STATE.log_energy,SPEECH_STATE.energy_offset);
        Copy16(history,perturbation,80);
        for(int j=0;j<10;j++){
            for(int i=0;i<8;i++){
                int index=10*i+j;
                int delta=Sub16(perturbation[index],lsf[j]);
                int scaled=MulQ15(delta,SPEECH_TABLE(dtx_delta)[j]);
                int magnitude=native_audio_iram_Abs16(scaled);
                if(magnitude>655)magnitude=655+((magnitude-655)>>2);
                if(magnitude>1310)magnitude=1310;
                perturbation[index]=scaled<0?-magnitude:magnitude;
            }
        }
    }
    if(SPEECH_STATE.sid){
        Copy16(current,previous,10);
        SPEECH_STATE.previous_log_energy=SPEECH_STATE.log_energy;
        if(SPEECH_STATE.sid_data){
            int elapsed=SPEECH_STATE.elapsed;
            SPEECH_STATE.elapsed=0;
            if(Sub16(elapsed,32)>0)elapsed=32;
            SPEECH_STATE.reciprocal_period=Sub16(elapsed,2)>=0?native_audio_iram_RatioQ15(1024,Left16(elapsed,10)):16384;
            native_audio_iram_SelectSpectral(fields[0]);
            native_audio_iram_DecodeSpectral(1,fields+1,current);
            native_audio_iram_Fill16(0,SPEECH_VECTOR(spectral_errors),10);
            int logEnergy=Sub16(Left16(fields[4],9),5120);
            SPEECH_STATE.log_energy=fields[4]?logEnergy:-32768;
            if(!SPEECH_STATE.dtx_initialized || !SPEECH_RECEIVE_LOW){
                Copy16(current,previous,10);
                SPEECH_STATE.previous_log_energy=SPEECH_STATE.log_energy;
            }
        }
        int predictor=Sub16(SPEECH_STATE.log_energy>>1,9000);
        if(predictor>0)predictor=0;
        if(Sub16(predictor,-14436)<0)predictor=-14436;
        for(int i=0;i<4;i++)SPEECH_VECTOR(predictor)[i]=predictor;
    }

    int oldOffset=MulQ15(SPEECH_STATE.energy_offset,29491);
    int newOffset=MulQ15(Left16(adjustment[mode],5),3277)>>5;
    SPEECH_STATE.energy_offset=Add16(oldOffset,newOffset);
    int step=MulQ15(Left16(Add16(1,SPEECH_STATE.elapsed),10),SPEECH_STATE.reciprocal_period);
    if(Sub16(step,1024)>0)step=1024;
    int alpha=Left16(step,4);
    int blend=product(alpha,SPEECH_STATE.log_energy);
    for(int i=0;i<10;i++)lsp[i]=MulQ15(alpha,current[i]);
    int beta=Sub16(16384,alpha);
    blend=Add32(blend,product(beta,SPEECH_STATE.previous_log_energy));
    for(int i=0;i<10;i++)lsp[i]=Left16(Add16(lsp[i],MulQ15(beta,previous[i])),1);

    int amplitude=Sub16(4096,MulQ15(Sub16(SPEECH_STATE.prediction_gain,2457),9830));
    if(Sub16(amplitude,4096)>0)amplitude=4096;
    if(amplitude<0)amplitude=0;
    amplitude=Left16(amplitude,3);
    int variation=10*native_audio_SpeechNoiseBits(noiseSeed,3);
    native_audio_iram_SpectralArc(lsp,lsf,10);
    for(int i=0;i<10;i++)randomLsf[i]=Add16(lsf[i],MulQ15(amplitude,perturbation[variation+i]));
    native_audio_iram_SeparateSpectral(lsf,205,10);
    native_audio_iram_SeparateSpectral(randomLsf,205,10);
    Copy16(lsf,SPEECH_VECTOR(past_lsf),10);
    native_audio_iram_SpectralCosine(lsf,lsp,10);
    native_audio_iram_SpectralCosine(randomLsf,randomLsp,10);
    native_audio_iram_LspToLpc(lsp,stable);
    native_audio_iram_LspToLpc(randomLsp,varied);
    for(int i=0;i<4;i++)Copy16(stable,lpc+11*i,11);

    native_audio_iram_Reflection(stable+1,reflection);
    int residual=32767;
    for(int i=0;i<10;i++)residual=MulQ15(residual,Sub16(32767,MulQ15(reflection[i],reflection[i])));
    short whole,part;
    native_audio_iram_Log2(residual,&whole,&part);
    int logGain=Add16(Left16(Sub16(whole,15),12),part>>3);
    logGain=Sub16(0,logGain)>>1;
    int oldGain=MulQ15(29491,SPEECH_STATE.prediction_gain);
    SPEECH_STATE.prediction_gain=Add16(oldGain,MulQ15(3277,logGain));
    int level=Add32(blend>>10,262144);
    level=Sub32(level,logGain*16);
    level=Add32(level,SPEECH_STATE.energy_offset*32);
    int factor=(short)native_audio_iram_Exp2(level>>16,(level>>1)&32767);
    for(int k=0;k<4;k++){
        native_audio_SpeechNoiseCode(noiseSeed,pulses);
        for(int i=0;i<40;i++)pulses[i]=MulQ15(factor,pulses[i]);
        native_audio_iram_SynthesisFilter(varied,pulses,pcm+40*k,40,memory,1);
    }

    SPEECH_STATE.smoothing[7]=20;
    SPEECH_STATE.smoothing[8]=0;
    if(!Sub16(state,2)){
        int elapsed=SPEECH_STATE.elapsed;
        if(Sub16(elapsed,32)>0)elapsed=32;
        if(elapsed<=0)elapsed=8;
        SPEECH_STATE.reciprocal_period=native_audio_iram_RatioQ15(1024,Left16(elapsed,10));
        SPEECH_STATE.elapsed=0;
        Copy16(current,previous,10);
        SPEECH_STATE.previous_log_energy=SPEECH_STATE.log_energy;
        SPEECH_STATE.log_energy=Sub16(SPEECH_STATE.log_energy,256);
    }
    if(SPEECH_STATE.sid && (SPEECH_STATE.sid_data || SPEECH_STATE.sid_update)){
        SPEECH_STATE.elapsed=0;
        SPEECH_STATE.dtx_initialized=1;
    }
}
