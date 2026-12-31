/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_AUDIO_OPEN_SUPPLIERS_H
#define NATIVE_AUDIO_OPEN_SUPPLIERS_H
#include "native_audio_control.h"
#include "native_subsystems.h"

int native_audio_DetectType(char *filename);

_Static_assert(sizeof(int)==4 && sizeof(long)==4 && sizeof(unsigned long)==4 && sizeof(void*)==4,"C33 scalar ABI");
#endif
