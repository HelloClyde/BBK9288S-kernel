/* SPDX-License-Identifier: Apache-2.0
 * This address block is shared by the launcher scan and dictionary source
 * menus. Source path pointers and expected file-header name pointers are
 * separate tables. The launcher scans the first ten names, then forces
 * the high two availability bits as in the original firmware.
 */
#ifndef NATIVE_DICTIONARY_CATALOG_RAM_H
#define NATIVE_DICTIONARY_CATALOG_RAM_H
enum { BBK_BUILTIN_DICT_COUNT=10, BBK_DICT_CAPTIONS=13, BBK_DICT_HEADER_NAMES=12 };
struct NativeDictionaryCatalog {
    unsigned captions[BBK_DICT_CAPTIONS];
    unsigned source_paths[BBK_BUILTIN_DICT_COUNT];
};
struct NativeDictionaryMenuRam {
    unsigned char first_group[BBK_BUILTIN_DICT_COUNT], reserved10[2];
    unsigned char second_group[BBK_BUILTIN_DICT_COUNT], first_count, second_count;
    unsigned char count, choice, family, field_7bb3, expanded, reserved29[3];
    unsigned installed;
    unsigned char missing, reserved37[3];
    unsigned font;
    unsigned char related, show_pronunciation, opening_config, action;
    unsigned char enabled[5], reserved53[3];
    unsigned char attributes[3], reserved59[5];
    unsigned action_font;
    unsigned char delete_selected, reserved69[3];
    unsigned delete_font;
    unsigned char menu_pending, reserved77[3];
};
struct NativeDictionaryHeaderNames { unsigned expected[BBK_DICT_HEADER_NAMES]; };
extern volatile struct NativeDictionaryCatalog native_dictionary_catalog;
extern volatile struct NativeDictionaryMenuRam native_dictionary_menu;
extern volatile struct NativeDictionaryHeaderNames native_dictionary_header_names;

#define BBK_DICT_CATALOG_ADDR(m) (0x2387b3cu+__builtin_offsetof(struct NativeDictionaryCatalog,m))
#define BBK_DICT_MENU_ADDR(m) (0x2387b98u+__builtin_offsetof(struct NativeDictionaryMenuRam,m))
#define BBK_DICT_NAMES_ADDR (0x2387be8u+__builtin_offsetof(struct NativeDictionaryHeaderNames,expected))
_Static_assert(sizeof(native_dictionary_catalog)==92 && BBK_DICT_CATALOG_ADDR(source_paths)==0x2387b70u,"source paths");
_Static_assert(sizeof(native_dictionary_menu)==80 && BBK_DICT_MENU_ADDR(second_group)==0x2387ba4u,"two families");
_Static_assert(BBK_DICT_MENU_ADDR(first_count)==0x2387baeu && BBK_DICT_MENU_ADDR(choice)==0x2387bb1u,"selection");
_Static_assert(BBK_DICT_MENU_ADDR(installed)==0x2387bb8u && BBK_DICT_MENU_ADDR(missing)==0x2387bbcu,"resource status");
_Static_assert(BBK_DICT_MENU_ADDR(action)==0x2387bc7u && BBK_DICT_MENU_ADDR(enabled)==0x2387bc8u,"viewer items");
_Static_assert(BBK_DICT_MENU_ADDR(attributes)==0x2387bd0u && BBK_DICT_MENU_ADDR(action_font)==0x2387bd8u,"viewer text");
_Static_assert(BBK_DICT_MENU_ADDR(menu_pending)==0x2387be4u && sizeof(native_dictionary_header_names)==48,"selector");
#endif
