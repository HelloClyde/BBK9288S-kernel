/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_MP3_MENUS_H
#define NATIVE_MP3_MENUS_H
#include "native_mp3_actions.h"
#define MP3_CHANGED RM_B(BBK_MP3_RUNTIME_CHANGED_ADDR)
#define MP3_EDIT_AGAIN RM_B(BBK_MP3_RUNTIME_EDIT_AGAIN_ADDR)
#define MP3_CONFIG_CHANGED RM_B(BBK_MP3_CONFIG_CHANGED_BASE)
#define MP3_EDIT_PATH ((char *)BBK_MP3_EDIT_PATH_BASE)
#include "native_gui_window_calls.h"
unsigned native_gui_SetWindowBkColor(unsigned,unsigned);
int native_gui_DialogBoxIndirectParam(unsigned,unsigned,native_proc4,unsigned);
int native_mp3_SetupProc(int,int,unsigned,unsigned);
int native_mp3_OpenSetup(int,unsigned,unsigned char);
int native_mp3_EditProc(int,int,unsigned,unsigned);
int native_mp3_OpenEdit(int,const char *,unsigned char);
#endif
