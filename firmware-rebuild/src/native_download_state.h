/* SPDX-License-Identifier: Apache-2.0
 * Factory EDT list state. Only the 100 pointer words are cleared by
 * Initialize. Other writes remain under the original dialog lifecycle. */
#ifndef NATIVE_DOWNLOAD_STATE_H
#define NATIVE_DOWNLOAD_STATE_H
#include "native_download_dictionary.h"
#include "native_download_display.h"
#include "native_dictionary_labels_rom.h"
enum {
    BBK_EDT_ROWS=100, BBK_EDT_LIST_ID=100,
    BBK_EDT_APPEND=0xf180, BBK_EDT_RESET=0xf184, BBK_EDT_SET_CURRENT=0xf186,
    BBK_EDT_GET_CURRENT=0xf188, BBK_EDT_GET_ACTIVE=0xf19f,
    BBK_EDT_DIRECTORY_BYTES=22, BBK_EDT_PATH_CLEAR_END=260
};

/* First 512-byte sector returned for each entry. Only the title and
 * word count are consumed here. The count is unaligned and has a
 * byte order specific to the original reader, so it stays bytewise. */
struct NativeEdtFirstSector {
    unsigned char reserved0[6],title[20],reserved26[48];
    unsigned char count_bytes[4],reserved78[434];
};
_Static_assert(sizeof(struct NativeEdtFirstSector)==512 &&
               offsetof(struct NativeEdtFirstSector,title)==6 &&
               offsetof(struct NativeEdtFirstSector,count_bytes)==74 &&
               sizeof(((struct NativeEdtFirstSector*)0)->title)==sizeof(((native_download_dictionary_record*)0)->title) &&
               sizeof(((struct NativeEdtFirstSector*)0)->count_bytes)==sizeof(unsigned),
               "EDT title and unaligned word count");
_Static_assert(BBK_DICT_TEXT_ROM(directory)==0x2206b4cu && BBK_DICT_TEXT_ROM(wildcard)==0x2206b64u &&
               BBK_EDT_DIRECTORY_BYTES+1<=sizeof(native_app_rom_dictionary_text.directory) &&
               sizeof(((native_download_dictionary_record*)0)->filename)==520 &&
               sizeof(((struct ffblk*)0)->ff_fsize)==4,"EDT path and directory metadata");
struct NativeDownloadControls {
    unsigned list;
    TextLogFont *font;
};
struct NativeDownloadSelection {
    unsigned char index,reserved1[3];
    unsigned words,bytes;
    unsigned char path[520];
};
typedef volatile native_download_dictionary_record *NativeDownloadPointer;
extern volatile struct NativeDownloadControls native_download_controls;
extern volatile struct NativeDownloadSelection native_download_selection;
extern volatile unsigned char native_download_locked;
extern TextLogFont *volatile native_download_menu_font;
extern NativeDownloadPointer volatile native_download_records[BBK_EDT_ROWS];
extern volatile unsigned native_download_window;

/* Preserve fixed guest addresses and access widths. The listbox returns
 * an unchecked byte index. This view describes actual storage without
 * assuming that the provider can never return an out-of-range value. */
#define BBK_EDT_CONTROL(field) (0x22f6da4u+offsetof(struct NativeDownloadControls,field))
#define BBK_EDT_SELECT(field) (0x22f6e10u+offsetof(struct NativeDownloadSelection,field))
#define BBK_EDT_LOCK 0x22f722cu
#define BBK_EDT_MENU_FONT 0x22f724cu
#define BBK_EDT_POINTERS 0x22f7250u
#define BBK_EDT_PARENT 0x22f73e0u
_Static_assert(sizeof(native_download_controls)==8 && BBK_EDT_CONTROL(font)==0x22f6da8u,
               "list control and current font");
_Static_assert(sizeof(native_download_selection)==532 && BBK_EDT_SELECT(words)==0x22f6e14u &&
               BBK_EDT_SELECT(bytes)==0x22f6e18u && BBK_EDT_SELECT(path)==0x22f6e1cu &&
               sizeof(native_download_selection.path)==sizeof(((native_download_dictionary_record*)0)->filename),
               "selected EDT entry");
_Static_assert(BBK_EDT_MENU_FONT+sizeof(native_download_menu_font)==BBK_EDT_POINTERS &&
               BBK_EDT_POINTERS+sizeof(native_download_records)==BBK_EDT_PARENT &&
               sizeof(native_download_records)==400,"popup font, 100 record addresses and parent");
#endif
