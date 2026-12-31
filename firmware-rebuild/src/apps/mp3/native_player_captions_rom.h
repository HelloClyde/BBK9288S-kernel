/* SPDX-License-Identifier: Apache-2.0
 * Additional records in the two read-only banks shared with MP3 controls.
 * Dictionary providers own the four fields following the time counters.
 */
#ifndef NATIVE_PLAYER_CAPTIONS_ROM_H
#define NATIVE_PLAYER_CAPTIONS_ROM_H
#include "native_mp3_rom.h"
struct GuiBank_playlist_commands {
    struct PlayerListCaptions player;
    unsigned char extension[4], unsupported[16], missing[12], too_short[28];
};
struct GuiBank_player_and_media {
    struct PlayerStatusText player;
    unsigned char bilingual_file[28], bilingual_mode[4], classic_file[24], classic_mode[4], fs_version[40];
};
extern const struct GuiBank_playlist_commands native_app_rom_playlist_commands;
extern const struct GuiBank_player_and_media native_app_rom_player_and_media;
#define BBK_PLAYER_OPEN_TEXT(m) (0x2233fd8u+__builtin_offsetof(struct GuiBank_playlist_commands,m))
#define BBK_PLAYER_SHARED_TEXT(m) (0x2234070u+__builtin_offsetof(struct GuiBank_player_and_media,m))
_Static_assert(sizeof(native_app_rom_playlist_commands)==132 && BBK_PLAYER_OPEN_TEXT(missing)==0x2234034u,"open status");
_Static_assert(sizeof(native_app_rom_player_and_media)==148 && BBK_PLAYER_SHARED_TEXT(classic_mode)==0x22340d8u,"dictionary binary modes");
#endif
