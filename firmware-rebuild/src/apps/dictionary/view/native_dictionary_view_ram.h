/* SPDX-License-Identifier: Apache-2.0
 * Dictionary viewer, temporary line and result selection. The boot copy
 * and live RAM use the same structures. Pointers are 32-bit C33 addresses.
 * Retain byte accesses to the open result, language and selected source.
 */
#ifndef NATIVE_DICTIONARY_VIEW_RAM_H
#define NATIVE_DICTIONARY_VIEW_RAM_H
enum { BBK_DICT_PATH_BYTES=520, BBK_DICT_LINE_BYTES=120,
       BBK_DICT_QUERY_BYTES=50, BBK_DICT_TEXT_BYTES=0x5000 };
struct NativeDictionaryViewRam {
    unsigned query_buffer, text_buffer;
    unsigned char kind, previous_kind, reserved10[2];
    char current_path[BBK_DICT_PATH_BYTES], collection_path[BBK_DICT_PATH_BYTES],
         external_path[BBK_DICT_PATH_BYTES];
    unsigned char menu_flags[2], field_739a, language, selected_source, category, reserved_end[2];
};
struct NativeDictionaryLineRam {
    unsigned char bytes[BBK_DICT_LINE_BYTES];
};
struct NativeDictionaryRowsRam {
    unsigned char open_result, reserved1[3];
    unsigned entry_count, row, related_row, search_row_count;
    unsigned char buffered, reserved21[3];
    unsigned source_offset;
};
extern volatile struct NativeDictionaryViewRam native_dictionary_view_ram;
extern volatile struct NativeDictionaryLineRam native_dictionary_line_ram;
extern volatile struct NativeDictionaryRowsRam native_dictionary_rows_ram;

#define BBK_DICT_VIEW_ADDR(m) (0x2386d74u+__builtin_offsetof(struct NativeDictionaryViewRam,m))
#define BBK_DICT_LINE_ADDR 0x2387418u
#define BBK_DICT_ROWS_ADDR(m) (0x2387494u+__builtin_offsetof(struct NativeDictionaryRowsRam,m))
_Static_assert(sizeof(native_dictionary_view_ram)==0x62c,"dictionary paths and type");
_Static_assert(BBK_DICT_VIEW_ADDR(current_path)==0x2386d80u && BBK_DICT_VIEW_ADDR(collection_path)==0x2386f88u,"paths");
_Static_assert(BBK_DICT_VIEW_ADDR(external_path)==0x2387190u && BBK_DICT_VIEW_ADDR(menu_flags)==0x2387398u,"external");
_Static_assert(BBK_DICT_VIEW_ADDR(language)==0x238739bu && BBK_DICT_VIEW_ADDR(selected_source)==0x238739cu,"source and language");
_Static_assert(sizeof(native_dictionary_line_ram)==120 && BBK_DICT_LINE_ADDR+BBK_DICT_LINE_BYTES==0x2387490u,"line");
_Static_assert(sizeof(native_dictionary_rows_ram)==28 && BBK_DICT_ROWS_ADDR(row)==0x238749cu,"entry");
_Static_assert(BBK_DICT_ROWS_ADDR(buffered)==0x23874a8u && BBK_DICT_ROWS_ADDR(source_offset)==0x23874acu,"buffering");
#endif
