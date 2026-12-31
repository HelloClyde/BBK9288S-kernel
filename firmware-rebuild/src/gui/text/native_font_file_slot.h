/* SPDX-License-Identifier: Apache-2.0 */
#ifndef NATIVE_FONT_FILE_SLOT_H
#define NATIVE_FONT_FILE_SLOT_H
struct u_FAT_FILE;
extern struct u_FAT_FILE *volatile native_gui_text_font_file;
/* A volatile pointer slot shared with the registered font file owner. */
#define BBK_FONT_STREAM (*(__typeof__(native_gui_text_font_file) *)0x2380488u)
_Static_assert(sizeof(native_gui_text_font_file)==4,"font file slot");
#endif
