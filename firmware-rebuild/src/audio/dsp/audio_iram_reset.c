/* SPDX-License-Identifier: Apache-2.0
 * Speech-only short-vector initialization. The separate power overlay
 * occupies the same run addresses after a launcher power transition. */
#include "native_speech_overlay.h"
#include "native_speech_kernel.h"
#define FN(n) __attribute__((used,noinline,section(".c_" #n)))

FN(native_audio_iram_ResetGain)
int native_audio_iram_ResetGain(void)
{
    native_audio_iram_Fill16(1,SPEECH_VECTOR(gain_state),5);
    SPEECH_STATE.gain_state[5]=0;
    SPEECH_STATE.gain_state[6]=1;
    return 0;
}

FN(native_audio_iram_ResetPitch)
int native_audio_iram_ResetPitch(void)
{
    native_audio_iram_Fill16(1640,SPEECH_VECTOR(pitch_state),5);
    SPEECH_STATE.pitch_state[5]=0;
    SPEECH_STATE.pitch_state[6]=16384;
    return 0;
}

FN(native_audio_iram_ResetPredictor)
int native_audio_iram_ResetPredictor(void)
{
    native_audio_iram_Fill16(-14336,SPEECH_VECTOR(predictor),4);
    return 0;
}

FN(native_audio_iram_ResetLsp)
int native_audio_iram_ResetLsp(void)
{
    native_audio_iram_Copy16(SPEECH_TABLE(initial_lsf),SPEECH_VECTOR(mean_lsf),10);
    return 0;
}

FN(native_audio_iram_ResetHistory)
int native_audio_iram_ResetHistory(void)
{
    native_audio_iram_Fill16(0,SPEECH_VECTOR(dispersion_state),5);
    SPEECH_STATE.dispersion_state[5]=0;
    SPEECH_STATE.dispersion_state[6]=0;
    SPEECH_STATE.dispersion_state[7]=0;
    return 0;
}
