/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_WORKER_H
#define NATIVE_AUDIO_WORKER_H
#include "native_audio_worker_playback.h"
__attribute__((noreturn)) void native_audio_Worker(void);
/* The no-callback branch uses a word inherited from the caller's
 * stack at entry SP - 32. Its location is pinned in the C33 checks. */
void native_audio_RunRecording(void);
#endif
