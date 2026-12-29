/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_STARTUP_H
#define NATIVE_AUDIO_STARTUP_H
#include "native_audio_control.h"
int native_audio_InitializeHardware(void);
int native_audio_ResetHardware(void);
int native_audio_SendRegister(unsigned,unsigned);
#endif
