/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_CONTROL_H
#define NATIVE_AUDIO_CONTROL_H
#include <stddef.h>
#ifdef NATIVE_AUDIO_CONTROL_USE_SDK_TYPES
#include "Audio.h"
typedef AUDIOSTATUS native_audio_status;
#else
typedef struct tagAUDIOSTATUS {
    short IsRunning,PlayStatus;
    long TotalTime,CurrentTime,BitRate,SamplingRate;
    short IsVBR,IsStereo;
} native_audio_status;
#endif
_Static_assert(sizeof(native_audio_status)==24,"native SDK AUDIOSTATUS24");
_Static_assert(offsetof(native_audio_status,CurrentTime)==8 && offsetof(native_audio_status,BitRate)==12 &&
               offsetof(native_audio_status,SamplingRate)==16 && offsetof(native_audio_status,IsVBR)==20 &&
               offsetof(native_audio_status,IsStereo)==22,"native status offsets");
short native_audio_GetStatus(int handle,native_audio_status *status);
short native_audio_CloseAll(void);
void native_audio_ReleaseScratchBuffers(void);
void native_audio_ForceHardwareIdle(void);
void native_audio_ShutdownStep(void);
void native_audio_SetHardwareMode(unsigned mode);
void native_audio_ControlDelay(unsigned raw_units);
/* Eight actual Close and eight Status producers take signed integer codec
 * handles and return full R4 words. Upper consumers ignore these words;
 * their call types must still match the real producers. Status suppliers
 * copy64 bytes into the historical68-byte scratch. The vector-table writer
 * and active worker lifetime remain separate recovery obligations. */
typedef union {unsigned words[17];unsigned char bytes[68];} native_codec_status68;
typedef int (*native_codec_status_proc)(int,void *);
typedef int (*native_codec_close_proc)(int);
typedef int (*native_audio_finish_proc)(int,int);
enum { STREAM_START_TIME, STREAM_END_TIME, STREAM_LOOPS_REMAINING, STREAM_REQUESTED_RATE };
enum { STREAM_LYRIC_TIME, STREAM_LYRIC_TAG_ADDRESS };
struct tagLYRICTAG;
typedef int (*native_audio_lyric_proc)(const struct tagLYRICTAG *);
/* Play and Record use the same word for end time. Play decrements
 * a positive loop count before handing the stream to the worker.
 * The request rate, set by Open, is also consumed by the recorder. */
typedef struct {
    void *decoder;
    int codec;
    unsigned mode,state;
    long position;
    unsigned playback[4];
    unsigned owns_scratch,lyric[2];
    native_audio_finish_proc finished;
    unsigned lyric_callback_word; /* SetCallBack stores the caller's raw address. */
    long bit_rate;
    unsigned end_byte_offset;
} native_audio_record64;
_Static_assert(offsetof(native_audio_record64,playback[STREAM_START_TIME])==20 &&
               offsetof(native_audio_record64,playback[STREAM_END_TIME])==24 &&
               offsetof(native_audio_record64,playback[STREAM_LOOPS_REMAINING])==28 &&
               offsetof(native_audio_record64,playback[STREAM_REQUESTED_RATE])==32 &&
               offsetof(native_audio_record64,owns_scratch)==36 &&
               offsetof(native_audio_record64,lyric[STREAM_LYRIC_TIME])==40 &&
               offsetof(native_audio_record64,lyric[STREAM_LYRIC_TAG_ADDRESS])==44 &&
               offsetof(native_audio_record64,lyric_callback_word)==52 &&
               offsetof(native_audio_record64,end_byte_offset)==60,"shared stream fields");
_Static_assert(sizeof(native_audio_record64)==64 && offsetof(native_audio_record64,finished)==48 && offsetof(native_audio_record64,bit_rate)==56,"native stream64 producer layout");
#endif
