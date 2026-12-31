/* SPDX-License-Identifier: Apache-2.0
 * Shared player UI records in the read-only app bank. Menu entries use 20
 * bytes each. Labels and help pages are local input to the image builder.
 */
#ifndef NATIVE_MP3_ROM_H
#define NATIVE_MP3_ROM_H
#include "native_mp3_boot.h"

struct PlayerPanel {
    struct Box controls[23];
    unsigned char default_list[28], settings_path[24], settings_signature[20];
    unsigned char mode_labels[6][20], sound_labels[7][20];
    unsigned char file_items[4][20];
    struct PlayerMenu file_menu;
    unsigned char list_items[3][20];
    struct PlayerMenu list_menu;
    unsigned char play_items[2][20];
    struct PlayerMenu play_menu;
    unsigned char sound_items[6][20], mode_items[5][20];
    struct Box buttons[2];
    unsigned char mode_buttons[6][12], button_class[8], sound_title[12], sound_buttons[6][8];
    unsigned char help_skin[2276], help_standard[752];
    unsigned char help_mode[528], help_sound[328];
    unsigned char help_view_list[300], help_edit_list[356], help_edit_queue[380];
};
#define MP3_PANEL(member) (0x2232370u + (unsigned)__builtin_offsetof(struct PlayerPanel,member))
_Static_assert(sizeof(struct PlayerPanel)==0x18a8,"player layout and help");
_Static_assert(sizeof(struct PlayerMenu)==40 && __builtin_offsetof(struct PlayerMenu,entries)==4,"player list pointer");
_Static_assert(sizeof(struct Box)==16,"player rectangle");

struct PlayerStrings {
    unsigned char out_of_memory[16];
    unsigned char alert[12];
    unsigned char list_class[8];
    unsigned char song_font[8];
    unsigned char gbk[4];
    unsigned char jump[8];
    unsigned char format_minutes[12];
    unsigned char format_hours[16];
    unsigned char format_long_hours[16];
    unsigned char progress_open[4];
    unsigned char number[4];
    unsigned char progress_close[4];
    unsigned char volume[8];
    unsigned char percent[4];
    unsigned char empty[4];
    unsigned char read_mode[4];
    unsigned char playlist_signature[12];
    unsigned char write_mode[4];
    unsigned char settings_folder[16];
    unsigned char bookmark_signature[12];
    unsigned char missing_lyrics[16];
    unsigned char preview_lyrics[24];
    unsigned char music_folder[12];
    unsigned char audio_pattern[32];
    unsigned char list_folder[16];
    unsigned char list_pattern[8];
    unsigned char list_empty[16];
};
#define MP3_MESSAGE(member) (0x2233e28u + (unsigned)__builtin_offsetof(struct PlayerStrings,member))
_Static_assert(sizeof(struct PlayerStrings)==300,"PlayerStrings extent");

struct PlayerListCaptions {
    unsigned char view_list[12];
    unsigned char edit_list[12];
    unsigned char edit_queue[16];
    unsigned char parent_dir[4];
    unsigned char selection_empty[24];
    unsigned char dot[4];
};
#define MP3_LIST_CAPTION(member) (0x2233fd8u + (unsigned)__builtin_offsetof(struct PlayerListCaptions,member))
_Static_assert(sizeof(struct PlayerListCaptions)==72,"PlayerListCaptions extent");

struct PlayerStatusText {
    unsigned char no_tracks[24];
    unsigned char space[4];
    unsigned char minutes_long[12];
    unsigned char minute_counter[8];
};
#define MP3_STATUS_TEXT(member) (0x2234070u + (unsigned)__builtin_offsetof(struct PlayerStatusText,member))
_Static_assert(sizeof(struct PlayerStatusText)==48,"PlayerStatusText extent");

