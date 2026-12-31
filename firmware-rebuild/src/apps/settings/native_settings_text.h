/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_SETTINGS_TEXT_H
#define NATIVE_SETTINGS_TEXT_H
#include <stddef.h>

/* Fixed GBK strings, including NUL and word padding. Only file names
 * reside here. Audio decoding and the file contents are separate. */
struct GuiBank_account_window {
    unsigned char item_class[8];
    unsigned char record_path[24];
    unsigned char directory[8];
    unsigned char write_mode[4];
    unsigned char read_mode[4];
    unsigned char save_error[20];
    unsigned char range_error[20];
    unsigned char print_format[4];
    unsigned char sample_file[32];
    unsigned char blm[4];
};
#define BBK_SETTINGS_TEXT(member) (0x02217bb0u+offsetof(struct GuiBank_account_window,member))
_Static_assert(sizeof(struct GuiBank_account_window)==128 &&
               BBK_SETTINGS_TEXT(record_path)==0x02217bb8u &&
               BBK_SETTINGS_TEXT(range_error)==0x02217bf4u &&
               BBK_SETTINGS_TEXT(print_format)==0x02217c08u &&
               BBK_SETTINGS_TEXT(sample_file)==0x02217c0cu &&
               BBK_SETTINGS_TEXT(blm)==0x02217c2cu,"settings strings");
#endif
