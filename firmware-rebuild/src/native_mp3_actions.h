/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_MP3_ACTIONS_H
#define NATIVE_MP3_ACTIONS_H
#include "native_mp3_commands.h"
#include "native_mp3_playlist.h"
int native_mp3_CopyDisplayText(unsigned char *,const unsigned char *,int);
int native_mp3_SelectMenu(unsigned,volatile unsigned *,int);
int native_mp3_MenuAction(int,int);
int native_mp3_OverlayProc(int,int,unsigned,unsigned);
unsigned native_mp3_OpenOverlay(int);
#include "native_gui_text_calls.h"
_Static_assert(__builtin_types_compatible_p(__typeof__(&native_mp3_OverlayProc),native_proc4),"overlay callback");
#endif
