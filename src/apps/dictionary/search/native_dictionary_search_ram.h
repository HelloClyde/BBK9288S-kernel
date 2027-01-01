/* SPDX-License-Identifier: Apache-2.0
 * Dictionary modal search, selector images and popup text. The general
 * word list and the selected-search list use different scratch buffers.
 * The selected-search reload switch and index count are halfword reads.
 */
#ifndef NATIVE_DICTIONARY_SEARCH_RAM_H
#define NATIVE_DICTIONARY_SEARCH_RAM_H
struct NativeDictionaryPopupRam {
    char text[20480];
    unsigned font;
};
struct NativeDictionarySearchOptionsRam {
    unsigned images[12], field_6928;
    unsigned ime;
    unsigned char searching, pending, submitted, reserved59;
    unsigned edit_font;
    unsigned char wide, rejected, reserved66[2];
    unsigned list_font;
    unsigned char selection, accepted, reserved74[2];
};
struct NativeDictionarySearchRequest {
    unsigned field_3094, kinds, query, external_paths, output;
    unsigned short field_30a8, reload;
    unsigned field_30ac, search_rows, rows;
    unsigned char reserved36[12];
};
struct NativeDictionarySearchSessionRam {
    unsigned edit, list;
    unsigned char source, reserved9[7];
    unsigned message, wp, lp;
    unsigned char reserved28[12];
    unsigned text;
    unsigned char reserved44[8];
    unsigned capacity;
    unsigned char language, reserved57[11];
    unsigned storage, kinds, rows, field_3084, field_3088, count, field_3090;
    struct NativeDictionarySearchRequest request;
    unsigned char field_30c4, field_30c5, reserved146[2];
    unsigned caller;
};
extern volatile struct NativeDictionaryPopupRam native_dictionary_popup_ram;
extern volatile struct NativeDictionarySearchOptionsRam native_dictionary_search_options;
extern volatile struct NativeDictionarySearchSessionRam native_dictionary_search_session;
#define BBK_DICT_POPUP_RAM(m) (0x23818f4u+__builtin_offsetof(struct NativeDictionaryPopupRam,m))
#define BBK_DICT_SEARCH_OPTIONS(m) (0x23868f8u+__builtin_offsetof(struct NativeDictionarySearchOptionsRam,m))
#define BBK_DICT_SESSION(m) (0x22e3034u+__builtin_offsetof(struct NativeDictionarySearchSessionRam,m))
_Static_assert(sizeof(native_dictionary_popup_ram)==20484 && BBK_DICT_POPUP_RAM(font)==0x23868f4u,"popup text");
_Static_assert(sizeof(native_dictionary_search_options)==76 && BBK_DICT_SEARCH_OPTIONS(ime)==0x238692cu &&
               BBK_DICT_SEARCH_OPTIONS(list_font)==0x238693cu && BBK_DICT_SEARCH_OPTIONS(accepted)==0x2386941u,"search dialogs");
_Static_assert(sizeof(native_dictionary_search_session)==152 && BBK_DICT_SESSION(message)==0x22e3044u &&
               BBK_DICT_SESSION(text)==0x22e305cu && BBK_DICT_SESSION(language)==0x22e306cu &&
               BBK_DICT_SESSION(storage)==0x22e3078u && BBK_DICT_SESSION(count)==0x22e308cu,"selected search");
_Static_assert(sizeof(struct NativeDictionarySearchRequest)==48 && BBK_DICT_SESSION(request)==0x22e3094u &&
               BBK_DICT_SESSION(request.query)==0x22e309cu && BBK_DICT_SESSION(request.reload)==0x22e30aau &&
               BBK_DICT_SESSION(request.rows)==0x22e30b4u && BBK_DICT_SESSION(caller)==0x22e30c8u,"lookup request");
#endif
