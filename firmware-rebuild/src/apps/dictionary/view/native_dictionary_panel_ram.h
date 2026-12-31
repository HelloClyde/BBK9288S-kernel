/* SPDX-License-Identifier: Apache-2.0
 * Shared startup and live selection, display and pronunciation state.
 * A byte-sized restore flag shares one four-byte slot with the text window
 * paint flags. Its neighboring bytes must not be cleared on IME restore.
 */
#ifndef NATIVE_DICTIONARY_PANEL_RAM_H
#define NATIVE_DICTIONARY_PANEL_RAM_H
#include "native_dictionary_view_ram.h"
struct NativeDictionaryNamesRam {
    char external_path[BBK_DICT_PATH_BYTES];
    unsigned source_labels[12];
};
struct NativeDictionaryDialogRam {
    unsigned rows_per_page;
    unsigned char force, key_update, reserved6[2];
    unsigned font;
};
struct NativeDictionaryResultsRam {
    unsigned ime;
    unsigned char empty, previous_empty, page_size, list_delete;
    unsigned char pending, overflow, reserved10[2];
    unsigned font;
    unsigned char accepted, rejected, reserved18[2];
};
struct NativeDictionaryPronunciationRam {
    unsigned char status, reserved1[3];
    unsigned bank_base;
    unsigned char played, reserved9[3];
    unsigned bank_file;
};
struct NativeDictionaryTextWindowRam {
    unsigned snapshot, view;
    unsigned char face, previous_face, reserved10[2];
    unsigned saved_ime;
    unsigned char restore_ime, skip_paint, two_words, reserved19;
    unsigned popup;
    unsigned char reposition, reserved25[3];
    unsigned main_font, dict_font, hidden, line_count;
    unsigned char modal_done, enter_ready, reserved46[2];
};
extern volatile struct NativeDictionaryNamesRam native_dictionary_names_ram;
extern volatile struct NativeDictionaryDialogRam native_dictionary_dialog_ram;
extern volatile struct NativeDictionaryResultsRam native_dictionary_results_ram;
extern volatile struct NativeDictionaryPronunciationRam native_dictionary_pronunciation_ram;
extern volatile struct NativeDictionaryTextWindowRam native_dictionary_text_window_ram;

#define BBK_DICT_NAMES_RAM(m) (0x2387c18u+__builtin_offsetof(struct NativeDictionaryNamesRam,m))
#define BBK_DICT_DIALOG_RAM(m) (0x2387e50u+__builtin_offsetof(struct NativeDictionaryDialogRam,m))
#define BBK_DICT_RESULTS_RAM(m) (0x2387e5cu+__builtin_offsetof(struct NativeDictionaryResultsRam,m))
#define BBK_DICT_VOICE_RAM(m) (0x2387e70u+__builtin_offsetof(struct NativeDictionaryPronunciationRam,m))
#define BBK_DICT_TEXT_RAM(m) (0x2387e80u+__builtin_offsetof(struct NativeDictionaryTextWindowRam,m))
_Static_assert(sizeof(native_dictionary_names_ram)==568 && BBK_DICT_NAMES_RAM(source_labels)==0x2387e20u,"external path, labels");
_Static_assert(sizeof(native_dictionary_dialog_ram)==12 && BBK_DICT_DIALOG_RAM(font)==0x2387e58u,"dialog");
_Static_assert(sizeof(native_dictionary_results_ram)==20 && BBK_DICT_RESULTS_RAM(page_size)==0x2387e62u &&
               BBK_DICT_RESULTS_RAM(overflow)==0x2387e65u && BBK_DICT_RESULTS_RAM(font)==0x2387e68u,"results");
_Static_assert(sizeof(native_dictionary_pronunciation_ram)==16 && BBK_DICT_VOICE_RAM(played)==0x2387e78u &&
               BBK_DICT_VOICE_RAM(bank_file)==0x2387e7cu,"pronunciation");
_Static_assert(sizeof(native_dictionary_text_window_ram)==48 && BBK_DICT_TEXT_RAM(saved_ime)==0x2387e8cu &&
               BBK_DICT_TEXT_RAM(skip_paint)==0x2387e91u && BBK_DICT_TEXT_RAM(main_font)==0x2387e9cu &&
               BBK_DICT_TEXT_RAM(enter_ready)==0x2387eadu,"text window");
#endif
