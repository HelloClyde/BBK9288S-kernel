/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_STREAM_H
#define NATIVE_AUDIO_STREAM_H
#include "native_audio_control.h"
#ifdef NATIVE_AUDIO_CONTROL_USE_SDK_TYPES
typedef AUDIORECORDPARAM native_audio_record_param;
typedef MEDIAFILEINFO native_audio_media_info;
typedef MIXERSOURCE native_audio_mix_source;
#else
typedef struct tagAUDIORECORDPARAM { long Time; } native_audio_record_param;
typedef struct tagMEDIAFILEINFO {
    unsigned long dwFileLength, dwDuration, dwBitRate, dwSampleRate;
    unsigned char bSampleSize, bChannels, bIsVBR, bIsProtected;
    unsigned long dwNumOfFrames, dwFrameSize, dwFrameDuration, dwFrameOffset;
    const char *szArtist, *szAlbumTitle;
    unsigned short wYear, wTrackNumber;
    const char *szGenre, *szLyrics, *szTitle, *szComments;
} native_audio_media_info;
typedef struct tagMIXERSOURCE {
    void *lpData;
    long dwLength, dwReserved[6];
} native_audio_mix_source;
#endif
_Static_assert(sizeof(native_audio_record_param)==4 && sizeof(native_audio_mix_source)==32,
               "Audio.h recording and mixer sizes");
_Static_assert(sizeof(native_audio_media_info)==64 && offsetof(native_audio_media_info,szArtist)==36 &&
               offsetof(native_audio_media_info,szComments)==60,"MEDIAFILEINFO64");
short native_audio_Seek(int,long,int);
short native_audio_Record(int,native_audio_record_param *);
short native_audio_Pause(int);
short native_audio_Resume(int);
long native_audio_Read(int,void *,long);
long native_audio_Write(int,const void *,long);
short native_audio_GetMediaInfo(int,native_audio_media_info *);
short native_audio_SetCallBack(int,int,void *);
void native_audio_DriverMute(short);
int native_audio_DriverGetVolume(void);
void native_audio_DriverSetEQ(int);
int native_audio_DriverGetEQ(void);
void native_audio_DriverSetChannel(int);
int native_audio_DriverGetChannel(void);
short native_audio_MSourceOpen(native_audio_mix_source *);
short native_audio_MSourceClose(native_audio_mix_source *);
short native_audio_MStart(void);
short native_audio_MStop(void);
short native_audio_MClose(void);
void *native_audio_GetFavParam(void);
#endif
