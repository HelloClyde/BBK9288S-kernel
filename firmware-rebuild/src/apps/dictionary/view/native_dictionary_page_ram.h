/* SPDX-License-Identifier: Apache-2.0
 * Shared memory layout of the dictionary control and modal text view.
 * The application holds a complete 0xc5d0-byte page at 0x022e9524.
 * Either window type also allocates its own page of the same size.
 * Keep word, halfword and byte operations distinct. Addresses in tokens
 * point into the caller-owned text, which is never part of the copy.
 */
#ifndef NATIVE_DICTIONARY_PAGE_RAM_H
#define NATIVE_DICTIONARY_PAGE_RAM_H
#include "native_dictionary_query_ram.h"
#include "native_gui_rectangles.h"

struct NativeDictionaryToken {
    unsigned source, length;
    native_gui_rectangle hit;
};
struct NativeDictionaryPage {
    unsigned short left, top, width, height;
    char caption[20];
    unsigned short first_line;
    unsigned char selection_enabled, reserved31;
    unsigned text, visible_text, selected;
    unsigned char family, reserved45[3];
    unsigned selected_bytes;
    unsigned char open_result, reserved53[3];
    unsigned symbol_table;
    unsigned short page_lines, total_lines;
    unsigned offset;
    unsigned char font_field, reserved69;
    unsigned short token_count;
    unsigned cursor, field_76;
    unsigned line_offsets[10240];
    struct NativeDictionaryToken tokens[400];
};
struct NativeDictionaryChoiceControl {
    unsigned handle;
    native_gui_rectangle client;
};
struct NativeDictionaryViewerSources {
    unsigned external_paths;
    unsigned char requested_kind, entry_kind, reserved6[2];
};

extern volatile native_gui_rectangle native_dictionary_menu_hits[7];
extern volatile native_gui_rectangle native_dictionary_delete_hit;
extern volatile struct NativeDictionaryChoiceControl native_dictionary_source_control;
extern volatile struct NativeDictionaryChoiceControl native_dictionary_collection_control;
extern volatile struct NativeDictionaryViewerSources native_dictionary_view_sources;
extern volatile struct NativeDictionaryPage native_dictionary_page;

#define BBK_DICT_MENU_HITS 0x22e9460u
#define BBK_DICT_DELETE_HIT 0x22e94e0u
#define BBK_DICT_SOURCE_CONTROL 0x22e94f0u
#define BBK_DICT_COLLECTION_CONTROL 0x22e9504u
#define BBK_DICT_VIEW_SOURCE(m) (0x22e951cu+__builtin_offsetof(struct NativeDictionaryViewerSources,m))
#define BBK_DICT_PAGE_AT(p,m) ((p)+__builtin_offsetof(struct NativeDictionaryPage,m))
#define BBK_DICT_PAGE(m) BBK_DICT_PAGE_AT(0x22e9524u,m)
#define BBK_DICT_TOKEN_AT(p,m) ((p)+__builtin_offsetof(struct NativeDictionaryToken,m))
#define BBK_DICT_TOKEN_SIZE sizeof(struct NativeDictionaryToken)
#define BBK_DICT_TOKEN_TABLE_SIZE sizeof(native_dictionary_page.tokens)
#define BBK_DICT_PAGE_SIZE sizeof(native_dictionary_page)
_Static_assert(sizeof(native_dictionary_menu_hits)==112 && sizeof(native_dictionary_delete_hit)==16 &&
               sizeof(native_dictionary_source_control)==20 && sizeof(native_dictionary_collection_control)==20,"menu hit areas");
_Static_assert(sizeof(native_dictionary_view_sources)==8 && BBK_DICT_VIEW_SOURCE(entry_kind)==0x22e9521u,"selected kinds");
_Static_assert(BBK_DICT_PAGE_SIZE==0xc5d0u && BBK_DICT_PAGE(caption)==0x22e952cu &&
               BBK_DICT_PAGE(first_line)==0x22e9540u && BBK_DICT_PAGE(text)==0x22e9544u &&
               BBK_DICT_PAGE(selected)==0x22e954cu && BBK_DICT_PAGE(family)==0x22e9550u &&
               BBK_DICT_PAGE(selected_bytes)==0x22e9554u && BBK_DICT_PAGE(cursor)==0x22e956cu,"viewer header");
_Static_assert(BBK_DICT_PAGE_AT(0,page_lines)==60 && BBK_DICT_PAGE_AT(0,total_lines)==62 &&
               BBK_DICT_PAGE_AT(0,offset)==64 && BBK_DICT_PAGE_AT(0,token_count)==70 &&
               BBK_DICT_PAGE_AT(0,line_offsets)==80 && BBK_DICT_PAGE_AT(0,tokens)==0xa050u,"line offsets");
_Static_assert(BBK_DICT_TOKEN_SIZE==24 && BBK_DICT_TOKEN_AT(0,hit)==8 &&
               BBK_DICT_TOKEN_TABLE_SIZE==0x2580u && BBK_DICT_PAGE(tokens)+BBK_DICT_TOKEN_TABLE_SIZE==BBK_DICT_CURRENT_RESULT,
               "last hit ends at the next independent lookup field");
#endif
