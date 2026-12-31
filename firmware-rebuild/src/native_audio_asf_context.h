/* SPDX-License-Identifier: Apache-2.0
 * The ASF cursor replays the header and the first two packets before
 * continuing at seek_position. index_offsets entries are file offsets.
 */
#ifndef NATIVE_AUDIO_ASF_CONTEXT_H
#define NATIVE_AUDIO_ASF_CONTEXT_H
#include "native_audio_stream.h"

typedef struct {
    struct u_FAT_FILE *file;
    native_audio_media_info info;
    unsigned short emit_prefix, reserved;
    unsigned seek_position;
    unsigned *index_offsets;
    unsigned index_count, index_interval_ms, position;
} native_audio_asf_context;

#define ASF_OFFSET(member) ((unsigned)offsetof(native_audio_asf_context,member))
#define ASF_CONTEXT(address) ((volatile native_audio_asf_context *)(address))
_Static_assert(sizeof(native_audio_asf_context)==92 &&
               ASF_OFFSET(file)==0 && ASF_OFFSET(info)==4 &&
               ASF_OFFSET(emit_prefix)==68 && ASF_OFFSET(seek_position)==72 &&
               ASF_OFFSET(index_offsets)==76 && ASF_OFFSET(index_count)==80 &&
               ASF_OFFSET(index_interval_ms)==84 && ASF_OFFSET(position)==88,
               "ASF context in Open, Seek, Read, Status and Close");
_Static_assert(ASF_OFFSET(info.dwFileLength)==4 && ASF_OFFSET(info.dwDuration)==8 &&
               ASF_OFFSET(info.dwBitRate)==12 && ASF_OFFSET(info.dwSampleRate)==16 &&
               ASF_OFFSET(info.bSampleSize)==20 && ASF_OFFSET(info.bChannels)==21 &&
               ASF_OFFSET(info.bIsVBR)==22 && ASF_OFFSET(info.bIsProtected)==23 &&
               ASF_OFFSET(info.dwNumOfFrames)==24 && ASF_OFFSET(info.dwFrameSize)==28 &&
               ASF_OFFSET(info.dwFrameDuration)==32 && ASF_OFFSET(info.dwFrameOffset)==36,
               "ASF packet metadata");
_Static_assert(ASF_OFFSET(info.szArtist)==40 && ASF_OFFSET(info.szAlbumTitle)==44 &&
               ASF_OFFSET(info.wYear)==48 && ASF_OFFSET(info.wTrackNumber)==50 &&
               ASF_OFFSET(info.szGenre)==52 && ASF_OFFSET(info.szLyrics)==56 &&
               ASF_OFFSET(info.szTitle)==60 && ASF_OFFSET(info.szComments)==64,
               "ASF metadata tail");
#endif
