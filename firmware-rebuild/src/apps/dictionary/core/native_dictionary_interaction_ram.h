/* SPDX-License-Identifier: Apache-2.0
 * External word-list header scratch, two 40-byte active source records,
 * result rows and distinct selection state of the control and text modal.
 * Capacities describe physical spacing. No new input bounds or defaults.
 */
#ifndef NATIVE_DICTIONARY_INTERACTION_RAM_H
#define NATIVE_DICTIONARY_INTERACTION_RAM_H
#include "native_dictionary_configure.h"
#include "native_gui_rectangles.h"
struct NativeDictionaryExternalScratch {
    unsigned capacity;
    char signature[32];
    unsigned short index[2][2][500];
    native_dictionary_source_record records[2];
};
struct NativeDictionaryListSession {
    unsigned child, lookup_view;
    native_gui_rectangle result_client;
    unsigned loaded, edit, list, result_view, initial, first_match, last, selected, start;
    unsigned rows[16];
};
struct NativeDictionaryViewHandles {
    unsigned pronunciation_buffer, text_window, control_owner;
};
struct NativeDictionaryPenTrack {
    int down_x, down_y, up_x, up_y, move_x, move_y;
    unsigned active, start_hit, first, last, current, previous;
};
struct NativeDictionaryControlSelection {
    struct NativeDictionaryPenTrack pen;
    unsigned pressed;
    unsigned char selected, reserved53[3];
};
struct NativeDictionaryTextSelection {
    struct NativeDictionaryPenTrack pen;
    unsigned char pressed, selected, accepted, reserved51;
};
struct NativeDictionaryModalResult {
    unsigned message, wp, lp;
};
extern volatile struct NativeDictionaryExternalScratch native_dictionary_external_scratch;
extern volatile struct NativeDictionaryListSession native_dictionary_list_session;
extern volatile struct NativeDictionaryViewHandles native_dictionary_view_handles;
extern volatile struct NativeDictionaryControlSelection native_dictionary_control_selection;
extern volatile struct NativeDictionaryTextSelection native_dictionary_text_selection;
extern volatile struct NativeDictionaryModalResult native_dictionary_modal_result;
#define BBK_DICT_EXTERNAL(m) (0x22f5c80u+__builtin_offsetof(struct NativeDictionaryExternalScratch,m))
#define BBK_DICT_LIST(m) (0x22f6c94u+__builtin_offsetof(struct NativeDictionaryListSession,m))
#define BBK_DICT_HANDLES(m) (0x22f6d10u+__builtin_offsetof(struct NativeDictionaryViewHandles,m))
#define BBK_DICT_CONTROL_PEN(m) (0x22f6d1cu+__builtin_offsetof(struct NativeDictionaryControlSelection,m))
#define BBK_DICT_TEXT_PEN(m) (0x22f6d54u+__builtin_offsetof(struct NativeDictionaryTextSelection,m))
#define BBK_DICT_MODAL(m) (0x22f6d8cu+__builtin_offsetof(struct NativeDictionaryModalResult,m))
_Static_assert(sizeof(native_dictionary_external_scratch)==4116 && BBK_DICT_EXTERNAL(index[0][0])==0x22f5ca4u &&
               BBK_DICT_EXTERNAL(index[0][1])==0x22f608cu && BBK_DICT_EXTERNAL(index[1][0])==0x22f6474u &&
               BBK_DICT_EXTERNAL(index[1][1])==0x22f685cu && BBK_DICT_EXTERNAL(records)==0x22f6c44u &&
               BBK_DICT_EXTERNAL(records[1])==0x22f6c6cu && BBK_DICT_EXTERNAL(records[1].file_name)==0x22f6c88u,"external pair");
_Static_assert(sizeof(native_dictionary_list_session)==124 && BBK_DICT_LIST(result_client.bottom)==0x22f6ca8u &&
               BBK_DICT_LIST(result_view)==0x22f6cb8u && BBK_DICT_LIST(rows)==0x22f6cd0u,"list state");
_Static_assert(sizeof(native_dictionary_view_handles)==12 && BBK_DICT_HANDLES(control_owner)==0x22f6d18u,"window handles");
_Static_assert(sizeof(native_dictionary_control_selection)==56 && BBK_DICT_CONTROL_PEN(pressed)==0x22f6d4cu &&
               sizeof(native_dictionary_control_selection.pressed)==4,"control press word");
_Static_assert(sizeof(native_dictionary_text_selection)==52 && BBK_DICT_TEXT_PEN(pressed)==0x22f6d84u &&
               sizeof(native_dictionary_text_selection.pressed)==1 && BBK_DICT_TEXT_PEN(accepted)==0x22f6d86u,"shared acceptance byte");
_Static_assert(sizeof(native_dictionary_modal_result)==12 && BBK_DICT_MODAL(lp)==0x22f6d94u,"saved modal event");
#endif
