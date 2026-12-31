/* SPDX-License-Identifier: Apache-2.0
 * Read-only window labels, keyboard captions and original 2bpp dialog
 * sheets. The compiler uses this exact layout for the local ROM records.
 */
#ifndef NATIVE_FILE_PANEL_ROM_H
#define NATIVE_FILE_PANEL_ROM_H
#include "native_gui_rom_data.h"
#include "native_dialog_records.h"
struct GuiBank_dictionary_download {
    unsigned char source_labels[12][12];
    unsigned char read_mode[4], open_error[16], list_class[8], empty[4], position[20];
    unsigned char no_match[16], notice[12], edit_empty[4], edit_class[8], result_class[8], prompt[8];
};
struct GuiBank_file_dialog {
    unsigned char multi_open_help[872], open_help[620], save_help[740], edit_help[560], menu_help[320];
    struct Box edit_bounds[1];
    unsigned char empty[4], listbox[8], sledit[8];
    struct Box action_bounds[9];
    unsigned char enter_name[12], extension[8], name[8], static_class[8], root[4], open[8], save_as[8], all_files[4];
    unsigned char missing[12], notice[12], overwrite[24], delete_prefix[16], decimal[4], delete_suffix[8];
    unsigned char path_too_long[32], default_folder[12], folder_full[32], folder_limit[20], directory_glob[8];
    unsigned char system_warning[52], bad_name[28], input_full[12], leading_dot[28], extension_error[16];
    unsigned char truncated[48], song[8], gbk[4];
};
_Static_assert(offsetof(struct Box,left)==0 && offsetof(struct Box,top)==4 &&
               offsetof(struct Box,right)==8 && offsetof(struct Box,bottom)==12,
               "signed file button coordinates");
enum {
    BBK_FD_MULTI_BAR=2, BBK_FD_TOGGLE=3, BBK_FD_MULTI_OK=4, BBK_FD_MULTI_CANCEL=5,
    BBK_FD_BAR=6, BBK_FD_OK=7, BBK_FD_CANCEL=8
};
struct NativeFileDialogTab { struct GuiResourceImage header; unsigned char rows[17][5], trailing[3]; };
struct NativeFileDialogBar { struct GuiResourceImage header; unsigned char rows[18][39], trailing[2]; };
struct NativeFileDialogIcon { struct GuiResourceImage header; unsigned char rows[16][4]; };
struct GuiBank_dialog_images {
    struct { struct GuiResourceImage header; unsigned char rows[199][40]; } background;
    struct { struct GuiResourceImage header; unsigned char rows[220][40]; } background_full;
    struct NativeFileDialogTab upper, upper_pressed;
    struct NativeFileDialogBar multi, multi_pressed, open, open_pressed, save, save_pressed;
    struct NativeFileDialogIcon icon0, icon1, icon2, icon3;
};
extern const struct GuiBank_file_dialog native_app_rom_file_dialog;
extern const struct GuiBank_dialog_images native_app_rom_dialog_images;
extern const struct GuiBank_dictionary_download native_app_rom_dictionary_download;
#define BBK_DICT_WINDOW_ROM(m) (0x2206728u+offsetof(struct GuiBank_dictionary_download,m))
#define BBK_FD_IMAGE(m) (0x2209c64u+offsetof(struct GuiBank_dialog_images,m))
#define BBK_FD_ROM(m) (0x220f0ecu+offsetof(struct GuiBank_file_dialog,m))
#define BBK_FD_BOUNDS(n) BBK_FD_ROM(action_bounds[n])
_Static_assert(sizeof(native_app_rom_dialog_images)==0x5488 && sizeof(native_app_rom_file_dialog)==0xe90,"file dialog records");
_Static_assert(sizeof(native_app_rom_dictionary_download)==252 && BBK_DICT_WINDOW_ROM(read_mode)==0x22067b8u,"dictionary classes");
_Static_assert(BBK_FD_BOUNDS(BBK_FD_MULTI_BAR)==0x220fd58u && BBK_FD_BOUNDS(BBK_FD_CANCEL)==0x220fdb8u,"dialog buttons");
_Static_assert(BBK_FD_IMAGE(upper)==0x220ddfcu && BBK_FD_IMAGE(save_pressed)==0x220ecdcu,"pressed and normal images");
#endif
