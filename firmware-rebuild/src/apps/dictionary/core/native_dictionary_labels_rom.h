/* SPDX-License-Identifier: Apache-2.0
 * Localized dictionary records shared by ROM construction and live users.
 * Paths and captions are initialized from the local image at build time.
 * Fixed base addresses preserve the original BBK ABI in both layouts.
 */
#ifndef NATIVE_DICTIONARY_LABELS_ROM_H
#define NATIVE_DICTIONARY_LABELS_ROM_H
#include <stddef.h>
struct NativeDictionaryInlineTag {
    unsigned id, label_address, flags, pad[2];
};
struct NativeDictionaryMenuRegion {
    unsigned label_address;
    unsigned char bounds[4];
};
_Static_assert(sizeof(struct NativeDictionaryInlineTag)==20 &&
               offsetof(struct NativeDictionaryInlineTag,flags)==8,"dictionary inline symbols");
_Static_assert(sizeof(struct NativeDictionaryMenuRegion)==8 &&
               offsetof(struct NativeDictionaryMenuRegion,bounds)==4,"dictionary menu records");

struct GuiBank_dictionary_files {
    unsigned char idiom_file[28];
    unsigned char binary_mode[4];
    unsigned char class_name[12];
    unsigned char no_english[20];
    unsigned char longman_file[28];
};
extern const struct GuiBank_dictionary_files native_app_rom_dictionary_files;
#define BBK_DICT_FILES_ROM(m) (0x21e8f68u+offsetof(struct GuiBank_dictionary_files,m))
_Static_assert(sizeof(native_app_rom_dictionary_files)==92,"dictionary_files bank");

struct GuiBank_dictionary_search {
    unsigned char empty[4];
    unsigned char caption[12];
    unsigned char edit_class[8];
    unsigned char prompt[8];
    unsigned char hint_input[28];
    unsigned char hint_english[28];
    unsigned char hint_chinese[24];
    unsigned char results[12];
    unsigned char list_class[8];
    unsigned char no_match[24];
    unsigned char position[20];
    unsigned char read_mode[4];
    unsigned char no_memory[16];
    unsigned char create_database[20];
};
extern const struct GuiBank_dictionary_search native_app_rom_dictionary_search;
#define BBK_DICT_SEARCH_ROM(m) (0x2205284u+offsetof(struct GuiBank_dictionary_search,m))
_Static_assert(sizeof(native_app_rom_dictionary_search)==216,"dictionary_search bank");

struct GuiBank_dictionary_configuration {
    unsigned char code_bits[4];
    unsigned short code_base[4];
    unsigned char word_boundaries[8];
    unsigned char word_fill[16];
    unsigned char binary_mode[4];
    unsigned char bad_word_position[20];
    unsigned char space_error[20];
    unsigned char hint_title[12];
    unsigned char file_missing[32];
    unsigned char memory_error[16];
    unsigned char too_small[16];
    struct NativeDictionaryInlineTag symbols[3];
    unsigned char tag_names[3][8];
    struct NativeDictionaryMenuRegion menu[7];
    unsigned char menu_names[7][8];
    unsigned char key_codes[4];
    unsigned char saved[8];
    unsigned char history[8];
    unsigned char multiple_readings[8];
    unsigned char synonyms[8];
    unsigned char derivations[8];
    unsigned char compounds[8];
    unsigned char patterns[8];
    unsigned char usage[8];
    unsigned char antonyms[8];
    unsigned char phrases[8];
    unsigned char examples[8];
    unsigned char evidence[8];
    unsigned char explanation[8];
    unsigned char classic_path[24];
    unsigned char chinese_english_path[28];
    unsigned char new_words_path[28];
    unsigned char phrase_path[28];
    unsigned char idiom_path[28];
    unsigned char modern_chinese_path[28];
    unsigned char english_chinese_path[24];
    unsigned char longman_100k_path[28];
    unsigned char longman_bilingual_path[28];
    unsigned char longman_contemporary_path[28];
    unsigned char collection_flags[12];
    unsigned char first_message[16];
    unsigned char last_message[16];
    unsigned char help_article[412];
    unsigned char help_image[216];
    unsigned char help_search[184];
    unsigned char help_results[208];
    unsigned char help_picture[424];
    unsigned char help_saved[252];
    unsigned char help_history[288];
    unsigned char help_input[256];
    unsigned char help_query[424];
    unsigned char help_property_list[208];
    unsigned char help_properties[308];
    unsigned char empty[4];
    unsigned char missing_pattern[24];
    unsigned char prompt_title[12];
    unsigned char no_saved[12];
    unsigned char no_history[12];
};
extern const struct GuiBank_dictionary_configuration native_app_rom_dictionary_configuration;
#define BBK_DICT_CONFIG_ROM(m) (0x2205394u+offsetof(struct GuiBank_dictionary_configuration,m))
_Static_assert(sizeof(native_app_rom_dictionary_configuration)==4020,"dictionary_configuration bank");

