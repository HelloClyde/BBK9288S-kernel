/* SDK application calls through the original public Audio API data root.
 * The loader normally supplies tpDL_AudioTable; this standalone consumer
 * reads that same root directly, without binding any recovered function. */
#include "sysCOMM.h"
#include "ros33/ros33.h"
#include "ros33/itron.h"
#define DL_DOWN
#include "Audio.h"
#include "RT_table/RT_Audio.h"
#define tpDL_AudioTable (*(T_Audio_RelocationTable * volatile *)0x200020c)
__attribute__((used,noinline)) unsigned audio_application_table(void)
{
    return (unsigned)tpDL_AudioTable;
}
__attribute__((used,noinline)) BOOL audio_application_status(AUDIOHANDLE handle,AUDIOSTATUS *status)
{
    return AudioGetStatus(handle,status);
}
__attribute__((used,noinline)) BOOL audio_application_close_all(void)
{
    return AudioCloseAll();
}
__attribute__((used,noinline)) void audio_application_set_volume(int volume)
{
    AudioDriverSetVolume(volume);
}
