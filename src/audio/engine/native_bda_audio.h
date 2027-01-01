/* SPDX-License-Identifier: Apache-2.0
 * BDA audio directory at 0x0200020c and its 30 SDK function pointers.
 * Use the same object declaration in both the table and the root.
 * Struct tags are completed by the appropriate audio implementation.
 */
#ifndef NATIVE_BDA_AUDIO_H
#define NATIVE_BDA_AUDIO_H
#include <stddef.h>

struct tagAUDIOOPENPARAM;
struct tagAUDIOPLAYPARAM;
struct tagAUDIORECORDPARAM;
struct tagAUDIOSTATUS;
struct tagLYRICTAG;
struct tagMEDIAFILEINFO;
struct tagMIXEROPENPARAM;
struct tagMIXERSOURCE;

int native_audio_Open(struct tagAUDIOOPENPARAM *);
short native_audio_Close(int);
short native_audio_CloseAll(void);
short native_audio_Seek(int, long, int);
short native_audio_Play(int, struct tagAUDIOPLAYPARAM *);
short native_audio_Record(int, struct tagAUDIORECORDPARAM *);
short native_audio_Pause(int);
short native_audio_Resume(int);
short native_audio_Stop(int);
long native_audio_Read(int, void *, long);
long native_audio_Write(int, const void *, long);
short native_audio_GetStatus(int, struct tagAUDIOSTATUS *);
short native_audio_GetMediaInfo(int, struct tagMEDIAFILEINFO *);
short native_audio_SetCallBack(int, int, void *);
const struct tagLYRICTAG * native_audio_GetLyric(unsigned long *);
void native_audio_DriverMute(short);
void native_audio_DriverSetVolume(int);
int native_audio_DriverGetVolume(void);
void native_audio_DriverSetEQ(int);
int native_audio_DriverGetEQ(void);
short native_audio_MSourceOpen(struct tagMIXERSOURCE *);
short native_audio_MSourceClose(struct tagMIXERSOURCE *);
short native_audio_MOpen(struct tagMIXEROPENPARAM *);
short native_audio_MSetChannel(int, struct tagMIXERSOURCE *, int, int);
short native_audio_MStart(void);
short native_audio_MStop(void);
short native_audio_MClose(void);
void * native_audio_GetFavParam(void);
void native_audio_DriverSetChannel(int);
int native_audio_DriverGetChannel(void);

struct audio_api {
    int (*Open)(struct tagAUDIOOPENPARAM *);
    short (*Close)(int);
    short (*CloseAll)(void);
    short (*Seek)(int, long, int);
    short (*Play)(int, struct tagAUDIOPLAYPARAM *);
    short (*Record)(int, struct tagAUDIORECORDPARAM *);
    short (*Pause)(int);
    short (*Resume)(int);
    short (*Stop)(int);
    long (*Read)(int, void *, long);
    long (*Write)(int, const void *, long);
    short (*GetStatus)(int, struct tagAUDIOSTATUS *);
    short (*GetMediaInfo)(int, struct tagMEDIAFILEINFO *);
    short (*SetCallBack)(int, int, void *);
    const struct tagLYRICTAG * (*GetLyric)(unsigned long *);
    void (*Mute)(short);
    void (*SetVolume)(int);
    int (*GetVolume)(void);
    void (*SetEQ)(int);
    int (*GetEQ)(void);
    short (*MSourceOpen)(struct tagMIXERSOURCE *);
    short (*MSourceClose)(struct tagMIXERSOURCE *);
    short (*MOpen)(struct tagMIXEROPENPARAM *);
    short (*MSetChannel)(int, struct tagMIXERSOURCE *, int, int);
    short (*MStart)(void);
    short (*MStop)(void);
    short (*MClose)(void);
    void * (*GetFavParam)(void);
    void (*SetChannel)(int);
    int (*GetChannel)(void);
};
_Static_assert(sizeof(struct audio_api) == 120, "audio table ABI");
_Static_assert(offsetof(struct audio_api, Open) == 0, "audio slot 0");
_Static_assert(offsetof(struct audio_api, Close) == 4, "audio slot 1");
_Static_assert(offsetof(struct audio_api, CloseAll) == 8, "audio slot 2");
_Static_assert(offsetof(struct audio_api, Seek) == 12, "audio slot 3");
_Static_assert(offsetof(struct audio_api, Play) == 16, "audio slot 4");
_Static_assert(offsetof(struct audio_api, Record) == 20, "audio slot 5");
_Static_assert(offsetof(struct audio_api, Pause) == 24, "audio slot 6");
_Static_assert(offsetof(struct audio_api, Resume) == 28, "audio slot 7");
_Static_assert(offsetof(struct audio_api, Stop) == 32, "audio slot 8");
_Static_assert(offsetof(struct audio_api, Read) == 36, "audio slot 9");
_Static_assert(offsetof(struct audio_api, Write) == 40, "audio slot 10");
_Static_assert(offsetof(struct audio_api, GetStatus) == 44, "audio slot 11");
_Static_assert(offsetof(struct audio_api, GetMediaInfo) == 48, "audio slot 12");
_Static_assert(offsetof(struct audio_api, SetCallBack) == 52, "audio slot 13");
_Static_assert(offsetof(struct audio_api, GetLyric) == 56, "audio slot 14");
_Static_assert(offsetof(struct audio_api, Mute) == 60, "audio slot 15");
_Static_assert(offsetof(struct audio_api, SetVolume) == 64, "audio slot 16");
_Static_assert(offsetof(struct audio_api, GetVolume) == 68, "audio slot 17");
_Static_assert(offsetof(struct audio_api, SetEQ) == 72, "audio slot 18");
_Static_assert(offsetof(struct audio_api, GetEQ) == 76, "audio slot 19");
_Static_assert(offsetof(struct audio_api, MSourceOpen) == 80, "audio slot 20");
_Static_assert(offsetof(struct audio_api, MSourceClose) == 84, "audio slot 21");
_Static_assert(offsetof(struct audio_api, MOpen) == 88, "audio slot 22");
_Static_assert(offsetof(struct audio_api, MSetChannel) == 92, "audio slot 23");
_Static_assert(offsetof(struct audio_api, MStart) == 96, "audio slot 24");
_Static_assert(offsetof(struct audio_api, MStop) == 100, "audio slot 25");
_Static_assert(offsetof(struct audio_api, MClose) == 104, "audio slot 26");
_Static_assert(offsetof(struct audio_api, GetFavParam) == 108, "audio slot 27");
_Static_assert(offsetof(struct audio_api, SetChannel) == 112, "audio slot 28");
_Static_assert(offsetof(struct audio_api, GetChannel) == 116, "audio slot 29");

extern const struct audio_api native_prefix_audio_words;
extern const struct audio_api *const native_prefix_audio_root;
_Static_assert(sizeof(native_prefix_audio_root)==4, "BDA audio root pointer");
#endif
