/* SPDX-License-Identifier: Apache-2.0
 * The resource bank is in storage order. The boot template indexes it
 * in menu order. Address fields refer to image headers, before pixels.
 */
#ifndef NATIVE_DICTIONARY_BACKDROPS_H
#define NATIVE_DICTIONARY_BACKDROPS_H
#include "native_gui_rom_data.h"
struct DictionaryBackdrop {
    struct GuiResourceImage header;
    unsigned char rows[240][40];
};
struct GuiBank_dictionary_images {
    struct DictionaryBackdrop longman_contemporary;
    struct DictionaryBackdrop search;
    struct DictionaryBackdrop modern_chinese;
    struct DictionaryBackdrop new_words;
    struct DictionaryBackdrop english_chinese;
    struct DictionaryBackdrop idiom;
    struct DictionaryBackdrop phrase;
    struct DictionaryBackdrop chinese_english;
    struct DictionaryBackdrop longman_100k;
    struct DictionaryBackdrop longman_bilingual;
    struct DictionaryBackdrop classic;
    struct DictionaryBackdrop external;
};
#define BBK_DICT_BACKDROP(m) (0x21e8fc4u+offsetof(struct GuiBank_dictionary_images,m))
_Static_assert(sizeof(struct DictionaryBackdrop)==9616 &&
               sizeof(struct GuiBank_dictionary_images)==0x2205284u-0x21e8fc4u,
               "twelve 160 by 240 two-bit backgrounds");
#endif
