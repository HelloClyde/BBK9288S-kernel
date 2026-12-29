/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_GUI_POWER_MEDIA_H
#define NATIVE_GUI_POWER_MEDIA_H
#include "native_gui_power_media_types.h"
#include "native_gui_power_media_helpers.h"
#include "native_audio_lyric.h"
#include "native_audio_close_stop.h"
#include "native_audio_play.h"
typedef native_audio_play_param native_gui_power_play_params;
_Static_assert(sizeof(native_gui_power_play_params)==12 &&
               offsetof(native_gui_power_play_params,Loop)==8,"native AUDIOPLAYPARAM12");
int native_audio_Open(native_audio_open_param *);
short native_audio_Play(int,native_gui_power_play_params *);
#include "native_runtime_bytes.h"

struct native_gui_power_keys6;
int native_gui_power_ProcessHardwareKeys(const struct native_gui_power_keys6 *);
void native_gui_power_StopMediaContext(volatile native_gui_power_media_context_prefix *);
int native_gui_power_OpenCurrentMedia(volatile native_gui_power_media_context_prefix *);
int native_gui_power_MediaFinished(int handle,int error);
int native_gui_power_AdvanceMedia(volatile native_gui_power_media_context_prefix *);
int native_gui_power_CountMedia(native_gui_power_media_node_addr head);
int native_gui_power_RandomIndex(int count);
unsigned native_runtime_Random(void);
void native_runtime_SeedRandom(unsigned);
#endif
