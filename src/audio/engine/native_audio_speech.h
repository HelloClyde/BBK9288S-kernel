/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_SPEECH_H
#define NATIVE_AUDIO_SPEECH_H
void native_audio_InstallSpeechDecoder(void);
int native_audio_SpeechOpen(const unsigned char *src,int bytes);
int native_audio_SpeechClose(void);
int native_audio_SpeechReadFrame(void *out);
int native_audio_SpeechDecode(const unsigned char *src,void *out,int bytes);

/* The original decoder executes in internal RAM after the 0205ea1c
 * byte copy. The linked C sections retain these fixed entry addresses. */
int native_audio_iram_InitSpeech(void);
int native_audio_iram_UnpackSpeech(int kind,const unsigned char *packet,int *mode,short *parameters);
int native_audio_iram_SynthesizeSpeech(int mode,short *parameters,int type,short *samples);
#endif