struct GuiBank_dictionary_errors {
    unsigned char buffer_error[20];
    unsigned char no_match[16];
    unsigned char no_english[20];
    unsigned char meaning[8];
    unsigned char temp_error[16];
    unsigned char settings_path[28];
    unsigned char read_mode[4];
    unsigned char data_error[24];
    unsigned char list_error[24];
    unsigned char voice_index_path[32];
    unsigned char index_missing[36];
    unsigned char names_error[24];
    unsigned char directory[24];
    unsigned char wildcard[28];
    unsigned char bank_path[28];
    unsigned char bank_missing[32];
    unsigned char no_pronunciation[16];
    unsigned char key_test[16];
    unsigned char actions[7][8];
    unsigned char font_missing[36];
    unsigned char remove[8];
    unsigned char remove_all[16];
    unsigned char remove_one[16];
    unsigned char remove_failed[12];
    unsigned char list_class[8];
    unsigned char no_english_source[20];
    unsigned char no_chinese_source[20];
    unsigned char busy[24];
    unsigned char search_error[32];
    unsigned char external_caption[12];
    unsigned char search_caption[12];
    unsigned char classic_name[8];
    unsigned char chinese_english_name[12];
    unsigned char new_words_name[12];
    unsigned char phrase_name[12];
    unsigned char idiom_name[12];
    unsigned char modern_chinese_name[12];
    unsigned char english_chinese_name[8];
    unsigned char longman_100k_name[12];
    unsigned char longman_bilingual_name[12];
    unsigned char longman_contemporary_name[12];
    unsigned char binary_mode[4];
    unsigned char font_path[28];
};
extern const struct GuiBank_dictionary_errors native_app_rom_dictionary_errors;
#define BBK_DICT_ERRORS_ROM(m) (0x220635cu+offsetof(struct GuiBank_dictionary_errors,m))
_Static_assert(sizeof(native_app_rom_dictionary_errors)==812,"dictionary_errors bank");

struct GuiBank_dictionary_text {
    unsigned char class_name[12];
    unsigned char font_family[8];
    unsigned char charset[4];
    unsigned char help_download[360];
    unsigned char list_class[8];
    unsigned char download_title[16];
    unsigned char decimal[4];
    unsigned char unit[8];
    unsigned char missing[20];
    unsigned char prompt_title[12];
    unsigned char properties[12];
    unsigned char name_title[12];
    unsigned char count_title[12];
    unsigned char size_title[12];
    unsigned char ellipsis[4];
    unsigned char download_action[12];
    unsigned char remove_action[8];
    unsigned char settings_action[8];
    unsigned char directory[24];
    unsigned char wildcard[28];
    unsigned char empty_list[24];
    unsigned char phrase_file[28];
    unsigned char phrase_mode[4];
    unsigned char chinese_english_file[28];
    unsigned char chinese_english_mode[4];
    unsigned char contemporary_file[28];
    unsigned char contemporary_mode[4];
    unsigned char history_file[28];
    unsigned char history_read[4];
    unsigned char history_write[4];
    unsigned char history_directory[16];
    unsigned char saved_file[28];
    unsigned char memory_error[16];
    unsigned char notice[12];
    unsigned char added[16];
    unsigned char saved_full[12];
    unsigned char duplicate[12];
    unsigned char longman_file[28];
    unsigned char longman_mode[4];
    unsigned char new_words_file[28];
    unsigned char new_words_mode[4];
    unsigned char modern_chinese_file[28];
    unsigned char modern_chinese_mode[4];
    unsigned char english_chinese_file[24];
    unsigned char english_chinese_mode[4];
};
extern const struct GuiBank_dictionary_text native_app_rom_dictionary_text;
#define BBK_DICT_TEXT_ROM(m) (0x2206938u+offsetof(struct GuiBank_dictionary_text,m))
_Static_assert(sizeof(native_app_rom_dictionary_text)==976,"dictionary_text bank");
#endif
