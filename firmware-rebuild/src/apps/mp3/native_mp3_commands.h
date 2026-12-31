/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_MP3_COMMANDS_H
#define NATIVE_MP3_COMMANDS_H
#include "native_mp3.h"
#define MP3_DIRECTION RM_B(BBK_MP3_RUNTIME_DIRECTION_ADDR)
int native_mp3_Pause(int handle);
unsigned char *native_mp3_Lowercase(unsigned char *);
int native_mp3_StartFile(char *);
int native_mp3_ChooseTrack(mp3_node,mp3_node volatile *);
int native_mp3_RandomIndex(int);
int native_mp3_ProbeFile(char *);
#endif