/* Independent consumer addresses. */
_Static_assert(MP3_PANEL(controls[0].left)==0x2232370u,"MP3_PANEL(controls[0].left)");
_Static_assert(MP3_PANEL(controls[0].top)==0x2232374u,"MP3_PANEL(controls[0].top)");
_Static_assert(MP3_PANEL(controls[0].right)==0x2232378u,"MP3_PANEL(controls[0].right)");
_Static_assert(MP3_PANEL(controls[0].bottom)==0x223237cu,"MP3_PANEL(controls[0].bottom)");
_Static_assert(MP3_PANEL(controls[22].left)==0x22324d0u,"MP3_PANEL(controls[22].left)");
_Static_assert(MP3_PANEL(default_list)==0x22324e0u,"MP3_PANEL(default_list)");
_Static_assert(MP3_PANEL(settings_path)==0x22324fcu,"MP3_PANEL(settings_path)");
_Static_assert(MP3_PANEL(settings_signature)==0x2232514u,"MP3_PANEL(settings_signature)");
_Static_assert(MP3_PANEL(mode_labels)==0x2232528u,"MP3_PANEL(mode_labels)");
_Static_assert(MP3_PANEL(sound_labels)==0x22325a0u,"MP3_PANEL(sound_labels)");
_Static_assert(MP3_PANEL(file_items)==0x223262cu,"MP3_PANEL(file_items)");
_Static_assert(MP3_PANEL(file_menu)==0x223267cu,"MP3_PANEL(file_menu)");
_Static_assert(MP3_PANEL(list_items)==0x22326a4u,"MP3_PANEL(list_items)");
_Static_assert(MP3_PANEL(list_menu)==0x22326e0u,"MP3_PANEL(list_menu)");
_Static_assert(MP3_PANEL(play_items)==0x2232708u,"MP3_PANEL(play_items)");
_Static_assert(MP3_PANEL(play_menu)==0x2232730u,"MP3_PANEL(play_menu)");
_Static_assert(MP3_PANEL(sound_items)==0x2232758u,"MP3_PANEL(sound_items)");
_Static_assert(MP3_PANEL(mode_items)==0x22327d0u,"MP3_PANEL(mode_items)");
_Static_assert(MP3_PANEL(buttons[0].left)==0x2232834u,"MP3_PANEL(buttons[0].left)");
_Static_assert(MP3_PANEL(buttons[0].top)==0x2232838u,"MP3_PANEL(buttons[0].top)");
_Static_assert(MP3_PANEL(buttons[0].bottom)==0x2232840u,"MP3_PANEL(buttons[0].bottom)");
_Static_assert(MP3_PANEL(buttons[1].left)==0x2232844u,"MP3_PANEL(buttons[1].left)");
_Static_assert(MP3_PANEL(mode_buttons)==0x2232854u,"MP3_PANEL(mode_buttons)");
_Static_assert(MP3_PANEL(button_class)==0x223289cu,"MP3_PANEL(button_class)");
_Static_assert(MP3_PANEL(sound_title)==0x22328a4u,"MP3_PANEL(sound_title)");
_Static_assert(MP3_PANEL(sound_buttons)==0x22328b0u,"MP3_PANEL(sound_buttons)");
_Static_assert(MP3_PANEL(help_skin)==0x22328e0u,"MP3_PANEL(help_skin)");
_Static_assert(MP3_PANEL(help_standard)==0x22331c4u,"MP3_PANEL(help_standard)");
_Static_assert(MP3_PANEL(help_mode)==0x22334b4u,"MP3_PANEL(help_mode)");
_Static_assert(MP3_PANEL(help_sound)==0x22336c4u,"MP3_PANEL(help_sound)");
_Static_assert(MP3_PANEL(help_view_list)==0x223380cu,"MP3_PANEL(help_view_list)");
_Static_assert(MP3_PANEL(help_edit_list)==0x2233938u,"MP3_PANEL(help_edit_list)");
_Static_assert(MP3_PANEL(help_edit_queue)==0x2233a9cu,"MP3_PANEL(help_edit_queue)");
_Static_assert(MP3_MESSAGE(out_of_memory)==0x2233e28u,"MP3_MESSAGE(out_of_memory)");
_Static_assert(MP3_MESSAGE(alert)==0x2233e38u,"MP3_MESSAGE(alert)");
_Static_assert(MP3_MESSAGE(list_class)==0x2233e44u,"MP3_MESSAGE(list_class)");
_Static_assert(MP3_MESSAGE(song_font)==0x2233e4cu,"MP3_MESSAGE(song_font)");
_Static_assert(MP3_MESSAGE(gbk)==0x2233e54u,"MP3_MESSAGE(gbk)");
_Static_assert(MP3_MESSAGE(jump)==0x2233e58u,"MP3_MESSAGE(jump)");
_Static_assert(MP3_MESSAGE(format_minutes)==0x2233e60u,"MP3_MESSAGE(format_minutes)");
_Static_assert(MP3_MESSAGE(format_hours)==0x2233e6cu,"MP3_MESSAGE(format_hours)");
_Static_assert(MP3_MESSAGE(format_long_hours)==0x2233e7cu,"MP3_MESSAGE(format_long_hours)");
_Static_assert(MP3_MESSAGE(progress_open)==0x2233e8cu,"MP3_MESSAGE(progress_open)");
_Static_assert(MP3_MESSAGE(number)==0x2233e90u,"MP3_MESSAGE(number)");
_Static_assert(MP3_MESSAGE(progress_close)==0x2233e94u,"MP3_MESSAGE(progress_close)");
_Static_assert(MP3_MESSAGE(volume)==0x2233e98u,"MP3_MESSAGE(volume)");
_Static_assert(MP3_MESSAGE(percent)==0x2233ea0u,"MP3_MESSAGE(percent)");
_Static_assert(MP3_MESSAGE(empty)==0x2233ea4u,"MP3_MESSAGE(empty)");
_Static_assert(MP3_MESSAGE(read_mode)==0x2233ea8u,"MP3_MESSAGE(read_mode)");
_Static_assert(MP3_MESSAGE(playlist_signature)==0x2233eacu,"MP3_MESSAGE(playlist_signature)");
_Static_assert(MP3_MESSAGE(write_mode)==0x2233eb8u,"MP3_MESSAGE(write_mode)");
_Static_assert(MP3_MESSAGE(settings_folder)==0x2233ebcu,"MP3_MESSAGE(settings_folder)");
_Static_assert(MP3_MESSAGE(bookmark_signature)==0x2233eccu,"MP3_MESSAGE(bookmark_signature)");
_Static_assert(MP3_MESSAGE(missing_lyrics)==0x2233ed8u,"MP3_MESSAGE(missing_lyrics)");
_Static_assert(MP3_MESSAGE(preview_lyrics)==0x2233ee8u,"MP3_MESSAGE(preview_lyrics)");
_Static_assert(MP3_MESSAGE(music_folder)==0x2233f00u,"MP3_MESSAGE(music_folder)");
_Static_assert(MP3_MESSAGE(audio_pattern)==0x2233f0cu,"MP3_MESSAGE(audio_pattern)");
_Static_assert(MP3_MESSAGE(list_folder)==0x2233f2cu,"MP3_MESSAGE(list_folder)");
_Static_assert(MP3_MESSAGE(list_pattern)==0x2233f3cu,"MP3_MESSAGE(list_pattern)");
_Static_assert(MP3_MESSAGE(list_empty)==0x2233f44u,"MP3_MESSAGE(list_empty)");
_Static_assert(MP3_LIST_CAPTION(view_list)==0x2233fd8u,"MP3_LIST_CAPTION(view_list)");
_Static_assert(MP3_LIST_CAPTION(edit_list)==0x2233fe4u,"MP3_LIST_CAPTION(edit_list)");
_Static_assert(MP3_LIST_CAPTION(edit_queue)==0x2233ff0u,"MP3_LIST_CAPTION(edit_queue)");
_Static_assert(MP3_LIST_CAPTION(parent_dir)==0x2234000u,"MP3_LIST_CAPTION(parent_dir)");
_Static_assert(MP3_LIST_CAPTION(selection_empty)==0x2234004u,"MP3_LIST_CAPTION(selection_empty)");
_Static_assert(MP3_LIST_CAPTION(dot)==0x223401cu,"MP3_LIST_CAPTION(dot)");
_Static_assert(MP3_STATUS_TEXT(no_tracks)==0x2234070u,"MP3_STATUS_TEXT(no_tracks)");
_Static_assert(MP3_STATUS_TEXT(space)==0x2234088u,"MP3_STATUS_TEXT(space)");
_Static_assert(MP3_STATUS_TEXT(minutes_long)==0x223408cu,"MP3_STATUS_TEXT(minutes_long)");
_Static_assert(MP3_STATUS_TEXT(minute_counter)==0x2234098u,"MP3_STATUS_TEXT(minute_counter)");
#endif
