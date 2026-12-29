/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_MP3_PLAYLIST_H
#define NATIVE_MP3_PLAYLIST_H
#include "native_mp3.h"
int native_mp3_CheckSpace(unsigned);
int native_mp3_EnsureDirectory(const char *);
int native_mp3_PathStatus(const char *);
int native_mp3_ReadLine(char *,unsigned,struct u_FAT_FILE *);
int native_mp3_ValidatePath(const char *);
int native_mp3_BaseName(const char *,char *);
int native_mp3_CompareBytes(const volatile unsigned char *,const volatile unsigned char *,int);
mp3_node native_mp3_Append(mp3_context,const char *);
int native_mp3_RemoveAt(mp3_context,unsigned);
int native_mp3_FindIndex(mp3_node,const char *);
mp3_node native_mp3_FindNode(mp3_node,const char *);
int native_mp3_CopyPath(mp3_node,unsigned,char *);
int native_mp3_ReadPlaylist(mp3_context,const char *,char *);
int native_mp3_ReloadPlaylist(unsigned);
#endif
