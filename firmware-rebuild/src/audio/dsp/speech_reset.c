/* SPDX-License-Identifier: Apache-2.0
 * High-memory state initializers for the scalar speech decoder.
 * The short-vector operations and spectral constants are supplied by the
 * speech overlay. InstallSpeechDecoder must have completed first. */
#include "native_speech_overlay.h"
#include "native_speech_kernel.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))


FN(native_audio_SpeechResetEnergy)
int native_audio_SpeechResetEnergy(void)
{
    native_audio_iram_Fill16(0,SPEECH_VECTOR(energy_history),60);
    SPEECH_STATE.background_count=0;
    return 0;
}

FN(native_audio_SpeechResetDTX)
int native_audio_SpeechResetDTX(void)
{
    SPEECH_STATE.elapsed=0;
    SPEECH_STATE.reciprocal_period=8192;
    SPEECH_STATE.log_energy=3500;
    SPEECH_STATE.previous_log_energy=3500;
    SPEECH_WORD(noise_seed)=0x70816958u;
    native_audio_iram_Copy16(SPEECH_TABLE(initial_lsp),SPEECH_VECTOR(current_lsp),10);
    native_audio_iram_Copy16(SPEECH_TABLE(initial_lsp),SPEECH_VECTOR(previous_lsp),10);
    SPEECH_STATE.spectrum_index=0;
    SPEECH_STATE.prediction_gain=0;
    SPEECH_STATE.energy_index=0;
    short *history=SPEECH_VECTOR(spectrum_history);
    native_audio_iram_Copy16(SPEECH_TABLE(initial_lsf),history,10);
    for(unsigned row=1;row<8;row++)
        native_audio_iram_Copy16(history,history+10*row,10);
    native_audio_iram_Fill16(0,SPEECH_VECTOR(deviations),80);
    native_audio_iram_Fill16(SPEECH_STATE.log_energy,SPEECH_VECTOR(dtx_energy_history),8);
    SPEECH_STATE.energy_offset=0;
    SPEECH_STATE.hangover=7;
    SPEECH_STATE.analysis_count=32767;
    SPEECH_STATE.sid=0;
    SPEECH_STATE.sid_data=0;
    SPEECH_STATE.sid_update=0;
    SPEECH_WORD(receive_state)=1;
    SPEECH_STATE.dtx_initialized=0;
    return 0;
}

FN(native_audio_SpeechResetState)
int native_audio_SpeechResetState(int partial)
{
    /* Only the exact mode one preserves DTX and synthesis history. */
    int full=partial!=1;
    SPEECH_WORD(excitation)=SPEECH_ADDR(excitation_frame);
    native_audio_iram_Fill16(0,SPEECH_VECTOR(excitation_history),154);
    if(full) native_audio_iram_Fill16(0,SPEECH_VECTOR(synthesis_memory),10);
    SPEECH_STATE.sharpening=0;
    SPEECH_STATE.last_lag=40;
    if(full) native_audio_iram_Copy16(SPEECH_TABLE(initial_lsp),SPEECH_VECTOR(last_lsp),10);
    SPEECH_STATE.bad_frame_state=0;
    SPEECH_STATE.lag=40;
    SPEECH_STATE.lag_state[0]=0;
    SPEECH_STATE.lag_state[1]=0;
    if(full) native_audio_iram_Fill16(0,SPEECH_VECTOR(gain_history),9);
    native_audio_iram_Fill16(0,SPEECH_VECTOR(previous_lags),9);
    native_audio_iram_ResetMean();
    if(full) native_audio_iram_ResetLsp();
    native_audio_iram_ResetSpectral();
    native_audio_iram_ResetPitch();
    native_audio_iram_ResetGain();
    if(full) native_audio_iram_ResetPredictor();
    native_audio_SpeechResetEnergy();
    SPEECH_STATE.source_seed=0x5555;
    native_audio_iram_ResetHistory();
    if(full) native_audio_SpeechResetDTX();
    return 0;
}
