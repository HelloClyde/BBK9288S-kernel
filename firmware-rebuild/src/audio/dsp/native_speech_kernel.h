/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_SPEECH_KERNEL_H
#define NATIVE_SPEECH_KERNEL_H
/* IRAM decoder functions. The speech overlay must remain installed for the entire call. */
int native_audio_iram_ResetSpeech(void);
void native_audio_iram_Fill16(int value,short *dst,int count);
void native_audio_iram_ExpandParameters(int mode,const short *src,short *dst);
int native_audio_iram_ResetMean(void);
int native_audio_iram_ResetSpectral(void);
int native_audio_iram_ResetPitch(void);
int native_audio_iram_ResetGain(void);
int native_audio_iram_ResetPredictor(void);
int native_audio_iram_ResetLsp(void);
int native_audio_iram_ResetHistory(void);

/* Synthesis and filtering */
void native_audio_iram_Reflection(const short *input, short *reflection);
int native_audio_iram_Limit16(int value);
int native_audio_iram_Add32(int x, int y);
int native_audio_iram_Sub32(int x, int y);
int native_audio_iram_RoundWord(int value);
void native_audio_iram_SelectSpectral(int index);
void native_audio_iram_StoreGain(const short *value);
void native_audio_iram_StorePitch(const short *value);
void native_audio_iram_PushPredictor(int value);
void native_audio_iram_Log2(int x, short *exponent, short *fraction);
void native_audio_iram_SpectralCosine(const short *lsf, short *lsp, int n);
void native_audio_iram_Split32(int x, short *high, short *low);
int native_audio_iram_Exp2(int exponent, int fraction);
void native_audio_iram_SeparateSpectral(short *lsf, int gap, int n);
int native_audio_iram_RootTable(int x, short *scale);
void native_audio_iram_SynthesisFilter(const short *coeff, const short *input, short *output,
                                       int count, short *memory, int update);

/* Linear prediction and spectral interpolation */
void native_audio_iram_DecodePulses(int subframe, int signs, int index, short *out);
void native_audio_iram_DecodeGain(int index, const short *code, int even, short *pitch,
                                  short *gain);
void native_audio_iram_AverageLsp(const short *samples);
void native_audio_iram_LspToLpc(const short *lsp, short *out);
void native_audio_iram_InterpolateSpectral(const short *past, const short *present, int offset,
                                           short *out);
void native_audio_iram_InterpolateLpc(const short *past, const short *present, short *out);
void native_audio_iram_SpectralArc(const short *lsp, short *lsf, int n);
void native_audio_iram_PitchFilter(short *excitation, int lag, int fraction);

/* Saturating arithmetic and rounding */
int native_audio_iram_Add16(int x, int y);
int native_audio_iram_Sub16(int x, int y);
int native_audio_iram_Abs16(int value);
int native_audio_iram_Left16(int value, int count);
int native_audio_iram_Right16(int value, int count);
int native_audio_iram_ProductQ15(int x, int y);
int native_audio_iram_Negate16(int x);
int native_audio_iram_Left32(int x, int count);
int native_audio_iram_Right32(int x, int count);
int native_audio_iram_RoundedRight32(int x, int count);
int native_audio_iram_RatioQ15(int x, int y);
int native_audio_iram_Normalize32(int x);
int native_audio_iram_RoundedRight16(int x, int n);
int native_audio_iram_Abs32(int x);
int native_audio_iram_Normalize16(int value);

/* Pitch, spectral and gain decoding */
int native_audio_iram_SmoothGain(int mode, int gain, const short *reference, const short *lsf);
void native_audio_iram_DecodePitch(int index, int lower, int upper, int relative, int previous,
                                   short *lag, short *fraction, int compact);
void native_audio_iram_DecodeSpectral(int mode, const short *indices, short *out);
void native_audio_iram_PhaseDispersion(short *excitation, int codeGain, int pitchGain,
                                       short *innovation, int pitchFactor, int shift);

/* Bit and sample vectors */
int native_audio_iram_ReadBits(int n, const short *bits);
void native_audio_iram_Copy16(const short *src, short *dst, int count);

/* Resident decoder functions. Their callees can also depend on the speech overlay. */
int native_audio_SpeechResetEnergy(void);
int native_audio_SpeechResetDTX(void);
int native_audio_SpeechResetState(int partial);
void native_audio_SpeechDecodeCore(int mode,short *fields,int type,short *pcm,short *lpc);

/* Discontinuous transmission */
void native_audio_SpeechSynthesizeDTX(short *memory, int state, int mode, short *fields,
                                      short *pcm, short *lpc);

/* Frame levels and history */
int native_audio_SpeechBackground(const short *gain, const short *speech, short *hang);
void native_audio_SpeechHistory(const short *lsf, const short *speech);
void native_audio_SpeechMatchGain(const short *input, short *output);

/* Receive state and noise generation */
int native_audio_SpeechReceiveDTX(int frame);
int native_audio_SpeechMedian(const short *samples, int length);
int native_audio_SpeechNoiseBits(int *seed, int length);
void native_audio_SpeechNoiseCode(int *seed, short *code);

#endif
